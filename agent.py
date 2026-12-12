import os
import re
import sys
import io
import json
import html
import base64
import random
import tempfile
import subprocess
from datetime import datetime, timezone
import requests
from PIL import Image
from ddgs import DDGS
from google import genai
from google.genai import types
from playwright.sync_api import sync_playwright

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

HISTORY_FILE = "docs/history.json"
STATE_FILE = "docs/state.json"
APP_FILE = "my_app.txt"
FEATURES_FILE = "features.txt"
LOGO_FILE = "assets/logo.png"

AD_FOOTER = """🌐 الموقع الإلكتروني:
debtaman.com

⬇️ التحميل المباشر:
https://github.com/yasserbawzier/debt-aman-releases/releases/latest/download/debtaman.apk

▶️ قناة يوتيوب:
https://www.youtube.com/@%D8%A3%D9%85%D8%A7%D9%86_%D8%A7%D9%84%D8%AF%D9%8A%D9%88%D9%86

📘 صفحة فيسبوك:
https://www.facebook.com/share/19tUVQa2LW/

📸 حساب إنستغرام:
https://www.instagram.com/debt.aman?evlk=YmZhejZ1bWpqdGFr

💬 الدعم الفني (واتساب):
https://wa.me/967736664065
736664065"""

GEMINI_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-3-flash-preview",
    "gemini-2.5-flash",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
}

# استعلامات لمكتبة إعلانات ميتا (MetaAdsCollector) لسحب إعلانات تطبيقات حقيقية
META_AD_SEARCHES = [
    ("تطبيق محاسبة", "SA"),
    ("تطبيق فواتير", "SA"),
    ("تطبيق مالي", "AE"),
    ("تطبيق حسابات", "EG"),
    ("fintech app", "US"),
    ("bookkeeping app", "US"),
    ("accounting app", "GB"),
]

# استعلامات احتياطية صارمة من Dribbble و Behance فقط (بدون Pinterest نهائياً!)
DESIGN_PORTFOLIO_QUERIES = [
    "site:behance.net fintech app social media campaign poster",
    "site:behance.net mobile banking app advertising banner graphic",
    "site:dribbble.com fintech app marketing poster graphic design",
    "site:behance.net saas app promotional social media post design",
    "site:dribbble.com digital wallet app promotional banner",
]

DEFAULT_FEATURES = [
    {"name": "الفاتورة السريعة والتفصيلية بالأصناف", "desc": "أنشئ فاتورة سريعة في ثانيتين أو تفصيلية بالأصناف بحساب تلقائي دقيق."},
    {"name": "إنهاء خلافات مشتريات الأبناء وإشعارات الواتساب", "desc": "أرسل الفاتورة مباشرة لولي الأمر عبر الواتساب لتنتهي الخلافات للأبد."},
    {"name": "تقرير الديون الشامل والجرد الفوري", "desc": "استخرج تقريراً شاملاً بكل الديون والإجمالي العام بضغطة زر."},
]


def load_json(path, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_app_profile():
    text = ""
    if os.path.exists(APP_FILE):
        with open(APP_FILE, "r", encoding="utf-8") as f:
            text = f.read()

    vid_kw = [
        "mobile app motion graphics promo video",
        "fintech app commercial animation typography",
        "modern saas mobile app explainer motion graphics",
    ]
    for line in text.splitlines():
        if line.strip().startswith("VIDEO_KEYWORDS:"):
            parts = [x.strip() for x in line.split(":", 1)[1].split(",") if x.strip()]
            if parts:
                vid_kw = parts
    return text, vid_kw


def load_features():
    if not os.path.exists(FEATURES_FILE):
        return DEFAULT_FEATURES
    feats = []
    with open(FEATURES_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "|" in line:
                name, desc = line.split("|", 1)
                feats.append({"name": name.strip(), "desc": desc.strip()})
            else:
                feats.append({"name": line, "desc": line})
    return feats if feats else DEFAULT_FEATURES


def pick_next_feature():
    features = load_features()
    state = load_json(STATE_FILE, {"used_feature_names": [], "cycle": 1})
    used_names = state.get("used_feature_names", [])

    remaining = [f for f in features if f["name"] not in used_names]
    if not remaining:
        used_names = []
        state["cycle"] = state.get("cycle", 1) + 1
        remaining = features

    chosen = remaining[0]
    used_names.append(chosen["name"])
    state["used_feature_names"] = used_names
    state["used_features"] = list(range(1, len(used_names) + 1))
    state["total_features"] = len(features)
    save_json(STATE_FILE, state)
    return chosen, len(used_names), len(features)


def image_to_data_uri(path):
    if not path or not os.path.exists(path):
        return ""
    img = Image.open(path).convert("RGBA")
    img.thumbnail((600, 600))
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")


def download_valid_image(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code != 200 or len(r.content) < 18000:
            return None
        img = Image.open(io.BytesIO(r.content))
        if img.width < 450 or img.height < 350:
            return None
        if img.mode != "RGB":
            img = img.convert("RGB")
        img.thumbnail((1280, 1280))
        out = io.BytesIO()
        img.save(out, format="JPEG", quality=88)
        return out.getvalue()
    except Exception:
        return None


def call_gemini(contents, expect_json=False):
    client = genai.Client(api_key=GEMINI_API_KEY)
    last_err = None
    for model_name in GEMINI_MODELS:
        try:
            print(f"Trying Gemini model: {model_name}")
            cfg = types.GenerateContentConfig(response_mime_type="application/json") if expect_json else None
            response = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=cfg,
            )
            if response and response.text:
                return response.text.strip()
        except Exception as e:
            print(f"Model {model_name} failed: {e}")
            last_err = e
    raise RuntimeError(f"All Gemini models failed. Last error: {last_err}")


def parse_json_safely(raw_text):
    clean = raw_text.strip()
    if clean.startswith("```"):
        clean = clean.split("\n", 1)[1] if "\n" in clean else clean
        if clean.endswith("```"):
            clean = clean.rsplit("```", 1)[0]
    return json.loads(clean.strip())


def clean_html_output(raw_text):
    clean = raw_text.strip()
    if "```" in clean:
        m = re.search(r"```(?:html)?\s*(.*?)```", clean, flags=re.DOTALL | re.IGNORECASE)
        if m:
            clean = m.group(1).strip()
    body_m = re.search(r"<body[^>]*>(.*?)</body>", clean, flags=re.DOTALL | re.IGNORECASE)
    if body_m:
        clean = body_m.group(1).strip()
    return clean


def inspect_app_ad_inspiration(img_bytes):
    """فلتر صارم 100%: يرفض أي فساتين أو ملابس أو كرتون أو فواتير ورقية أو صور أشخاص — يقبل فقط بوسترات إعلانات تطبيقات/فنتك!"""
    check_prompt = """
Inspect this image EXTREMELY STRICTLY. Return JSON:
{
  "valid": true or false,
  "mood": "light" or "dark",
  "style_dna": "detailed description of visual layout, typography hierarchy, graphic shapes, colors, cards, icons, and creative composition",
  "reason": "short reason"
}

Return valid=true ONLY IF ALL of the following are true:
1. It is unmistakably a professional **mobile app / fintech / SaaS / digital service advertisement poster or social media ad graphic**.
2. It has intentional graphic design composition (headline/typography, visual cards, icons, or modern corporate ad layout).
3. It has NO dresses/fashion/clothing, NO cartoons/animals, NO food, NO blank paper invoice forms, NO spreadsheets, and NO large photos of real people/faces.

If there is ANY doubt, return valid=false.
"""
    try:
        res = parse_json_safely(
            call_gemini([types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"), check_prompt], expect_json=True)
        )
        ok = bool(res.get("valid", False))
        print(f"Strict App-Ad Filter -> valid={ok} | {res.get('reason', '')}")
        return ok, res
    except Exception as e:
        print(f"Filter error: {e}")
        return False, {}


def extract_urls_recursive(obj, found):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, str) and v.startswith("http"):
                kl = k.lower()
                if any(w in kl for w in ("image", "picture", "thumb", "media", "url")) and (
                    "scontent" in v or "fbcdn" in v or v.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
                ):
                    found.append(v)
            else:
                extract_urls_recursive(v, found)
    elif isinstance(obj, list):
        for item in obj:
            extract_urls_recursive(item, found)


def fetch_from_meta_ads_library(seen_urls):
    """المصدر 1: سحب إعلانات تطبيقات حقيقية من مكتبة إعلانات ميتا عبر مستودع promisingcoder/MetaAdsCollector"""
    searches = META_AD_SEARCHES.copy()
    random.shuffle(searches)
    for query, country in searches[:2]:
        try:
            print(f"[MetaAdsCollector] Searching Meta Ad Library: '{query}' ({country})")
            with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tf:
                out_json = tf.name
            cmd = ["meta-ads-collector", "-q", query, "-c", country, "-n", "12", "-o", out_json]
            subprocess.run(cmd, timeout=45, check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if os.path.exists(out_json) and os.path.getsize(out_json) > 10:
                with open(out_json, "r", encoding="utf-8") as f:
                    ads_data = json.load(f)
                urls = []
                extract_urls_recursive(ads_data, urls)
                urls = list(dict.fromkeys(urls))
                random.shuffle(urls)
                for u in urls[:12]:
                    if u in seen_urls:
                        continue
                    img_bytes = download_valid_image(u)
                    if not img_bytes:
                        continue
                    ok, info = inspect_app_ad_inspiration(img_bytes)
                    if ok:
                        return (
                            {"image": u, "url": f"https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country={country}&q={query}", "title": f"Meta Ad: {query}"},
                            img_bytes,
                            f"Meta Ad Library ({query})",
                            info,
                        )
        except Exception as e:
            print(f"[MetaAdsCollector] skipped due to: {e}")
    return None, None, "", {}


def fetch_from_design_portfolios(seen_urls):
    """المصدر 2: Behance و Dribbble فقط (بدون Pinterest وبفلتر صارم بدون أي fallback عشوائي!)"""
    queries = DESIGN_PORTFOLIO_QUERIES.copy()
    random.shuffle(queries)
    ddgs = DDGS(timeout=15)
    checked = 0

    for kw in queries:
        try:
            print(f"[Portfolio Search] {kw}")
            results = ddgs.images(query=kw, max_results=20)
            random.shuffle(results)
            for item in results:
                img_url = item.get("image")
                if not img_url or img_url in seen_urls or "pinterest" in img_url.lower():
                    continue
                img_bytes = download_valid_image(img_url)
                if not img_bytes:
                    continue
                checked += 1
                ok, info = inspect_app_ad_inspiration(img_bytes)
                if ok:
                    return item, img_bytes, kw, info
                if checked >= 18:
                    return None, None, "", {}
        except Exception as e:
            print(f"Portfolio search error: {e}")
    return None, None, "", {}


def find_verified_app_ad(seen_urls):
    # نحاول أولاً مكتبة إعلانات ميتا الحقيقية (MetaAdsCollector)
    res = fetch_from_meta_ads_library(seen_urls)
    if res[1] is not None:
        return res
    # ثم Behance/Dribbble بفلتر صارم 100%
    return fetch_from_design_portfolios(seen_urls)


def wrap_in_agency_shell(w, h, inner_html, logo_uri):
    html_body = re.sub(r"(\{\{|\{)?__?LOGO__?(\}\}|\})?", lambda _: logo_uri, inner_html)
    shell = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@500;600;700;800;900&display=swap" rel="stylesheet">
<script src="https://cdn.tailwindcss.com"></script>
<script src="https://unpkg.com/lucide@latest"></script>
<style>
  * { box-sizing: border-box; }
  html, body {
    width: __W__px;
    height: __H__px;
    margin: 0;
    padding: 0;
    overflow: hidden;
    position: relative;
    font-family: 'Cairo', sans-serif;
    direction: rtl;
  }
  .noise-overlay {
    position: absolute; inset: 0; pointer-events: none; z-index: 50; opacity: 0.04;
    background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
  }
  .glass-dark {
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.16);
    backdrop-filter: blur(16px);
    box-shadow: 0 20px 45px rgba(0, 0, 0, 0.25);
  }
  .glass-light {
    background: rgba(255, 255, 255, 0.88);
    border: 1px solid rgba(6, 35, 67, 0.12);
    backdrop-filter: blur(16px);
    box-shadow: 0 20px 45px rgba(6, 35, 67, 0.09);
  }
</style>
</head>
<body>
  <div class="noise-overlay"></div>
  <div style="width:__W__px; height:__H__px; overflow:hidden; position:relative;">
    __INNER__
  </div>
<script>
  if (window.lucide) { lucide.createIcons(); }
</script>
</body>
</html>"""
    return shell.replace("__W__", str(w)).replace("__H__", str(h)).replace("__INNER__", html_body)


def generate_graphic_ad_html(fmt, w, h, insp_bytes, insp_info, meta, feature):
    benefits_text = " | ".join(meta.get("user_benefits", []))
    fmt_rules = {
        "instagram": "مقاس عمودي 1080×1350 (بوست إنستقرام): تصميم جرافيك وتايبوغرافي فخم ومتوازن مع مساحات تنفس مريحة (p-12).",
        "facebook": "مقاس أفقي 1200×630 (منشور فيسبوك): توزيع أفقي ذكي بعمودين — العنوان والشعار والموقع والرقم في جهة، وبطاقات الفوائد والرسوم الجرافيكية في الجهة الأخرى (p-9).",
        "whatsapp": "مقاس طولي 1080×1920 (حالة واتساب): تصميم ستوري إعلاني فخم كامل الشاشة بخطوط كبيرة واضحة جداً على الجوال (p-14).",
    }[fmt]

    design_prompt = f"""
أنت مخرج فني ومصمم جرافيك إعلاني من الطراز العالمي (بمستوى حملات تمارا، STC Pay، Apple، و Stripe).
انظر جيداً إلى **إعلان الإلهام المرفق** (تحليل أسلوبه: {insp_info.get('style_dna', '')} | مزاجه: {insp_info.get('mood', 'dark')}).

مهمتك: تصميم **بوستر جرافيك إعلاني احترافي ومبدع بالكامل بـ Tailwind CSS** لتطبيق **(أمان الديون)** مستوحى من روح وتكوين إعلان الإلهام، **ولكن بدون أي صور شاشات جوال (No UI Screenshots) وبدون أي صور أشخاص أو وجوه أو أيدي أو أرواح نهائياً!**

العناصر التي يجب أن يتضمنها البوستر بوضوح وفخامة:
1. **الشعار الحقيقي:** `<img src="__LOGO__" class="..." />` بجانب اسم **أمان الديون** (دقة وأمان في متابعة حساباتكم).
2. **العنوان الرئيسي الجريء (Headline):** {meta.get('headline')}
3. **شرح الميزة والفائدة العملية للتاجر:** {meta.get('subheadline')}
4. **ماذا سيستفيد المستخدم (بطاقات جرافيك إبداعية / Bento Grid / مقارنة قبل وبعد / إحصائية بصرية مرسومة بالـ CSS و SVG):**
   {benefits_text}
5. **العرض والدعوة للتحميل:** جرّبه مجاناً لمدة 30 يوماً
6. **الموقع الإلكتروني ورقم التواصل (إلزامي وواضح جداً):**
   - الموقع: `debtaman.com`
   - واتساب والتواصل: `736664065`

المقاس المطلوب الآن: **{w}×{h} بيكسل**
{fmt_rules}

قواعد الإبداع البصري (اجعل التصميم يبهر العين كأنه مصمّم في وكالة عالمية!):
- استلهم التكوين والتوزيع والجرأة البصرية من إعلان الإلهام (مثلاً: شبكة Bento Grid عصرية، بطاقات مائلة بتداخل ثلاثي الأبعاد، مقارنة بصرية ذكية "قبل ❌ / بعد ✅"، رقم ضخم في الوسط، أو رسمة جرافيك SVG أنيقة لفاتورة رقمية أو إشعار واتساب أو درع حماية متوهج!).
- استخدم هوية أمان الديون بذكاء (تدرجات الكحلي الفخم `#062343`، الفضي، الأبيض/الكريمي الراقي، الأخضر الزمردي `#10b981`، الأحمر القرمزي `#dc2626`) مع حركات SVG فنية في الخلفية (أقواس منحنية مضيئة، خطوط هندسية دقيقة، نجوم/شرر ناعمة، دوائر توهج).
- استخدم أيقونات **Lucide** الاحترافية (`<i data-lucide="shield-check" class="w-8 h-8"></i>`، `file-check-2`, `bell-ring`, `cloud-check`, `calculator`, `check-circle-2`, `zap`, `lock`, `phone`, `globe`) وأيقونة **واتساب الرسمية** (`https://cdn.simpleicons.org/whatsapp/25D366`) بجانب الرقم `736664065`!
- **ممنوع** ذكر Google Play أو App Store، وممنوع أي صور خارجية غير `simpleicons`، وممنوع تماماً خروج أي عنصر عن أبعاد {w}×{h}.
- اكتب **كود HTML فقط** يبدأ بـ `<div class="w-full h-full relative overflow-hidden ...">` وينتهي بـ `</div>` بدون `<html>` أو `<body>` وبدون أي شرح.
"""
    contents = [design_prompt]
    if insp_bytes:
        contents.insert(0, types.Part.from_bytes(data=insp_bytes, mime_type="image/jpeg"))
    raw = call_gemini(contents, expect_json=False)
    cleaned = clean_html_output(raw)
    print(f"[{fmt}] Graphic HTML generated ({len(cleaned)} chars)")
    return cleaned


def fallback_graphic_html(fmt, meta):
    title = html.escape(meta.get("headline", "أدر دفتر ديونك بأمان واحترافية"))
    sub = html.escape(meta.get("subheadline", "حلول ذكية للتجار وأصحاب المحلات لإدارة الديون والفواتير"))
    benefits = meta.get("user_benefits", ["حساب تلقائي دقيق للأرصدة", "إرسال الفواتير بالواتساب", "حفظ سحابي آمن لحساباتك"])[:3]
    cards = "".join(
        f'<div class="glass-dark rounded-2xl p-5 flex items-center gap-4"><div class="w-12 h-12 rounded-xl bg-emerald-500/20 flex items-center justify-center shrink-0"><i data-lucide="check-circle-2" class="w-7 h-7 text-emerald-400"></i></div><div class="text-xl font-bold">{html.escape(b)}</div></div>'
        for b in benefits
    )
    if fmt == "facebook":
        return f"""
        <div class="w-full h-full bg-gradient-to-br from-[#062343] via-[#0a3360] to-[#031326] text-white p-9 flex items-center gap-8 relative">
          <div class="flex-1 flex flex-col justify-between h-full">
            <div class="flex items-center gap-4">
              <img src="__LOGO__" class="w-16 h-16 rounded-2xl border border-white/20 shadow-lg" />
              <div><div class="text-2xl font-black">أمان الديون</div><div class="text-sm text-slate-300">تجربة مجانية 30 يوماً</div></div>
            </div>
            <div><h1 class="text-4xl font-black leading-tight mb-3">{title}</h1><p class="text-lg text-slate-300">{sub}</p></div>
            <div class="glass-dark rounded-2xl px-5 py-3 flex items-center justify-between text-lg font-extrabold">
              <span dir="ltr" class="flex items-center gap-2"><i data-lucide="globe" class="w-5 h-5 text-sky-400"></i>debtaman.com</span>
              <span dir="ltr" class="flex items-center gap-2 text-emerald-300"><img src="https://cdn.simpleicons.org/whatsapp/25D366" class="w-5 h-5" />736664065</span>
            </div>
          </div>
          <div class="w-[460px] flex flex-col gap-4">{cards}</div>
        </div>"""
    return f"""
    <div class="w-full h-full bg-gradient-to-br from-[#062343] via-[#0a3360] to-[#031326] text-white p-12 flex flex-col justify-between relative">
      <div class="flex items-center justify-between">
        <div class="flex items-center gap-4">
          <img src="__LOGO__" class="w-20 h-20 rounded-2xl border border-white/20 shadow-xl" />
          <div><div class="text-3xl font-black">أمان الديون</div><div class="text-base text-slate-300">دقة وأمان في متابعة حساباتكم</div></div>
        </div>
        <div class="bg-emerald-500/20 border border-emerald-400/40 text-emerald-300 px-5 py-2 rounded-full font-extrabold text-lg">تجربة مجانية 30 يوماً</div>
      </div>
      <div class="my-4">
        <h1 class="text-6xl font-black leading-tight mb-5">{title}</h1>
        <p class="text-2xl text-slate-300 leading-relaxed">{sub}</p>
      </div>
      <div class="flex flex-col gap-4 my-2">{cards}</div>
      <div class="glass-dark rounded-2xl px-7 py-5 flex items-center justify-between text-2xl font-black">
        <span dir="ltr" class="flex items-center gap-3"><i data-lucide="globe" class="w-7 h-7 text-sky-400"></i>debtaman.com</span>
        <span dir="ltr" class="flex items-center gap-3 text-emerald-300"><img src="https://cdn.simpleicons.org/whatsapp/25D366" class="w-7 h-7" />736664065</span>
      </div>
    </div>"""


def render_all_formats(ad_id, insp_bytes, insp_info, meta, feature, logo_uri):
    out_dir = os.path.join("docs", "generated", ad_id)
    os.makedirs(out_dir, exist_ok=True)
    sizes = {
        "instagram": (1080, 1350),
        "facebook": (1200, 630),
        "whatsapp": (1080, 1920),
    }
    paths = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for fmt, (w, h) in sizes.items():
            try:
                inner = generate_graphic_ad_html(fmt, w, h, insp_bytes, insp_info, meta, feature)
            except Exception as e:
                print(f"[{fmt}] Graphic HTML error: {e}")
                inner = ""

            if len(inner) < 200 or "LOGO" not in inner:
                print(f"[{fmt}] Using graphic fallback")
                inner = fallback_graphic_html(fmt, meta)

            full_html = wrap_in_agency_shell(w, h, inner, logo_uri)
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
            page.set_content(full_html, wait_until="networkidle")
            page.wait_for_timeout(1300)
            out_path = os.path.join(out_dir, f"{fmt}.png")
            page.screenshot(path=out_path, type="png", clip={"x": 0, "y": 0, "width": w, "height": h})
            page.close()
            paths[fmt] = f"generated/{ad_id}/{fmt}.png"
        browser.close()
    return paths


def build_telegram_caption(short_copy):
    header = "✨ <b>تصميم أمان الديون الجاهز</b>\n\n"
    footer_escaped = "\n\n" + html.escape(AD_FOOTER)
    max_body = 1000 - len(header) - len(footer_escaped)
    body = short_copy.strip()
    if len(body) > max_body:
        body = body[: max_body - 3].rsplit(" ", 1)[0] + "..."
    return header + html.escape(body) + footer_escaped


def send_telegram_photo(img_bytes, caption, reply_markup=None):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto"
    data = {
        "chat_id": TELEGRAM_CHAT_ID,
        "caption": caption[:1020],
        "parse_mode": "HTML",
    }
    if reply_markup:
        data["reply_markup"] = json.dumps(reply_markup, ensure_ascii=False)
    resp = requests.post(
        url,
        data=data,
        files={"photo": ("ad.png", img_bytes, "image/png")},
        timeout=30,
    )
    if not resp.ok:
        print("Telegram sendPhoto error:", resp.text)


def send_telegram_message(text):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    for chunk in [text[i : i + 3900] for i in range(0, len(text), 3900)]:
        requests.post(
            url,
            data={"chat_id": TELEGRAM_CHAT_ID, "text": chunk, "parse_mode": "HTML", "disable_web_page_preview": True},
            timeout=20,
        )


def run_image_job(app_profile, history):
    feature, step_num, total_features = pick_next_feature()
    seen_urls = {item.get("image_url") for item in history}

    selected, insp_bytes, used_kw, insp_info = find_verified_app_ad(seen_urls)

    plan_prompt = f"""
أنت مدير إبداعي خبير في كتابة الإعلانات والبرومبتات الإبداعية لتطبيقات الفنتك وتتقن الإملاء العربي 100%.
معلومات تطبيق أمان الديون وشروطه الصارمة:
{app_profile}

ميزة اليوم التي نركز عليها:
- {feature['name']}: {feature['desc']}

تحليل إعلان الإلهام المرفق (إن وجد): {insp_info.get('style_dna', 'إعلان جرافيك عصري فخم لشركة فنتك')}

ملاحظة هامة: التصميم الجديد سيكون **تصميم جرافيك إبداعي نظيف بدون صور شاشات تطبيق وبدون أي أشخاص أو أرواح** — يركز على الشعار + شرح الميزة + ما سيستفيده التاجر + الموقع `debtaman.com` + الرقم `736664065`.

أعد لي JSON صالح 100% بهذه الحقول فقط:
{{
  "headline": "عنوان عربي ضخم وخاطف للعين من 4 إلى 7 كلمات بإملاء عربي سليم 100%",
  "subheadline": "جملة عربية قوية (10 إلى 16 كلمة) تشرح الميزة وإيش بيستفيد منها التاجر فعلياً",
  "user_benefits": [
    "فائدة عملية 1 للتاجر (4-7 كلمات قوية)",
    "فائدة عملية 2 للتاجر (4-7 كلمات قوية)",
    "فائدة عملية 3 للتاجر (4-7 كلمات قوية)"
  ],
  "ad_copy": "نص إعلاني عربي قصير وجذاب (3 أسطر فقط، بحد أقصى 320 حرفاً لأن الروابط الرسمية ستضاف تلقائياً أسفله) بلمسة يمنية حضرمية قريبة ومهنية وإملاء سليم 100% يبرز الميزة وفائدتها والتجربة المجانية 30 يوماً بدون تكرار الروابط",
  "flow_prompt": "أبدع هنا في كتابة برومبت عربي فني ومفصّل وجاهز للنسخ لأداة التصميم بالذكاء الاصطناعي (Flow) مستوحى بدقة من الإبداع البصري وتوزيع إعلان الإلهام المرفق، بحيث يبدأ بـ: صمّم إعلاناً جرافيكياً فخماً لتطبيق (أمان الديون) بالاعتماد على الصورة الأولى كمرجع للستايل العام وتوزيع العناصر والإضاءة والخطوط الفنية فقط (مع تجاهل نصوصها الأصلية وإزالة أي أشخاص أو أيدي إن وجدت)، واستخدم صورة الشعار المرفقة (درع أمان الديون) فقط بدون إضافة لقطات شاشة جوال، ثم صف بدقة المشهد الجرافيكي ثلاثي الأبعاد/العصري والأيقونات والألوان (#062343 كحلي، فضي، أخضر زمردي، أحمر قرمزي) واذكر النصوص العربية الدقيقة المطلوب كتابتها في الإعلان (العنوان + الفوائد + التجربة المجانية 30 يوماً + الموقع debtaman.com + رقم الواتساب 736664065) بجودة 4K بدون أي أشخاص أو أرواح أو ذكر Google Play."
}}
"""

    contents = [plan_prompt]
    if insp_bytes:
        contents.insert(0, types.Part.from_bytes(data=insp_bytes, mime_type="image/jpeg"))

    meta = parse_json_safely(call_gemini(contents, expect_json=True))

    ad_id = f"ad_{int(datetime.now(timezone.utc).timestamp())}"
    logo_uri = image_to_data_uri(LOGO_FILE)

    generated_paths = render_all_formats(ad_id, insp_bytes, insp_info, meta, feature, logo_uri)

    insp_local_rel = ""
    if insp_bytes:
        insp_local_rel = f"generated/{ad_id}/inspiration.jpg"
        with open(os.path.join("docs", insp_local_rel), "wb") as f:
            f.write(insp_bytes)

        insp_caption = (
            f"💡 <b>إعلان إلهامي حقيقي</b> ({html.escape(used_kw)})\n"
            f"🎯 ميزة اليوم ({step_num}/{total_features}): <b>{html.escape(feature['name'])}</b>"
        )
        send_telegram_photo(insp_bytes, insp_caption)

    main_img_path = os.path.join("docs", generated_paths["instagram"])
    with open(main_img_path, "rb") as f:
        main_img_bytes = f.read()

    short_copy = meta.get("ad_copy", "").strip()
    full_ad_copy = f"{short_copy}\n\n{AD_FOOTER}"
    our_caption = build_telegram_caption(short_copy)

    buttons = {
        "inline_keyboard": [
            [
                {"text": "📸 بوست إنستقرام", "callback_data": f"fmt:instagram:{ad_id}"},
                {"text": "📘 منشور فيسبوك", "callback_data": f"fmt:facebook:{ad_id}"},
            ],
            [
                {"text": "📱 حالة واتساب", "callback_data": f"fmt:whatsapp:{ad_id}"},
                {"text": "🔥 الكل (جميع المقاسات)", "callback_data": f"fmt:all:{ad_id}"},
            ],
        ]
    }
    send_telegram_photo(main_img_bytes, our_caption, reply_markup=buttons)

    entry = {
        "id": ad_id,
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "type": "image",
        "feature_name": feature["name"],
        "title": meta.get("headline", feature["name"]),
        "keyword": used_kw or "إبداع مباشر",
        "image_url": selected.get("image") if selected else generated_paths["instagram"],
        "inspiration_local": insp_local_rel or generated_paths["instagram"],
        "source_url": selected.get("url") if selected else "https://debtaman.com",
        "prompt": meta.get("flow_prompt", ""),
        "ad_copy": full_ad_copy,
        "generated": generated_paths,
    }
    history.insert(0, entry)
    save_json(HISTORY_FILE, history)
    print(f"Pure Graphic Corporate Ad {ad_id} generated and sent successfully!")


def run_video_job(app_profile, keywords, history):
    feature, step_num, total_features = pick_next_feature()
    seen_urls = {item.get("source_url") for item in history}
    random.shuffle(keywords)

    selected = None
    used_kw = ""
    ddgs = DDGS(timeout=15)

    for kw in keywords:
        try:
            results = ddgs.videos(query=kw, max_results=20)
            random.shuffle(results)
            for item in results:
                vid_url = item.get("content")
                if not vid_url or vid_url in seen_urls:
                    continue
                selected = item
                used_kw = kw
                break
            if selected:
                break
        except Exception as e:
            print(f"Video search error for '{kw}': {e}")

    if not selected:
        return

    vid_url = selected.get("content", "")
    title = selected.get("title", "فيديو إعلاني")
    desc = selected.get("description", "")
    images_dict = selected.get("images") or {}
    thumb_url = images_dict.get("large") or images_dict.get("medium") or "" if isinstance(images_dict, dict) else ""
    thumb_bytes = download_valid_image(thumb_url) if thumb_url else None

    prompt = f"""
أنت مخرج فيديوهات موشن جرافيك إعلانية قصيرة (Reels / TikTok / حالات واتساب).
معلومات التطبيق وشروطه الصارمة (ممنوع ظهور أشخاص أو وجوه أو أيدي أو أرواح نهائياً):
{app_profile}

ميزة اليوم المستهدفة للفيديو:
- {feature['name']}: {feature['desc']}

فيديو الإلهام: {title} — {desc}

أعد لي JSON صالح بهذه الحقول:
{{
  "storyboard": "خطوات ومشاهد الموشن جرافيك والتايبوغرافي (المشهد 1، المشهد 2، المشهد 3...) بدون أي أشخاص",
  "script": "السكريبت العربي الكامل (الهوك + التعليق الصوتي بلمسة يمنية حضرمية + النصوص على الشاشة + خاتمة التجربة المجانية 30 يوماً عبر debtaman.com والرقم 736664065)",
  "ad_copy": "نص منشور قصير (3 أسطر) يرافق الفيديو عند نشره"
}}
"""
    contents = [prompt]
    if thumb_bytes:
        contents.insert(0, types.Part.from_bytes(data=thumb_bytes, mime_type="image/jpeg"))

    data = parse_json_safely(call_gemini(contents, expect_json=True))

    caption = (
        f"🎬 <b>فكرة فيديو موشن جرافيك ({step_num}/{total_features})</b>\n"
        f"🎯 الميزة: <b>{html.escape(feature['name'])}</b>\n"
        f"🔗 <a href=\"{html.escape(vid_url)}\">رابط فيديو الإلهام</a>"
    )
    if thumb_bytes:
        send_telegram_photo(thumb_bytes, caption)

    msg = (
        f"🎬 <b>المشاهد:</b>\n{html.escape(data.get('storyboard', ''))}\n\n"
        f"📝 <b>السكريبت الجاهز (اضغط للنسخ):</b>\n<pre>{html.escape(data.get('script', ''))}</pre>"
    )
    send_telegram_message(msg)

    full_ad_copy = f"{data.get('ad_copy', '').strip()}\n\n{AD_FOOTER}"
    entry = {
        "id": f"vid_{int(datetime.now(timezone.utc).timestamp())}",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "type": "video",
        "feature_name": feature["name"],
        "title": title,
        "keyword": used_kw,
        "image_url": thumb_url,
        "source_url": vid_url,
        "prompt": data.get("script", ""),
        "ad_copy": full_ad_copy,
        "analysis": data.get("storyboard", ""),
        "generated": {},
    }
    history.insert(0, entry)
    save_json(HISTORY_FILE, history)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "image"
    app_profile, vid_kw = load_app_profile()
    history = load_json(HISTORY_FILE, [])

    if mode in ("image", "both"):
        run_image_job(app_profile, history)
    if mode in ("video", "both"):
        run_video_job(app_profile, vid_kw, history)


if __name__ == "__main__":
    main()

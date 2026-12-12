import os
import re
import sys
import io
import json
import html
import time
import base64
import random
from datetime import datetime, timezone
import requests
from PIL import Image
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
    "gemini-3.6-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.1-flash-lite",
]

WA_SVG = '<svg viewBox="0 0 24 24" fill="#25D366" class="inline-block w-6 h-6 shrink-0"><path d="M12.031 2c-5.516 0-9.969 4.453-9.969 9.969 0 1.766.469 3.484 1.344 5l-1.406 5.156 5.281-1.375c1.469.797 3.109 1.219 4.75 1.219 5.516 0 9.969-4.453 9.969-9.969S17.547 2 12.031 2zm5.813 14.125c-.25.703-1.438 1.344-2 1.422-.516.078-1.172.109-1.906-.125-.453-.141-1.031-.344-1.766-.656-3.078-1.328-5.094-4.438-5.25-4.641-.156-.203-1.25-1.672-1.25-3.188 0-1.516.781-2.266 1.063-2.578.281-.313.609-.391.813-.391.203 0 .406.016.578.016.188 0 .438-.078.688.516.25.609.859 2.094.938 2.25.078.156.125.344.031.547-.094.203-.156.328-.313.5-.156.172-.328.391-.469.516-.156.156-.328.328-.141.641.188.313.844 1.391 1.813 2.25 1.25 1.109 2.297 1.453 2.609 1.609.313.156.5.125.688-.078.188-.203.797-.938 1.016-1.25.219-.313.438-.266.734-.156.297.109 1.875.891 2.203 1.047.328.156.547.234.625.359.078.125.078.734-.172 1.438z"/></svg>'

CREATIVE_SPARKS = [
    {
        "name": "شعار عملاق في المنتصف + عبارة واحدة + مدارات منحنية",
        "direction": "بوستر مينيماليست فخم جداً (أسلوب Apple): ضع الشعار كبطل ضخم في قلب التصميم داخل دائرة أو Squircle متناسقة الألوان، محاطاً بحلقات وخطوط SVG منحنية تدور حوله، مع عبارة واحدة فقط قوية ومختصرة جداً ومساحات تنفس واسعة.",
    },
    {
        "name": "تكوين غير متماثل + شعار ضخم على الجانب + أمواج منسابة",
        "direction": "تصميم غير متماثل (Asymmetric Editorial): ضع الشعار بحجم كبير على جهة اليمين أو اليسار مدمجاً بأناقة في الخلفية، وارسم أمواجاً وانحناءات SVG انسيابية تقطع الخلفية الفاتحة الراقية (أبيض كريمي أو فضي) مع نص جريء متناسق في الجهة المقابلة.",
    },
    {
        "name": "كلمة/رقم عملاق + خطوط حركية منحنية + شعار جانبي",
        "direction": "بوستر تايبوغرافي جريء (Swiss Poster): اجعل كلمة أو رقماً ضخماً جداً يملأ مساحة كبيرة مع خطوط وانحناءات SVG ديناميكية تبرز الحركة والسرعة، وضع الشعار بشكل إبداعي في الجانب أو الأعلى مع فائدة واحدة مركّزة.",
    },
    {
        "name": "الكلام يلتف حول الشعار + ألوان متباينة + أشكال عضوية",
        "direction": "تكوين حر غير تقليدي: ارسم أشكالاً عضوية وموجات لونية (كحلي وأخضر زمردي على خلفية نظيفة أو العكس)، واجعل الشعار نقطة الارتكاز والرسائل القصيرة تتوزع حوله بحرية وتناغم فني.",
    },
    {
        "name": "تقسيم بموجة SVG حرة + مقارنة بصرية سريعة",
        "direction": "خلفية مقسومة بموجة SVG منحنية سلسة بين الكحلي الداكن والأبيض الفاخر، الشعار مدمج في منطقة الالتقاء، وعبارة قوية توضح الفرق الذي يقدمه التطبيق بأسلوب بصري نقي.",
    },
    {
        "name": "إبداع حر مفتوح 100% على ذوق المخرج الفني",
        "direction": "تحرر من القوالب المعتادة! ابتكر تكويناً بصرياً غير متوقع: تداخل دوائر هندسية وخطوط متموجة رفيعة، وشعار كبير مائل قليلاً مع هالة إضاءة متناسقة، وعبارة بيعية واحدة تخطف الأنفاس.",
    },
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

    vid_kw = ["mobile app motion graphics promo video", "fintech app commercial animation typography"]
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


def pick_next_feature_and_spark():
    features = load_features()
    state = load_json(STATE_FILE, {"used_feature_names": [], "cycle": 1, "last_spark_idx": -1})
    used_names = state.get("used_feature_names", [])

    remaining = [f for f in features if f["name"] not in used_names]
    if not remaining:
        used_names = []
        state["cycle"] = state.get("cycle", 1) + 1
        remaining = features

    chosen_feature = remaining[0]
    used_names.append(chosen_feature["name"])

    indices = [i for i in range(len(CREATIVE_SPARKS)) if i != state.get("last_spark_idx", -1)]
    spark_idx = random.choice(indices)
    chosen_spark = CREATIVE_SPARKS[spark_idx]

    state["used_feature_names"] = used_names
    state["used_features"] = list(range(1, len(used_names) + 1))
    state["total_features"] = len(features)
    state["last_spark_idx"] = spark_idx
    save_json(STATE_FILE, state)
    return chosen_feature, chosen_spark, len(used_names), len(features)


def prepare_logo_data_uri(path):
    """قص ذكي للهامش الفارغ حول الدرع ليظهر الشعار بحجم بارز ومنسجم داخل الإطارات الدائرية والمنحنية"""
    if not path or not os.path.exists(path):
        return ""
    img = Image.open(path).convert("RGBA")
    w, h = img.size
    # قص 13% من الأطراف الفارغة حول الدرع ليملأ الأيقونة بأناقة
    mx, my = int(w * 0.13), int(h * 0.13)
    img = img.crop((mx, my, w - mx, h - my))
    img.thumbnail((650, 650))
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")


def call_gemini(contents, expect_json=False):
    client = genai.Client(api_key=GEMINI_API_KEY)
    last_err = None
    for attempt in range(3):
        for model_name in GEMINI_MODELS:
            try:
                print(f"[Attempt {attempt + 1}] Trying Gemini model: {model_name}")
                cfg = types.GenerateContentConfig(response_mime_type="application/json") if expect_json else None
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=cfg,
                )
                if response and response.text:
                    return response.text.strip()
            except Exception as e:
                err_str = str(e)
                print(f"Model {model_name} failed: {err_str}")
                last_err = e
                if "503" in err_str or "429" in err_str or "UNAVAILABLE" in err_str:
                    time.sleep(5 * (attempt + 1))
        time.sleep(8)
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


def wrap_in_agency_shell(w, h, inner_html, logo_uri):
    html_body = inner_html
    # 1. استبدال أي وسم <img> يستخدم simpleicons أو WA_ICON بالكامل قبل أي استبدال نصي لتجنب كسر HTML
    html_body = re.sub(
        r'<img\b[^>]*?(?:simpleicons\.org/whatsapp|WA_ICON)[^>]*?>',
        lambda _: WA_SVG,
        html_body,
        flags=re.DOTALL | re.IGNORECASE,
    )
    # 2. استبدال أي رمز نصي مستقل __WA_ICON__
    html_body = re.sub(r'(?:\{\{|\{)?__?WA_ICON__?(?:\}\}|\})?', lambda _: WA_SVG, html_body)
    # 3. استبدال الشعار
    html_body = re.sub(r'(?:\{\{|\{)?__?LOGO__?(?:\}\}|\})?', lambda _: logo_uri, html_body)

    if logo_uri and logo_uri not in html_body:
        badge = f'<div style="position:absolute;top:28px;right:28px;z-index:40;display:flex;align-items:center;gap:12px;"><img src="{logo_uri}" style="width:58px;height:58px;border-radius:16px;object-fit:cover;box-shadow:0 10px 25px rgba(0,0,0,0.25);" /><span style="font-weight:900;font-size:20px;color:#062343;">أمان الديون</span></div>'
        html_body = f'<div style="position:relative;width:100%;height:100%;">{badge}{html_body}</div>'

    shell = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Almarai:wght@700;800&family=Cairo:wght@500;700;800;900&family=Tajawal:wght@500;700;800;900&display=swap" rel="stylesheet">
<script src="https://cdn.tailwindcss.com"></script>
<script src="https://unpkg.com/lucide@latest"></script>
<script src="https://unpkg.com/@phosphor-icons/web"></script>
<style>
  * { box-sizing: border-box; -webkit-font-smoothing: antialiased; text-rendering: geometricPrecision; }
  html, body {
    width: __W__px;
    height: __H__px;
    margin: 0;
    padding: 0;
    overflow: hidden;
    position: relative;
    font-family: 'Tajawal', 'Cairo', sans-serif;
    direction: rtl;
  }
  .font-cairo { font-family: 'Cairo', sans-serif !important; }
  .font-tajawal { font-family: 'Tajawal', sans-serif !important; }
  .font-almarai { font-family: 'Almarai', sans-serif !important; }
  .font-display { font-family: 'Cairo', 'Almarai', sans-serif; }
  .noise-overlay {
    position: absolute; inset: 0; pointer-events: none; z-index: 50; opacity: 0.03;
    background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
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


def generate_freeform_ad_html(fmt, w, h, spark, meta, feature):
    fmt_size_note = {
        "instagram": "1080×1350 (بوست إنستقرام عمودي)",
        "facebook": "1200×630 (منشور فيسبوك أفقي)",
        "whatsapp": "1080×1920 (حالة واتساب طولية كاملة)",
    }[fmt]

    extra_points = meta.get("optional_points") or []
    points_str = "\n".join(f"- {p}" for p in extra_points) if extra_points else "(لا تُضف نقاطاً إضافية — اجعله تصميماً مينيماليست بعبارة واحدة قوية فقط!)"

    design_prompt = f"""
أنت فنان جرافيك ومخرج إبداعي حر (Creative Graphic Artist) تصمم إعلانات احترافية خالية من الأخطاء التقنية.

شرارة الإبداع لهذا التصميم:
- الفكرة البصرية: {spark['name']}
- التوجيه الحر: {spark['direction']}

المحتوى:
- العبارة الأساسية الجريئة: {meta.get('headline')}
- سطر مكمل اختياري: {meta.get('subheadline', '')}
- نقاط اختيارية: {points_str}
- التطبيق: أمان الديون
- الشعار (`__LOGO__`)
- شريط التواصل الثابت (مهم جداً أن يبقى بالكامل داخل حدود التصميم في الأسفل): **`debtaman.com`** | **`736664065`** | **تجربة 30 يوماً مجاناً** (دون ذكر Google Play أو App Store).

المقاس: **{fmt_size_note}** ({w}×{h} بيكسل).

قواعد صارمة لجودة الشعار والخطوط والانضباط البصري (مهم جداً!):
1. **تنسيق الشعار بشكل احترافي مندمج:** خلفية صورة `__LOGO__` لونها كحلي داكن؛ لذلك **ممنوع وضع مربع الشعار داخل دائرة بيضاء أو ترك حواف بيضاء حوله!** بدلاً من ذلك ضعه داخل حاوية تملؤها الصورة بالكامل مع ظل وتوهج متناسق مع ألوان البوستر هكذا:
   `<div class="overflow-hidden rounded-[28px] shadow-2xl border-2 border-[#062343]/20"><img src="__LOGO__" class="w-full h-full object-cover" /></div>` (أو `rounded-full` إذا أردت شكل دائرة — المهم `overflow-hidden` وبدون `padding` وبدون خلفية بيضاء داخله!). ولا تبتكر شعاراً نصياً آخر في الزاوية إذا وضعت `__LOGO__` بالفعل في التصميم!
2. **الخطوط العربية النظيفة وتباعد الأسطر:** اختر الخط الأنسب لأسلوب البوستر من هذه الكلاسات (`font-cairo` أو `font-tajawal` أو `font-almarai`). أعطِ العناوين تباعد أسطر مريح (`leading-[1.35]` أو `leading-snug`) ومسافة واضحة بين العناصر حتى لا تتصادم الحروف أو التشكيل (`اً`) أبداً!
3. **أيقونة الواتساب:** لوضع أيقونة واتساب، اكتب الرمز النصي `__WA_ICON__` وحده مباشرة بين النصوص (مثلاً: `<span class="flex items-center gap-2">__WA_ICON__ 736664065</span>`). **ممنوع تماماً** وضع `__WA_ICON__` داخل `<img src="...">`!
4. **رسم الخطوط والانحناءات بالـ SVG:** ارسم أمواجاً وانحناءات وحلقات مدارية وأشكالاً عضوية بالـ `<svg>` مباشرة خلف المحتوى لتكون متناسقة مع ألوان التصميم (كحلي `#062343`، أبيض/كريمي ناعم، أخضر زمردي `#10b981`، أحمر قرمزي `#dc2626`).
5. **ثبات الإطار بدون قص:** اجعل الحاوية الرئيسية `class="w-full h-full flex flex-col justify-between p-10 relative overflow-hidden"` (أو وزّع العناصر مع ضمان بقاء شريط `debtaman.com` و `736664065` ظاهراً بالكامل في الأسفل `z-30` بعيداً عن الحافة!).
6. **ممنوع:** صور شاشات التطبيق، صور الأشخاص أو الوجوه أو الأيدي أو الأرواح، أو روابط صور `http`.
7. **حقائق التطبيق:** تصنيف العملاء هو (أحمر: عليه فلوس، أزرق: له فلوس، أخضر: مسدّد بالكامل) فقط.
8. أعد **كود HTML فقط** يبدأ بـ `<div class="w-full h-full ...">` وينتهي بـ `</div>`.
"""
    raw = call_gemini([design_prompt], expect_json=False)
    cleaned = clean_html_output(raw)
    print(f"[{fmt}] Freeform HTML generated ({len(cleaned)} chars)")
    return cleaned


def fallback_freeform_html(fmt, meta):
    title = html.escape(meta.get("headline", "أمان الديون.. حساباتك في أمان"))
    return f"""
    <div class="w-full h-full bg-[#fafaf9] text-[#062343] p-12 flex flex-col justify-between items-center text-center relative overflow-hidden font-tajawal">
      <svg viewBox="0 0 1000 1000" class="absolute inset-0 w-full h-full pointer-events-none opacity-25">
        <path d="M-100,250 C250,50 650,450 1100,150" fill="none" stroke="#062343" stroke-width="3" />
        <path d="M-100,750 C300,950 700,550 1100,820" fill="none" stroke="#10b981" stroke-width="4" />
        <circle cx="500" cy="430" r="240" fill="none" stroke="#062343" stroke-width="2" stroke-dasharray="10 10" />
      </svg>
      <div class="z-10 bg-emerald-100 text-emerald-900 px-6 py-2 rounded-full font-extrabold text-lg">تجربة مجانية 30 يوماً</div>
      <div class="z-10 flex flex-col items-center gap-8 my-auto">
        <div class="w-44 h-44 rounded-[36px] overflow-hidden shadow-2xl border-2 border-[#062343]/20"><img src="__LOGO__" class="w-full h-full object-cover" /></div>
        <h1 class="font-almarai text-6xl font-extrabold leading-[1.35] max-w-3xl">{title}</h1>
      </div>
      <div class="z-10 w-full bg-[#062343] text-white rounded-3xl px-8 py-5 flex items-center justify-between text-2xl font-black shadow-xl">
        <span dir="ltr">🌐 debtaman.com</span>
        <span dir="ltr" class="flex items-center gap-3 text-emerald-300">__WA_ICON__ 736664065</span>
      </div>
    </div>"""


def render_all_formats(ad_id, spark, meta, feature, logo_uri):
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
                inner = generate_freeform_ad_html(fmt, w, h, spark, meta, feature)
            except Exception as e:
                print(f"[{fmt}] Freeform HTML error: {e}")
                inner = ""

            if len(inner) < 150 or "<div" not in inner.lower():
                inner = fallback_freeform_html(fmt, meta)

            full_html = wrap_in_agency_shell(w, h, inner, logo_uri)
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
            page.set_content(full_html, wait_until="networkidle")
            page.evaluate("() => document.fonts.ready")
            page.wait_for_timeout(1200)
            out_path = os.path.join(out_dir, f"{fmt}.png")
            page.screenshot(path=out_path, type="png", clip={"x": 0, "y": 0, "width": w, "height": h})
            page.close()
            paths[fmt] = f"generated/{ad_id}/{fmt}.png"
        browser.close()
    return paths


def build_telegram_caption(short_copy, step_num, total_features, feature_name, spark_name):
    header = f"✨ <b>أمان الديون — ميزة ({step_num}/{total_features}): {html.escape(feature_name)}</b>\n🎨 الفكرة الفنية: <i>{html.escape(spark_name)}</i>\n\n"
    footer_escaped = "\n\n" + html.escape(AD_FOOTER)
    max_body = 1000 - len(header) - len(footer_escaped)
    body = short_copy.strip()
    if len(body) > max_body:
        body = body[: max_body - 3].rsplit(" ", 1)[0] + "..."
    return header + html.escape(body) + footer_escaped


def send_telegram_photo(img_bytes, caption, reply_markup=None):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto"
    if len(img_bytes) > 9_000_000:
        im = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=94)
        img_bytes = buf.getvalue()
        fname, mime = "ad.jpg", "image/jpeg"
    else:
        fname, mime = "ad.png", "image/png"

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
        files={"photo": (fname, img_bytes, mime)},
        timeout=40,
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
    feature, spark, step_num, total_features = pick_next_feature_and_spark()

    plan_prompt = f"""
أنت مخرج فني وكاتب إعلانات مبدع لا يحب التكرار ولا القوالب المعلبة!

معلومات تطبيق أمان الديون وشروطه:
{app_profile}
تنبيه الحقائق: تصنيف العملاء هو (أحمر: عليه فلوس، أزرق: له فلوس، أخضر: مسدّد بالكامل) فقط.

ميزة اليوم:
- {feature['name']}: {feature['desc']}

الشرارة الفنية المقترحة لهذا البوستر:
- {spark['name']}: {spark['direction']}

أعد لي JSON صالح 100% بهذه الحقول (كن حراً ومبدعاً في كثافة النص!):
{{
  "headline": "عبارة عربية قوية جداً وخاطفة للعين (4 إلى 7 كلمات بإملاء سليم 100%)",
  "subheadline": "جملة قصيرة تشرح الفائدة للتاجر — أو اتركها فارغة \"\" إذا اخترت تصميماً يعتمد على عبارة واحدة فقط!",
  "optional_points": ["نقطة اختيارية قصيرة جداً (أو اجعل القائمة فارغة [] إذا التصميم مينيماليست بعبارة واحدة فقط!)"],
  "ad_copy": "نص إعلاني عربي جذاب (3 أسطر، بحد أقصى 280 حرفاً لأن الروابط الرسمية ستضاف أسفله) بلمسة يمنية حضرمية قريبة ومهنية وإملاء سليم 100% يبرز الميزة والتجربة المجانية 30 يوماً",
  "flow_prompt": "اكتب هنا برومبت عربي فني ومبدع جداً لأداة (Flow) مع إرفاق شعار أمان الديون فقط، بحيث يصف تكويناً حراً مبتكراً ({spark['name']}) فيه خطوط وانحناءات فنية وتغيير إبداعي لموقع وحجم الشعار، مع العبارة العربية والـ CTA (تجربة 30 يوماً مجاناً - debtaman.com - 736664065) بجودة 4K بدون أي أشخاص أو أرواح أو ذكر Google Play."
}}
"""

    meta = parse_json_safely(call_gemini([plan_prompt], expect_json=True))

    ad_id = f"ad_{int(datetime.now(timezone.utc).timestamp())}"
    logo_uri = prepare_logo_data_uri(LOGO_FILE)

    generated_paths = render_all_formats(ad_id, spark, meta, feature, logo_uri)

    main_img_path = os.path.join("docs", generated_paths["instagram"])
    with open(main_img_path, "rb") as f:
        main_img_bytes = f.read()

    short_copy = meta.get("ad_copy", "").strip()
    full_ad_copy = f"{short_copy}\n\n{AD_FOOTER}"
    our_caption = build_telegram_caption(short_copy, step_num, total_features, feature["name"], spark["name"])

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
        "style_name": spark["name"],
        "title": meta.get("headline", feature["name"]),
        "keyword": spark["name"],
        "image_url": generated_paths["instagram"],
        "inspiration_local": generated_paths["instagram"],
        "source_url": "https://debtaman.com",
        "prompt": meta.get("flow_prompt", ""),
        "ad_copy": full_ad_copy,
        "generated": generated_paths,
    }
    history.insert(0, entry)
    save_json(HISTORY_FILE, history)
    print(f"Freeform Ad {ad_id} ({spark['name']}) generated and sent successfully!")


def run_video_job(app_profile, keywords, history):
    feature, spark, step_num, total_features = pick_next_feature_and_spark()
    prompt = f"""
أنت مخرج فيديوهات موشن جرافيك إعلانية قصيرة (Reels / TikTok / حالات واتساب).
معلومات التطبيق وشروطه الصارمة (ممنوع ظهور أشخاص أو وجوه أو أيدي أو أرواح نهائياً):
{app_profile}

ميزة اليوم المستهدفة للفيديو:
- {feature['name']}: {feature['desc']}

أعد لي JSON صالح بهذه الحقول:
{{
  "title": "عنوان جذاب لفكرة الفيديو",
  "storyboard": "خطوات ومشاهد الموشن جرافيك والتايبوغرافي (المشهد 1، المشهد 2، المشهد 3، المشهد 4...) بحركات وانحناءات احترافية بدون أي أشخاص",
  "script": "السكريبت العربي الكامل (الهوك القوي في أول 3 ثوانٍ + التعليق الصوتي بلمسة يمنية حضرمية + النصوص على الشاشة + خاتمة التجربة المجانية 30 يوماً عبر debtaman.com والرقم 736664065)",
  "ad_copy": "نص منشور قصير (3 أسطر) يرافق الفيديو عند نشره"
}}
"""
    data = parse_json_safely(call_gemini([prompt], expect_json=True))

    msg = (
        f"🎬 <b>فكرة فيديو موشن جرافيك ({step_num}/{total_features})</b>\n"
        f"🎯 الميزة: <b>{html.escape(feature['name'])}</b>\n\n"
        f"🎥 <b>المشاهد:</b>\n{html.escape(data.get('storyboard', ''))}\n\n"
        f"📝 <b>السكريبت الجاهز (اضغط للنسخ):</b>\n<pre>{html.escape(data.get('script', ''))}</pre>"
    )
    send_telegram_message(msg)

    full_ad_copy = f"{data.get('ad_copy', '').strip()}\n\n{AD_FOOTER}"
    entry = {
        "id": f"vid_{int(datetime.now(timezone.utc).timestamp())}",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "type": "video",
        "feature_name": feature["name"],
        "title": data.get("title", feature["name"]),
        "keyword": "موشن جرافيك إبداعي",
        "image_url": "",
        "source_url": "https://debtaman.com",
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

import os
import re
import sys
import io
import json
import html
import base64
import random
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

# 8 مدارس تصميم عالمية تتبدل تلقائياً كل مرة لإبداع متجدد لا يتكرر
ART_DIRECTIONS = [
    {
        "id": "apple_bento_dark",
        "name": "شبكة Bento Grid داكنة بمستوى Apple",
        "brief": "خلفية كحلي ملكي داكن جداً (#04172d إلى #082d54) مع شبكة Bento Grid هندسية منظمة من 3-4 بطاقات زجاجية بمقاسات متفاوتة (بطاقة كبيرة للميزة الرئيسية بأيقونة Phosphor Duotone ضخمة + بطاقتين فرعيتين للفوائد + بطاقة للعرض المجاني 30 يوماً) وتوهج أزرق سماوي وزمردي ناعم.",
    },
    {
        "id": "luxury_ivory_editorial",
        "name": "تصميم فاتح كريمي فاخر بمستوى البنوك العالمية",
        "brief": "خلفية فاتحة راقية جداً (أبيض كريمي #f8fafc إلى #eef2f6) مع خطوط هندسية كحلية خفيفة وتايبوغرافي كحلي داكن ضخم (#062343) وبطاقات بيضاء نقية بظلال ناعمة فخمة وإطارات ملونة ذكية (أخضر زمردي #059669 وأحمر قرمزي #dc2626) تبرز شعار الدرع بقوة.",
    },
    {
        "id": "before_after_power",
        "name": "مقارنة بصرية جريئة (قبل ❌ مقابل بعد ✅)",
        "brief": "تصميم مقسوم بصرياً بذكاء: بطاقة حمراء داكنة أنيقة توضح معاناة التاجر بالدفتر الورقي القديم ❌، تقابلها بطاقة خضراء زمردية مضيئة ومرتفعة قليلاً توضح الحل الاحترافي مع أمان الديون ✅، مع خطوط ربط SVG أنيقة وعنوان رئيسي جريء في الأعلى.",
    },
    {
        "id": "whatsapp_spotlight",
        "name": "إشعار واتساب تفاعلي مرسوم بالجرافيك الفائق",
        "brief": "خلفية كحلي عميق مع توهج أخضر زمردي (#10b981)، يتوسطها تصميم جرافيكي فخم لبطاقة رسالة/إشعار واتساب رسمية (مرسومة بالـ HTML/CSS وأيقونة واتساب الرسمية) تعرض مثالاً واقعياً للفائدة (مثل إشعار فاتورة أو سند قبض معتمد أو كشف حساب) محاطة بشارات فوائد طائرة.",
    },
    {
        "id": "big_stat_hero",
        "name": "رقم وإحصائية ضخمة تخطف العين (Typography Hero)",
        "brief": "تصميم جريء يضع رقماً أو كلمة ضخمة جداً بتدرج لوني لامع (مثل: '0 أخطاء' أو 'ثانيتين' أو '30 يوماً' أو 'ضغطة زر') كعنصر بصري عملاق في قلب البوستر، محاطاً بأقواس SVG هندسية مضيئة وبطاقات فوائد منظمة بالأسفل.",
    },
    {
        "id": "diagonal_corporate_split",
        "name": "تقسيم قطري ديناميكي فخم لشركات الفنتك",
        "brief": "خلفية مقسومة بزاوية هندسية ناعمة بين الكحلي الداكن (#062343) والأبيض النظيف أو الفضي الفاتح، مع شعار الدرع بارز في نقطة الالتقاء وبطاقات فوائد عائمة بظلال عميقة وأيقونات Phosphor Duotone كبيرة.",
    },
    {
        "id": "glass_shield_vault",
        "name": "درع الأمان الزجاجي المتوهج (Glassmorphism)",
        "brief": "خلفية داكنة فخمة مع شبكة نقاط دقيقة وهالة إضاءة خلفية مركزية، يتوسطها لوح زجاجي كبير فخم يعرض أيقونة كبيرة معبّرة عن الميزة + شرح واضح للفوائد بترتيب هرمي أنيق وخطوط إضاءة SVG رفيعة.",
    },
    {
        "id": "steps_flow_123",
        "name": "تصميم انسيابي 1-2-3 يوضح السهولة الفائقة",
        "brief": "خلفية نظيفة عصرية (فاتحة رمادي-أبيض أو كحلي متدرج) تعرض مساراً بصرياً مرتباً من 3 خطوات مرقمة (01 - 02 - 03) مرتبطة بخطوط وسهام SVG أنيقة توضح كيف تسهل الميزة حياة التاجر في ثوانٍ.",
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


def pick_next_feature_and_style():
    features = load_features()
    state = load_json(STATE_FILE, {"used_feature_names": [], "cycle": 1, "style_idx": 0})
    used_names = state.get("used_feature_names", [])

    remaining = [f for f in features if f["name"] not in used_names]
    if not remaining:
        used_names = []
        state["cycle"] = state.get("cycle", 1) + 1
        remaining = features

    chosen_feature = remaining[0]
    used_names.append(chosen_feature["name"])

    style_idx = state.get("style_idx", 0) % len(ART_DIRECTIONS)
    chosen_style = ART_DIRECTIONS[style_idx]

    state["used_feature_names"] = used_names
    state["used_features"] = list(range(1, len(used_names) + 1))
    state["total_features"] = len(features)
    state["style_idx"] = (style_idx + 1) % len(ART_DIRECTIONS)
    save_json(STATE_FILE, state)
    return chosen_feature, chosen_style, len(used_names), len(features)


def image_to_data_uri(path):
    if not path or not os.path.exists(path):
        return ""
    img = Image.open(path).convert("RGBA")
    img.thumbnail((800, 800))
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")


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


def wrap_in_agency_shell(w, h, inner_html, logo_uri):
    html_body = re.sub(r"(\{\{|\{)?__?LOGO__?(\}\}|\})?", lambda _: logo_uri, inner_html)
    shell = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Alexandria:wght@500;700;800;900&family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&display=swap" rel="stylesheet">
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
    font-family: 'IBM Plex Sans Arabic', sans-serif;
    direction: rtl;
  }
  h1, h2, h3, .font-display {
    font-family: 'Alexandria', sans-serif !important;
  }
  .noise-overlay {
    position: absolute; inset: 0; pointer-events: none; z-index: 50; opacity: 0.038;
    background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
  }
  .glass-dark {
    background: rgba(255, 255, 255, 0.075);
    border: 1px solid rgba(255, 255, 255, 0.16);
    backdrop-filter: blur(18px);
    box-shadow: 0 24px 50px rgba(0, 0, 0, 0.28);
  }
  .glass-light {
    background: rgba(255, 255, 255, 0.92);
    border: 1px solid rgba(6, 35, 67, 0.10);
    backdrop-filter: blur(18px);
    box-shadow: 0 20px 45px rgba(6, 35, 67, 0.08);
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


def generate_graphic_ad_html(fmt, w, h, style, meta, feature):
    benefits_text = "\n".join(f"- {b}" for b in meta.get("user_benefits", []))
    fmt_rules = {
        "instagram": "مقاس عمودي 1080×1350 (بوست إنستقرام): توزيع فاخر ومتوازن بهوامش p-12، عنوان ضخم بخط Alexandria (text-5xl أو text-6xl)، قلب بصري إبداعي كبير في الوسط، وشريط أسفل أنيق يجمع debtaman.com والواتساب 736664065.",
        "facebook": "مقاس أفقي 1200×630 (منشور فيسبوك): توزيع أفقي بعمودين متوازنين بهوامش p-9 — عمود للشعار والعنوان والموقع والرقم، وعمود للعناصر البصرية الإبداعية والفوائد بدون أي تزاحم أو قص.",
        "whatsapp": "مقاس طولي 1080×1920 (حالة واتساب): تصميم ستوري إعلاني فاخر كامل الشاشة بهوامش p-14 وخطوط عريضة جداً ومقروءة بسهولة على شاشة الجوال.",
    }[fmt]

    design_prompt = f"""
أنت مخرج فني (Senior Art Director) ومصمم جرافيك عالمي تصمم حملات إعلانية فائقة الجودة (بمستوى Apple و Tamara و STC Pay و Stripe) باستخدام **Tailwind CSS** و **SVG**.

المدرسة الإبداعية المطلوبة اليوم (التزم بها بدقة وابتكر داخلها!):
- اسم الأسلوب: {style['name']}
- التوجيه الفني: {style['brief']}

محتوى الإعلان لتطبيق **(أمان الديون)**:
- الشعار: `<img src="__LOGO__" class="..." />` مع اسم **أمان الديون** (دقة وأمان في متابعة حساباتكم)
- العنوان الرئيسي (استخدم كلاس `font-display` ليظهر بخط Alexandria الإعلاني الفخم!): {meta.get('headline')}
- شرح الميزة وفائدتها: {meta.get('subheadline')}
- الرقم / الكلمة البصرية البارزة: {meta.get('hero_highlight', '30 يوماً مجاناً')}
- فوائد ملموسة سيستفيد منها التاجر:
{benefits_text}
- شريط التواصل والعرض (إلزامي وواضح جداً وأنيق في الأسفل):
  * العرض: **جرّبه مجاناً 30 يوماً**
  * الموقع: **`debtaman.com`**
  * واتساب والتواصل: **`736664065`** (بجانب أيقونة واتساب الرسمية `https://cdn.simpleicons.org/whatsapp/25D366`)

المقاس المطلوب: **{w}×{h} بيكسل**
{fmt_rules}

أدوات ومكتبات GitHub المفتوحة الجاهزة لك داخل الصفحة (استغلها لإبداع بصري استثنائي!):
1. **أيقونات Phosphor Duotone الفخمة (ثنائية اللون):** استخدمها بكثرة بحجم كبير داخل البطاقات هكذا:
   `<i class="ph-duotone ph-shield-check text-5xl text-emerald-400"></i>`
   (أمثلة مضمونة: `ph-receipt`, `ph-whatsapp-logo`, `ph-cloud-check`, `ph-bell-ringing`, `ph-file-pdf`, `ph-users-three`, `ph-check-circle`, `ph-x-circle`, `ph-lightning`, `ph-lock-key`, `ph-chart-line-up`, `ph-calculator`).
2. **أيقونات Lucide الحادة:** `<i data-lucide="globe" class="w-6 h-6"></i>`.
3. **أيقونة واتساب الرسمية من Simple Icons:** `<img src="https://cdn.simpleicons.org/whatsapp/25D366" class="w-6 h-6" />`.
4. **رسوم SVG زخرفية احترافية في الخلفية:** أضف أقواس هندسية رفيعة، دوائر توهج ناعمة، نجوم/شرر فنية، أو شبكة خطوط دقيقة ترفع فخامة التصميم.
5. **الخطوط:** العناوين الضخمة والأرقام البارزة تأخذ كلاس `font-display font-black` (خط Alexandria)، والنصوص الفرعية تبقى بخط IBM Plex Sans Arabic النقي.

قواعد صارمة لا تُكسر:
- **ممنوع** أي صور شاشات تطبيق، و**ممنوع** أي صور أشخاص أو وجوه أو أيدي أو كائنات حية أو أرواح، و**ممنوع** ذكر Google Play أو App Store.
- التزم بألوان هوية أمان الديون بانسجام فاخر: كحلي داكن `#062343`، فضي، أبيض/كريمي نظيف، أخضر زمردي `#10b981`، أحمر قرمزي `#dc2626`.
- تأكد أن جميع العناصر والبطاقات والنصوص تبقى 100% داخل حدود {w}×{h} بدون أي قص أو تداخل نصي!
- اكتب **كود HTML فقط** يبدأ بـ `<div class="w-full h-full relative overflow-hidden ...">` وينتهي بـ `</div>` بدون `<html>` أو `<body>` وبدون أي كلام إضافي.
"""
    raw = call_gemini([design_prompt], expect_json=False)
    cleaned = clean_html_output(raw)
    print(f"[{fmt}] Autonomous Ultra-HD HTML generated ({len(cleaned)} chars)")
    return cleaned


def fallback_graphic_html(fmt, meta):
    title = html.escape(meta.get("headline", "أدر دفتر ديونك بأمان واحترافية"))
    sub = html.escape(meta.get("subheadline", "حلول ذكية للتجار وأصحاب المحلات لإدارة الديون والفواتير"))
    benefits = meta.get("user_benefits", ["حساب تلقائي دقيق للأرصدة", "إرسال الفواتير بالواتساب", "حفظ سحابي آمن لحساباتك"])[:3]
    icons = ["ph-shield-check", "ph-whatsapp-logo", "ph-cloud-check"]
    cards = "".join(
        f'<div class="glass-dark rounded-2xl p-5 flex items-center gap-4"><div class="w-14 h-14 rounded-2xl bg-emerald-500/20 flex items-center justify-center shrink-0"><i class="ph-duotone {icons[i % 3]} text-3xl text-emerald-400"></i></div><div class="text-xl font-bold">{html.escape(b)}</div></div>'
        for i, b in enumerate(benefits)
    )
    if fmt == "facebook":
        return f"""
        <div class="w-full h-full bg-gradient-to-br from-[#04172d] via-[#062343] to-[#0a3360] text-white p-9 flex items-center gap-8 relative">
          <div class="flex-1 flex flex-col justify-between h-full">
            <div class="flex items-center gap-4">
              <img src="__LOGO__" class="w-16 h-16 rounded-2xl border border-white/20 shadow-lg" />
              <div><div class="font-display text-2xl font-black">أمان الديون</div><div class="text-sm text-emerald-300 font-semibold">تجربة مجانية 30 يوماً</div></div>
            </div>
            <div><h1 class="font-display text-4xl font-black leading-tight mb-3">{title}</h1><p class="text-lg text-slate-300">{sub}</p></div>
            <div class="glass-dark rounded-2xl px-5 py-3 flex items-center justify-between text-lg font-extrabold">
              <span dir="ltr" class="flex items-center gap-2"><i data-lucide="globe" class="w-5 h-5 text-sky-400"></i>debtaman.com</span>
              <span dir="ltr" class="flex items-center gap-2 text-emerald-300"><img src="https://cdn.simpleicons.org/whatsapp/25D366" class="w-5 h-5" />736664065</span>
            </div>
          </div>
          <div class="w-[460px] flex flex-col gap-4">{cards}</div>
        </div>"""
    return f"""
    <div class="w-full h-full bg-gradient-to-br from-[#04172d] via-[#062343] to-[#0a3360] text-white p-12 flex flex-col justify-between relative">
      <div class="flex items-center justify-between">
        <div class="flex items-center gap-4">
          <img src="__LOGO__" class="w-20 h-20 rounded-2xl border border-white/20 shadow-xl" />
          <div><div class="font-display text-3xl font-black">أمان الديون</div><div class="text-base text-slate-300">دقة وأمان في متابعة حساباتكم</div></div>
        </div>
        <div class="bg-emerald-500/20 border border-emerald-400/40 text-emerald-300 px-5 py-2 rounded-full font-extrabold text-lg">تجربة مجانية 30 يوماً</div>
      </div>
      <div class="my-4">
        <h1 class="font-display text-6xl font-black leading-tight mb-5">{title}</h1>
        <p class="text-2xl text-slate-300 leading-relaxed">{sub}</p>
      </div>
      <div class="flex flex-col gap-4 my-2">{cards}</div>
      <div class="glass-dark rounded-2xl px-7 py-5 flex items-center justify-between text-2xl font-black">
        <span dir="ltr" class="flex items-center gap-3"><i data-lucide="globe" class="w-7 h-7 text-sky-400"></i>debtaman.com</span>
        <span dir="ltr" class="flex items-center gap-3 text-emerald-300"><img src="https://cdn.simpleicons.org/whatsapp/25D366" class="w-7 h-7" />736664065</span>
      </div>
    </div>"""


def render_all_formats(ad_id, style, meta, feature, logo_uri):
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
                inner = generate_graphic_ad_html(fmt, w, h, style, meta, feature)
            except Exception as e:
                print(f"[{fmt}] Creative HTML error: {e}")
                inner = ""

            if len(inner) < 200 or "LOGO" not in inner:
                print(f"[{fmt}] Using graphic fallback")
                inner = fallback_graphic_html(fmt, meta)

            full_html = wrap_in_agency_shell(w, h, inner, logo_uri)
            # دقة فائقة Retina 2x (إنستقرام 2160x2700 — واتساب 4K 2160x3840)
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
            page.set_content(full_html, wait_until="networkidle")
            # ضمان تحميل خطوط Alexandria و IBM Plex Sans Arabic بنسبة 100% قبل التصوير
            page.evaluate("() => document.fonts.ready")
            page.wait_for_timeout(1200)
            out_path = os.path.join(out_dir, f"{fmt}.png")
            page.screenshot(path=out_path, type="png", clip={"x": 0, "y": 0, "width": w, "height": h})
            page.close()
            paths[fmt] = f"generated/{ad_id}/{fmt}.png"
        browser.close()
    return paths


def build_telegram_caption(short_copy, step_num, total_features, feature_name):
    header = f"✨ <b>أمان الديون — ميزة ({step_num}/{total_features}): {html.escape(feature_name)}</b>\n\n"
    footer_escaped = "\n\n" + html.escape(AD_FOOTER)
    max_body = 1000 - len(header) - len(footer_escaped)
    body = short_copy.strip()
    if len(body) > max_body:
        body = body[: max_body - 3].rsplit(" ", 1)[0] + "..."
    return header + html.escape(body) + footer_escaped


def send_telegram_photo(img_bytes, caption, reply_markup=None):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto"
    # التأكد أن حجم الصورة أقل من حد تيليجرام (10MB)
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
    feature, style, step_num, total_features = pick_next_feature_and_style()

    plan_prompt = f"""
أنت مدير إبداعي وكاتب إعلانات محترف (Copywriter & Creative Director) متخصص في تطبيقات الفنتك وتتقن الإملاء العربي 100%.

معلومات تطبيق أمان الديون وشروطه الصارمة:
{app_profile}

ميزة اليوم التي نركز عليها:
- {feature['name']}: {feature['desc']}

المدرسة الإبداعية لهذا البوستر:
- {style['name']}: {style['brief']}

أعد لي JSON صالح 100% بهذه الحقول فقط:
{{
  "headline": "عنوان عربي ضخم وخاطف للعين من 4 إلى 7 كلمات بإملاء عربي سليم 100% يلامس وجع التاجر مباشرة",
  "subheadline": "سطر عربي قوي (10 إلى 15 كلمة) يشرح الميزة وإيش بيستفيد منها التاجر فعلياً",
  "hero_highlight": "قيمة أو رقم بصري قوي جداً من 1-3 كلمات (مثل: 0 أخطاء، أو ثانيتين، أو 30 يوماً مجاناً، أو ضغطة زر)",
  "user_benefits": [
    "فائدة عملية وملموسة 1 للتاجر (4-7 كلمات)",
    "فائدة عملية وملموسة 2 للتاجر (4-7 كلمات)",
    "فائدة عملية وملموسة 3 للتاجر (4-7 كلمات)"
  ],
  "ad_copy": "نص إعلاني عربي قصير وقوي (3 أسطر فقط، بحد أقصى 300 حرفاً لأن الروابط الرسمية ستضاف تلقائياً أسفله) بلمسة يمنية حضرمية قريبة ومهنية وإملاء سليم 100% يبرز الميزة وفائدتها والتجربة المجانية 30 يوماً بدون تكرار الروابط",
  "flow_prompt": "أبدع هنا في كتابة برومبت عربي فني كامل ومبتكر وجاهز للنسخ لأداة التصميم بالذكاء الاصطناعي (Flow) بحيث يرفق المستخدم معه صورة شعار درع أمان الديون فقط (بدون صور شاشات جوال وبدون صورة إلهامية)، ويصف مشهداً جرافيكياً ثلاثي الأبعاد/عصرياً فخماً بأسلوب ({style['name']}) بألوان أمان الديون (#062343 كحلي، فضي، أخضر زمردي، أحمر قرمزي) وأيقونات 3D نظيفة، مع كتابة النصوص العربية الدقيقة (العنوان + الفوائد + تجربة مجانية 30 يوماً + debtaman.com + رقم الواتساب 736664065) بخط عربي عريض احترافي وجودة 4K بدون أي أشخاص أو أرواح أو ذكر Google Play."
}}
"""

    meta = parse_json_safely(call_gemini([plan_prompt], expect_json=True))

    ad_id = f"ad_{int(datetime.now(timezone.utc).timestamp())}"
    logo_uri = image_to_data_uri(LOGO_FILE)

    generated_paths = render_all_formats(ad_id, style, meta, feature, logo_uri)

    # رسالة واحدة فخمة ونظيفة فقط على تيليجرام (بدقة 2K Ultra-HD + النص الإعلاني + الروابط + 4 أزرار!)
    main_img_path = os.path.join("docs", generated_paths["instagram"])
    with open(main_img_path, "rb") as f:
        main_img_bytes = f.read()

    short_copy = meta.get("ad_copy", "").strip()
    full_ad_copy = f"{short_copy}\n\n{AD_FOOTER}"
    our_caption = build_telegram_caption(short_copy, step_num, total_features, feature["name"])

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
        "style_name": style["name"],
        "title": meta.get("headline", feature["name"]),
        "keyword": style["name"],
        "image_url": generated_paths["instagram"],
        "inspiration_local": generated_paths["instagram"],
        "source_url": "https://debtaman.com",
        "prompt": meta.get("flow_prompt", ""),
        "ad_copy": full_ad_copy,
        "generated": generated_paths,
    }
    history.insert(0, entry)
    save_json(HISTORY_FILE, history)
    print(f"Ultra-HD Autonomous Ad {ad_id} ({style['id']}) generated and sent!")


def run_video_job(app_profile, keywords, history):
    feature, style, step_num, total_features = pick_next_feature_and_style()
    prompt = f"""
أنت مخرج فيديوهات موشن جرافيك إعلانية قصيرة (Reels / TikTok / حالات واتساب).
معلومات التطبيق وشروطه الصارمة (ممنوع ظهور أشخاص أو وجوه أو أيدي أو أرواح نهائياً):
{app_profile}

ميزة اليوم المستهدفة للفيديو:
- {feature['name']}: {feature['desc']}

أعد لي JSON صالح بهذه الحقول:
{{
  "title": "عنوان جذاب لفكرة الفيديو",
  "storyboard": "خطوات ومشاهد الموشن جرافيك والتايبوغرافي (المشهد 1، المشهد 2، المشهد 3، المشهد 4...) بحركات احترافية بدون أي أشخاص",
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

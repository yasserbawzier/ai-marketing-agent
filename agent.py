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
    "gemini-3.6-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash",
]

WA_SVG = '<svg viewBox="0 0 24 24" fill="#25D366" class="inline-block w-6 h-6 shrink-0"><path d="M12.031 2c-5.516 0-9.969 4.453-9.969 9.969 0 1.766.469 3.484 1.344 5l-1.406 5.156 5.281-1.375c1.469.797 3.109 1.219 4.75 1.219 5.516 0 9.969-4.453 9.969-9.969S17.547 2 12.031 2zm5.813 14.125c-.25.703-1.438 1.344-2 1.422-.516.078-1.172.109-1.906-.125-.453-.141-1.031-.344-1.766-.656-3.078-1.328-5.094-4.438-5.25-4.641-.156-.203-1.25-1.672-1.25-3.188 0-1.516.781-2.266 1.063-2.578.281-.313.609-.391.813-.391.203 0 .406.016.578.016.188 0 .438-.078.688.516.25.609.859 2.094.938 2.25.078.156.125.344.031.547-.094.203-.156.328-.313.5-.156.172-.328.391-.469.516-.156.156-.328.328-.141.641.188.313.844 1.391 1.813 2.25 1.25 1.109 2.297 1.453 2.609 1.609.313.156.5.125.688-.078.188-.203.797-.938 1.016-1.25.219-.313.438-.266.734-.156.297.109 1.875.891 2.203 1.047.328.156.547.234.625.359.078.125.078.734-.172 1.438z"/></svg>'

# استعلامات دقيقة جداً تستهدف تصاميم إعلانات التطبيقات الحقيقية فقط (Dribbble / Behance / SaaS UI)
INSPIRATION_QUERIES = [
    "fintech mobile app social media ad poster design dribbble",
    "mobile app promo banner ui mockup design behance",
    "bento grid mobile app feature showcase design dribbble",
    "banking app advertisement graphic design poster behance",
    "saas mobile app launch social media post ui design",
    "minimalist mobile app marketing poster typography dribbble",
    "fintech app feature card ui presentation behance",
    "arabic mobile app social media post design behance",
    "modern payment app promo graphic design poster",
    "mobile app mockup isometric 3d social media ad design",
]

# 8 مدارس تصميمية متباينة جذرياً مع إجبار تبديل لون الخلفية (فاتح / مضيء / مقسوم / داكن)
CREATIVE_SPARKS = [
    {
        "name": "الشبكة التفاعلية (Bento Grid) على خلفية فاتحة فاخرة",
        "bg_theme": "light",
        "direction": "تصميم Bento Grid عصري (أسلوب Apple) على خلفية بيضاء/ثلجية نظيفة (#F4F8FB): قسّم التصميم إلى 3–4 بطاقات مستديرة الحواف مرتبة بدقة؛ البطاقة الأكبر تعرض شاشة التطبيق الحقيقية (__SCREEN__)، وبطاقة زمردية (#00A884) تبرز العبارة القوية، وبطاقة كحلية (#062038) للشعار والتجربة المجانية.",
    },
    {
        "name": "جوال مائل 3D مع مسرح زمردي-كحلي مضيء (Sber/Revolut Style)",
        "bg_theme": "vibrant",
        "direction": "خلفية متدرجة مضيئة ومنعشة (من الكحلي #062038 إلى التركواز الزمردي #00A884 إلى النعناعي الفاتح #A7F3D0): ضع شاشة التطبيق الحقيقية (__SCREEN__) داخل إطار جوال مائل بزاوية 3D (-6deg) بحجم كبير يملأ نصف التصميم مع ظل عميق وبطاقة ميزة عائمة بجانبه.",
    },
    {
        "name": "تقسيم ثنائي حاد (Split Screen — كحلي وأبيض ناصع)",
        "bg_theme": "split",
        "direction": "اقسم البوستر إلى نصفين واضحين (بموجة SVG أو خط مائل أنيق): نصف كحلي (#062038) يحمل العنوان العريض والرسالة البيعية، ونصف أبيض نظيف (#FFFFFF) تبرز عليه شاشة التطبيق الحقيقية (__SCREEN__) بوضوح كامل مع شارات ملونة.",
    },
    {
        "name": "بوستر سويسري جريء (Swiss Editorial) على خلفية كريمية فاتحة",
        "bg_theme": "light",
        "direction": "تصميم مجلة/بوستر راقٍ على خلفية كريمية دافئة (#FAF9F6) مع تايبوغرافي عربي ضخم جداً باللون الكحلي (#062038) وإبراز كلمة واحدة بالزمردي (#00A884)، وشاشة التطبيق (__SCREEN__) مقصوصة بأناقة في النصف السفلي أو الجانبي داخل إطار زجاجي ناعم.",
    },
    {
        "name": "تكبير ميزة مقصوصة (UI Pop-Out Spotlight) على خلفية كحلية فخمة",
        "bg_theme": "dark",
        "direction": "خلفية كحلية عميقة (#062038) مع هالة ضوء زمردية خلف بطاقة الشاشة الحقيقية (__SCREEN__) المكبّرة بحجم بارز في المنتصف، وحولها تسميتان توضيحيتان (Callout Badges) تشيران للفائدة المباشرة بأسلوب Stripe و Linear.",
    },
    {
        "name": "مقارنة قبل وبعد (الفوضى الورقية ← النظام الرقمي)",
        "bg_theme": "split",
        "direction": "فكرة مقارنة بصرية خاطفة: بطاقة صغيرة مائلة بلون أحمر باهت تمثل مشكلة الدفتر الورقي/الحسابات اليدوية، تقابلها شاشة أمان الديون الحقيقية (__SCREEN__) كبيرة ومضيئة بالتركواز الزمردي كحل نهائي فوري.",
    },
    {
        "name": "إعلان بطاقات زجاجية عائمة (Frosted Glass Cards)",
        "bg_theme": "vibrant",
        "direction": "خلفية زرقاء-زمردية ناعمة مع طبقات زجاجية (backdrop-blur) متراكبة: شاشة التطبيق الحقيقية (__SCREEN__) في المركز، وفوق زاويتها بطاقة زجاجية تبرز الفائدة بلون متباين وظلال ناعمة جداً.",
    },
    {
        "name": "مينيماليست أبيض فائق النظافة (Ultra-Clean Product Shot)",
        "bg_theme": "light",
        "direction": "تصميم فائق النظافة على خلفية بيضاء ناصعة (#FFFFFF) بظل استوديو ناعم تحت شاشة التطبيق (__SCREEN__) مع عنوان واحد جريء جداً في الأعلى ومساحات تنفس راقية تبرز احترافية المنتج.",
    },
]

# ربط ذكي بين كلمات الميزة وشاشات التطبيق الحقيقية الموجودة في assets/screens و assets/elements
FEATURE_SCREEN_MAP = [
    (["فاتورة", "تفصيلية", "أصناف", "سريعة"], "assets/screens/invoice_detailed.png", "شاشة الفاتورة التفصيلية بالأصناف والحساب التلقائي"),
    (["أبناء", "خلافات", "إشعارات", "ولي الأمر"], "assets/screens/invoice_details.png", "نافذة تفاصيل الفاتورة مع أزرار الإرسال الفوري بالواتساب"),
    (["تصنيف", "3 ألوان", "ألوان", "العملاء"], "assets/screens/customers.png", "شاشة العملاء بالأرصدة الملونة (عليه فلوس / له فلوس / مسدّد)"),
    (["سند", "قبض", "دفعة"], "assets/screens/receipt_details.png", "سند القبض المالي المعتمد مع الإرسال عبر واتساب"),
    (["سقف", "آخر سداد", "تجاوزه"], "assets/screens/customer_details.png", "تفاصيل العميل: الرصيد وسقف الدين وآخر سداد"),
    (["كشف حساب", "باركود", "PDF رسمي"], "assets/screens/statement_pdf.png", "كشف حساب PDF رسمي بباركود QR وشعار أمان الديون"),
    (["تقرير الديون", "الشامل", "الجرد"], "assets/screens/debt_report_pdf.png", "تقرير الديون الشامل PDF بأسماء العملاء والإجمالي العام"),
    (["الحركات", "جزئياً", "غير المسددة"], "assets/screens/transactions.png", "شاشة الحركات الشاملة والفواتير المسددة جزئياً"),
    (["قوالب", "رسائل"], "assets/screens/statement_ready.png", "نافذة جاهزية إرسال الكشف والرسائل عبر واتساب"),
    (["سحابية", "احتياطي", "ضاع", "أوفلاين"], "assets/screens/cloud_backup.png", "شاشة المزامنة السحابية والنسخ الاحتياطي الآمن"),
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


def pick_matching_screen(feature):
    """اختيار شاشة التطبيق الحقيقية المطابقة لميزة اليوم"""
    haystack = f"{feature['name']} {feature['desc']}"
    for keywords, screen_path, desc in FEATURE_SCREEN_MAP:
        if any(kw in haystack for kw in keywords) and os.path.exists(screen_path):
            return screen_path, desc
    fallback = "assets/screens/customers.png"
    return (fallback if os.path.exists(fallback) else ""), "واجهة تطبيق أمان الديون الحقيقية"


def pick_next_feature_and_spark():
    features = load_features()
    state = load_json(
        STATE_FILE,
        {"used_feature_names": [], "cycle": 1, "last_spark_idx": -1, "last_bg_theme": ""},
    )
    used_names = state.get("used_feature_names", [])

    remaining = [f for f in features if f["name"] not in used_names]
    if not remaining:
        used_names = []
        state["cycle"] = state.get("cycle", 1) + 1
        remaining = features

    chosen_feature = remaining[0]
    used_names.append(chosen_feature["name"])

    last_idx = state.get("last_spark_idx", -1)
    last_bg = state.get("last_bg_theme", "")
    # منع تكرار نفس المدرسة التصميمية ونفس طابع الخلفية (فاتح/داكن/مضيء) مرتين متتاليتين
    eligible = [
        i for i, sp in enumerate(CREATIVE_SPARKS)
        if i != last_idx and sp["bg_theme"] != last_bg
    ]
    if not eligible:
        eligible = [i for i in range(len(CREATIVE_SPARKS)) if i != last_idx]

    spark_idx = random.choice(eligible)
    chosen_spark = CREATIVE_SPARKS[spark_idx]

    state["used_feature_names"] = used_names
    state["used_features"] = list(range(1, len(used_names) + 1))
    state["total_features"] = len(features)
    state["last_spark_idx"] = spark_idx
    state["last_bg_theme"] = chosen_spark["bg_theme"]
    save_json(STATE_FILE, state)
    return chosen_feature, chosen_spark, len(used_names), len(features)


def prepare_logo_data_uri(path):
    """قص ذكي للهامش الفارغ حول الدرع ليظهر الشعار بحجم بارز ومنسجم"""
    if not path or not os.path.exists(path):
        return ""
    img = Image.open(path).convert("RGBA")
    w, h = img.size
    mx, my = int(w * 0.13), int(h * 0.13)
    img = img.crop((mx, my, w - mx, h - my))
    img.thumbnail((650, 650))
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")


def prepare_screen_data_uri(path, max_dim=1100):
    """تحويل لقطة شاشة التطبيق الحقيقية إلى Base64 بجودة حادة لتضمينها داخل التصميم"""
    if not path or not os.path.exists(path):
        return ""
    img = Image.open(path).convert("RGB")
    img.thumbnail((max_dim, max_dim))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")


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
                print(f"Model {model_name} failed: {err_str[:180]}")
                last_err = e
                if "503" in err_str or "429" in err_str or "UNAVAILABLE" in err_str:
                    time.sleep(5 * (attempt + 1))
        time.sleep(6)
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


# =============================================================================
# محرك جلب إبداعات المصممين من الإنترنت + بوابة الفحص البصري الصارمة (Gemini Vision)
# يرفض أي صورة غير متعلقة بتصميم تطبيقات/إعلانات (مثل ملابس أو صور عشوائية)
# =============================================================================
def validate_and_analyze_inspiration(img_bytes):
    """يفحص الصورة بصرياً عبر Gemini Vision ويتحقق أنها تصميم إعلاني حقيقي لتطبيق بجودة 7/10 فأعلى"""
    judge_prompt = """
أنت مدير فني صارم (Art Director) تفحص صورة مرشحة لتكون «مرجع إلهام تصميمي» لإعلان تطبيق جوال.

اقبل الصورة (`is_valid_app_design: true`) **فقط** إذا كانت:
- تصميم جرافيك احترافي حقيقي، أو بوستر سوشيال ميديا، أو عرض واجهة تطبيق/فنتك/برمجيات (UI/App Promo/SaaS Poster).
- جودتها البصرية عالية (تقييم 7 من 10 فأعلى).

ارفض الصورة فوراً (`is_valid_app_design: false`) إذا كانت:
- ملابس أو فساتين أو أزياء أو طعام أو طبيعة أو صور فوتوغرافية عشوائية أو وجوه/بورتريه فقط أو ميمز أو نص خام بلا تصميم أو صورة مشوشة أو غير متعلقة بإعلانات التطبيقات والبرمجيات!

أعد JSON صالحاً فقط بهذه الحقول:
{
  "is_valid_app_design": true/false,
  "design_quality": 1-10,
  "rejection_reason": "سبب الرفض باختصار إن كانت مرفوضة، أو فارغ إن قُبلت",
  "style_label": "اسم الستايل الفني بالعربية (مثل: بوستر Bento Grid فاتح، عرض جوال 3D مضيء، تقسيم ثنائي...)",
  "layout_blueprint": "وصف دقيق ومختصر بالعربية لتوزيع العناصر والألوان والخلفيات وزاوية الشاشة في هذا المرجع لنحاكي أسلوبه البصري بهوية أمان الديون بدون أي أشخاص أو أيدٍ"
}
"""
    img_part = types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg")
    raw = call_gemini([judge_prompt, img_part], expect_json=True)
    return parse_json_safely(raw)


def fetch_verified_inspiration(out_dir):
    """يبحث في الإنترنت عن تصاميم تطبيقات حقيقية، يفحصها عبر Vision، ويحفظ أول تصميم حقيقي ينجح في الاختبار"""
    state = load_json(STATE_FILE, {})
    used_urls = set(state.get("used_inspiration_urls", []))

    queries = random.sample(INSPIRATION_QUERIES, k=min(4, len(INSPIRATION_QUERIES)))
    checked = 0
    max_checks = 8

    for query in queries:
        print(f"[Inspiration] Searching: {query}")
        try:
            with DDGS() as ddgs:
                results = list(ddgs.images(query, max_results=10))
        except Exception as e:
            print(f"[Inspiration] DDGS search error: {e}")
            continue

        random.shuffle(results)
        for item in results:
            if checked >= max_checks:
                break
            img_url = item.get("image") or ""
            source_url = item.get("url") or img_url
            if not img_url or img_url in used_urls:
                continue

            try:
                r = requests.get(
                    img_url,
                    timeout=12,
                    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
                )
                if not r.ok or len(r.content) < 15_000 or len(r.content) > 8_000_000:
                    continue

                im = Image.open(io.BytesIO(r.content)).convert("RGB")
                w, h = im.size
                ratio = w / max(h, 1)
                # استبعاد الصور الصغيرة جداً أو الأشرطة الشديدة الطول/العرض
                if w < 480 or h < 380 or ratio > 2.6 or ratio < 0.42:
                    continue

                im.thumbnail((1100, 1100))
                buf = io.BytesIO()
                im.save(buf, format="JPEG", quality=88)
                clean_bytes = buf.getvalue()

                checked += 1
                verdict = validate_and_analyze_inspiration(clean_bytes)
                is_valid = bool(verdict.get("is_valid_app_design"))
                quality = int(verdict.get("design_quality", 0))
                print(
                    f"[Inspiration #{checked}] valid={is_valid} quality={quality}/10 "
                    f"reason={verdict.get('rejection_reason', '') or verdict.get('style_label', '')}"
                )

                if is_valid and quality >= 7:
                    os.makedirs(out_dir, exist_ok=True)
                    insp_path = os.path.join(out_dir, "inspiration.jpg")
                    with open(insp_path, "wb") as f:
                        f.write(clean_bytes)

                    used_urls.add(img_url)
                    state["used_inspiration_urls"] = list(used_urls)[-120:]
                    save_json(STATE_FILE, state)

                    return {
                        "bytes": clean_bytes,
                        "local_path": insp_path,
                        "source_url": source_url,
                        "query": query,
                        "quality": quality,
                        "style_label": verdict.get("style_label", "تصميم تطبيق احترافي"),
                        "blueprint": verdict.get("layout_blueprint", ""),
                    }
            except Exception as e:
                print(f"[Inspiration] Candidate skipped: {str(e)[:120]}")
                continue

        if checked >= max_checks:
            break

    print("[Inspiration] No external inspiration passed the Vision gate this run; falling back to Creative Spark.")
    return None


def wrap_in_agency_shell(w, h, inner_html, logo_uri, screen_uri=""):
    html_body = inner_html
    html_body = re.sub(
        r'<img\b[^>]*?(?:simpleicons\.org/whatsapp|WA_ICON)[^>]*?>',
        lambda _: WA_SVG,
        html_body,
        flags=re.DOTALL | re.IGNORECASE,
    )
    html_body = re.sub(r'(?:\{\{|\{)?__?WA_ICON__?(?:\}\}|\})?', lambda _: WA_SVG, html_body)
    html_body = re.sub(r'(?:\{\{|\{)?__?LOGO__?(?:\}\}|\})?', lambda _: logo_uri, html_body)
    if screen_uri:
        html_body = re.sub(r'(?:\{\{|\{)?__?SCREEN__?(?:\}\}|\})?', lambda _: screen_uri, html_body)

    if logo_uri and logo_uri not in html_body:
        badge = f'<div style="position:absolute;top:28px;right:28px;z-index:40;display:flex;align-items:center;gap:12px;"><img src="{logo_uri}" style="width:56px;height:56px;border-radius:16px;object-fit:cover;box-shadow:0 10px 25px rgba(0,0,0,0.25);" /><span style="font-weight:900;font-size:20px;color:#062343;">أمان الديون</span></div>'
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
<style>
  * { box-sizing: border-box; -webkit-font-smoothing: antialiased; text-rendering: geometricPrecision; }
  html, body {
    width: __W__px;
    height: __H__px;
    margin: 0;
    padding: 0;
    overflow: hidden;
    position: relative;
    font-family: 'Cairo', 'Tajawal', sans-serif;
    direction: rtl;
  }
  .font-cairo { font-family: 'Cairo', sans-serif !important; }
  .font-tajawal { font-family: 'Tajawal', sans-serif !important; }
  .font-almarai { font-family: 'Almarai', sans-serif !important; }
  .noise-overlay {
    position: absolute; inset: 0; pointer-events: none; z-index: 50; opacity: 0.025;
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


def generate_freeform_ad_html(fmt, w, h, spark, meta, feature, screen_desc="", inspiration=None, critique_notes=""):
    fmt_size_note = {
        "instagram": "1080×1350 (بوست إنستقرام عمودي)",
        "facebook": "1200×630 (منشور فيسبوك أفقي)",
        "whatsapp": "1080×1920 (حالة واتساب طولية كاملة)",
    }[fmt]

    extra_points = meta.get("optional_points") or []
    points_str = "\n".join(f"- {p}" for p in extra_points) if extra_points else "(اجعله نظيفاً ومكثفاً بدون حشو نقاط طويلة)"

    inspiration_block = ""
    if inspiration:
        inspiration_block = f"""
مرجع الإلهام البصري الحقيقي المرفق مع هذا الطلب:
- ستايل المرجع: {inspiration['style_label']}
- التحليل البصري للمرجع: {inspiration['blueprint']}
- **مطلوب محاكاة روح وتكوين وتوزيع هذا المرجع بإبداع** (مع تكييف الألوان لهوية أمان الديون `#062038` و`#00A884` والأبيض النظيف، واستبدال أي شخص أو يد في المرجع بشاشة التطبيق `__SCREEN__` وعناصر هندسية جامدة!).
"""

    critique_block = f"\nملاحظات تصحيح عاجلة من الفحص البصري (عالجها كلها الآن):\n{critique_notes}\n" if critique_notes else ""

    design_prompt = f"""
أنت مخرج فني محترف (Senior Art Director) تصمم بوسترات إعلانات تطبيقات بمستوى Dribbble و Apple.

التوجيه الفني الأساسي لهذا التصميم:
- المدرسة التصميمية: {spark['name']}
- التوجيه: {spark['direction']}
{inspiration_block}
{critique_block}

المحتوى:
- العبارة الأساسية الجريئة: {meta.get('headline')}
- السطر المكمل: {meta.get('subheadline', '')}
- نقاط اختيارية: {points_str}
- التطبيق: أمان الديون (تطبيق إدارة ديون البقالات والمحلات)
- الشعار الرسمي: `__LOGO__`
- **صورة شاشة التطبيق الحقيقية المتوفرة لإبرازها في التصميم:** `__SCREEN__` ({screen_desc})
- شريط التواصل السفلي الثابت (يجب أن يبقى ظاهراً بالكامل داخل الإطار وبحجم واضح): **`debtaman.com`** | **`736664065`** | **تجربة 30 يوماً مجاناً** (بدون ذكر Google Play أو App Store).

المقاس: **{fmt_size_note}** ({w}×{h} بيكسل).

قواعد صارمة للجمال البصري (مهم جداً!):
1. **إبراز شاشة التطبيق الحقيقية (`__SCREEN__`):** استخدم `<img src="__SCREEN__" />` داخل إطار جوال أنيق (أو بطاقة واجهة مقصوصة بزاوية مائلة وظل استوديو عميق) لتكون بطلة التصميم بجانب العنوان، بدون أن تترك فراغاً ضخماً ميتاً في أي جزء من البوستر!
2. **دمج الشعار (`__LOGO__`) باحترافية:** خلفية `__LOGO__` كحلية داكنة؛ ضعه داخل `<div class="overflow-hidden rounded-[22px] shadow-xl"><img src="__LOGO__" class="w-full h-full object-cover" /></div>` بدون padding وبدون إطار أبيض داخله.
3. **الخطوط العربية والتوازن:** استخدم `font-cairo` أو `font-almarai` بأحجام كبيرة ومقروءة (`text-5xl` أو `text-6xl` للعنوان)، مع تباعد أسطر `leading-[1.3]`، واملأ المساحة بتوازن فني متكامل (لا تترك 35% من أسفل التصميم فارغاً!).
4. **أيقونة الواتساب:** اكتب الرمز النصي `__WA_ICON__` مباشرة داخل `<span>` ولا تضعه داخل `<img>` أبداً.
5. **ممنوع تماماً:** أي أشخاص أو وجوه أو أيدٍ أو كائنات حية، أو روابط صور خارجية `http`.
6. **حقائق التطبيق:** تصنيف العملاء (أحمر: عليه فلوس، أزرق: له فلوس، أخضر: مسدّد بالكامل) فقط.
7. أعد **كود HTML فقط** يبدأ بـ `<div class="w-full h-full ...">` وينتهي بـ `</div>`.
"""
    contents = [design_prompt]
    if inspiration and inspiration.get("bytes"):
        contents.append(types.Part.from_bytes(data=inspiration["bytes"], mime_type="image/jpeg"))

    raw = call_gemini(contents, expect_json=False)
    cleaned = clean_html_output(raw)
    print(f"[{fmt}] Freeform HTML generated ({len(cleaned)} chars)")
    return cleaned


def critique_rendered_poster(png_bytes):
    """فحص بصري ذاتي للصورة المصورة عبر Playwright لاكتشاف الفراغات أو التداخل وإصلاحها قبل الإرسال"""
    prompt = """
أنت مدير فني تفحص بوستر إعلاني عربي لتطبيق «أمان الديون» تم تصييره للتو.
قيّمه بصراحة من 1 إلى 10 بناءً على:
1. امتلاء وتوازن المساحة (هل يوجد فراغ ميت كبير أكثر من 25%؟).
2. وضوح وقراءة النص العربي وعدم تداخله أو انقطاعه.
3. جمال عرض شاشة التطبيق والشعار (بدون حواف بيضاء قبيحة حول الشعار).
4. وضوح شريط التواصل السفلي (debtaman.com و 736664065 وتجربة 30 يوماً مجاناً).
5. خلوّه تماماً من الأشخاص والأرواح.

أعد JSON فقط:
{
  "score": 1-10,
  "needs_fix": true/false,
  "fix_instructions": "تعليمات دقيقة بالعربية لتصحيح العيوب إن كان التقييم أقل من 8، أو فارغ"
}
"""
    try:
        img_part = types.Part.from_bytes(data=png_bytes, mime_type="image/png")
        res = parse_json_safely(call_gemini([prompt, img_part], expect_json=True))
        return int(res.get("score", 8)), bool(res.get("needs_fix", False)), res.get("fix_instructions", "")
    except Exception as e:
        print(f"[Self-Critique] Skipped due to error: {str(e)[:120]}")
        return 8, False, ""


def fallback_freeform_html(fmt, meta):
    title = html.escape(meta.get("headline", "أمان الديون.. حساباتك في أمان"))
    return f"""
    <div class="w-full h-full bg-[#F7FAFC] text-[#062038] p-10 flex flex-col justify-between items-center text-center relative overflow-hidden font-cairo">
      <div class="z-10 w-full flex items-center justify-between">
        <div class="flex items-center gap-3">
          <div class="w-16 h-16 rounded-2xl overflow-hidden shadow-lg"><img src="__LOGO__" class="w-full h-full object-cover" /></div>
          <span class="font-extrabold text-2xl text-[#062038]">أمان الديون</span>
        </div>
        <div class="bg-[#00A884] text-white px-5 py-2 rounded-full font-extrabold text-lg">تجربة 30 يوماً مجاناً</div>
      </div>
      <div class="z-10 flex flex-col items-center gap-6 my-auto">
        <h1 class="font-cairo text-5xl font-black leading-[1.3] max-w-3xl">{title}</h1>
        <div class="w-[460px] rounded-[32px] overflow-hidden shadow-2xl border-4 border-[#062038]">
          <img src="__SCREEN__" class="w-full h-auto object-cover" />
        </div>
      </div>
      <div class="z-10 w-full bg-[#062038] text-white rounded-3xl px-8 py-5 flex items-center justify-between text-2xl font-black shadow-xl">
        <span dir="ltr">🌐 debtaman.com</span>
        <span dir="ltr" class="flex items-center gap-3 text-[#2EE6B8]">__WA_ICON__ 736664065</span>
      </div>
    </div>"""


def screenshot_html(browser, w, h, full_html, out_path):
    page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
    page.set_content(full_html, wait_until="networkidle")
    page.evaluate("() => document.fonts.ready")
    page.wait_for_timeout(1200)
    page.screenshot(path=out_path, type="png", clip={"x": 0, "y": 0, "width": w, "height": h})
    page.close()


def render_all_formats(ad_id, spark, meta, feature, logo_uri, screen_uri, screen_desc, inspiration=None):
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
                inner = generate_freeform_ad_html(fmt, w, h, spark, meta, feature, screen_desc, inspiration)
            except Exception as e:
                print(f"[{fmt}] Freeform HTML error: {e}")
                inner = ""

            if len(inner) < 150 or "<div" not in inner.lower():
                inner = fallback_freeform_html(fmt, meta)

            full_html = wrap_in_agency_shell(w, h, inner, logo_uri, screen_uri)
            out_path = os.path.join(out_dir, f"{fmt}.png")
            screenshot_html(browser, w, h, full_html, out_path)

            # فحص بصري ذاتي لبوست إنستقرام الرئيسي وتحسينه مرة واحدة إن وجدت ملاحظات
            if fmt == "instagram":
                with open(out_path, "rb") as f:
                    png_bytes = f.read()
                score, needs_fix, fix_notes = critique_rendered_poster(png_bytes)
                print(f"[Self-Critique] instagram score={score}/10 needs_fix={needs_fix}")
                if (needs_fix or score < 8) and fix_notes:
                    try:
                        refined_inner = generate_freeform_ad_html(
                            fmt, w, h, spark, meta, feature, screen_desc, inspiration, critique_notes=fix_notes
                        )
                        if len(refined_inner) >= 150 and "<div" in refined_inner.lower():
                            refined_full = wrap_in_agency_shell(w, h, refined_inner, logo_uri, screen_uri)
                            screenshot_html(browser, w, h, refined_full, out_path)
                            print("[Self-Critique] Re-rendered refined instagram.png successfully!")
                    except Exception as e:
                        print(f"[Self-Critique] Refine skipped: {e}")

            paths[fmt] = f"generated/{ad_id}/{fmt}.png"
        browser.close()
    return paths


def build_telegram_caption(short_copy, step_num, total_features, feature_name, style_label):
    header = (
        f"✨ <b>أمان الديون — ميزة ({step_num}/{total_features}): {html.escape(feature_name)}</b>\n"
        f"🎨 الأسلوب الفني: <i>{html.escape(style_label)}</i>\n\n"
    )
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
    screen_path, screen_desc = pick_matching_screen(feature)

    ad_id = f"ad_{int(datetime.now(timezone.utc).timestamp())}"
    out_dir = os.path.join("docs", "generated", ad_id)
    os.makedirs(out_dir, exist_ok=True)

    # 1. جلب صورة إلهام تصميم تطبيقات حقيقية ومفحوصة بصرياً عبر Gemini Vision
    inspiration = fetch_verified_inspiration(out_dir)
    active_style_label = inspiration["style_label"] if inspiration else spark["name"]

    plan_prompt = f"""
أنت مخرج فني وكاتب إعلانات مبدع لا يحب التكرار ولا القوالب المعلبة!

معلومات تطبيق أمان الديون وشروطه:
{app_profile}
تنبيه الحقائق: تصنيف العملاء هو (أحمر: عليه فلوس، أزرق: له فلوس، أخضر: مسدّد بالكامل) فقط.

ميزة اليوم:
- {feature['name']}: {feature['desc']}
- الشاشة الحقيقية التي ستظهر في البوستر: {screen_desc}

الأسلوب البصري المختار:
- {active_style_label}: {inspiration['blueprint'] if inspiration else spark['direction']}

أعد لي JSON صالح 100% بهذه الحقول:
{{
  "headline": "عبارة عربية قوية جداً وخاطفة للعين (4 إلى 7 كلمات بإملاء سليم 100%)",
  "subheadline": "جملة قصيرة جداً تشرح الفائدة للتاجر (أو فارغة إن كان التصميم مينيماليست)",
  "optional_points": ["نقطتان قصيرتان جداً بحد أقصى، أو قائمة فارغة []"],
  "ad_copy": "نص إعلاني عربي جذاب (3 أسطر، بحد أقصى 280 حرفاً) بلمسة يمنية حضرمية قريبة ومهنية وإملاء سليم 100% يبرز الميزة والتجربة المجانية 30 يوماً",
  "flow_prompt": "برومبت عربي فني لإعادة إنتاج نفس الفكرة بجودة 4K بهوية أمان الديون بدون أشخاص أو أرواح"
}}
"""

    meta = parse_json_safely(call_gemini([plan_prompt], expect_json=True))

    logo_uri = prepare_logo_data_uri(LOGO_FILE)
    screen_uri = prepare_screen_data_uri(screen_path)

    generated_paths = render_all_formats(
        ad_id, spark, meta, feature, logo_uri, screen_uri, screen_desc, inspiration=inspiration
    )

    # 2. إرسال صورة الإلهام الأصلية أولاً لتليجرام ليرى المطوّر المرجع الحقيقي الذي استُلهِم منه التصميم
    if inspiration and inspiration.get("bytes"):
        insp_caption = (
            f"🎯 <b>صورة الإلهام المرجعية من الإنترنت</b> (جودة {inspiration['quality']}/10)\n"
            f"🎨 الستايل المستخلص: <i>{html.escape(inspiration['style_label'])}</i>\n"
            f"🧠 الفكرة البصرية: {html.escape(inspiration['blueprint'][:450])}\n"
            f"🔗 المصدر: {html.escape(inspiration['source_url'][:180])}"
        )
        send_telegram_photo(inspiration["bytes"], insp_caption)

    # 3. إرسال تصميم أمان الديون النهائي مع أزرار المقاسات
    main_img_path = os.path.join("docs", generated_paths["instagram"])
    with open(main_img_path, "rb") as f:
        main_img_bytes = f.read()

    short_copy = meta.get("ad_copy", "").strip()
    full_ad_copy = f"{short_copy}\n\n{AD_FOOTER}"
    our_caption = build_telegram_caption(short_copy, step_num, total_features, feature["name"], active_style_label)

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

    insp_rel = f"generated/{ad_id}/inspiration.jpg" if inspiration else generated_paths["instagram"]
    entry = {
        "id": ad_id,
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "type": "image",
        "feature_name": feature["name"],
        "style_name": active_style_label,
        "title": meta.get("headline", feature["name"]),
        "keyword": inspiration["query"] if inspiration else spark["name"],
        "image_url": generated_paths["instagram"],
        "inspiration_local": insp_rel,
        "source_url": inspiration["source_url"] if inspiration else "https://debtaman.com",
        "prompt": meta.get("flow_prompt", ""),
        "ad_copy": full_ad_copy,
        "generated": generated_paths,
    }
    history.insert(0, entry)
    save_json(HISTORY_FILE, history)
    print(f"Ad {ad_id} ({active_style_label}) generated and sent successfully!")


def run_video_job(app_profile, keywords, history):
    feature, spark, step_num, total_features = pick_next_feature_and_spark()
    prompt = f"""
أنت مخرج فيديوهات موشن جرافيك إعلانية قصيرة (Reels / TikTok / حالات واتساب).
معلومات التطبيق وشروطه الصارمة (ممنوع ظهور أشخاص أو وجوه أو أيدي أو أرواح نهائياً، وبدون موسيقى):
{app_profile}

ميزة اليوم المستهدفة للفيديو:
- {feature['name']}: {feature['desc']}

أعد لي JSON صالح بهذه الحقول:
{{
  "title": "عنوان جذاب لفكرة الفيديو",
  "storyboard": "خطوات ومشاهد الموشن جرافيك والتايبوغرافي (المشهد 1، المشهد 2، المشهد 3، المشهد 4...) بواجهات التطبيق الحقيقية بدون أي أشخاص",
  "script": "السكريبت العربي الكامل (الهوك القوي في أول 3 ثوانٍ + النصوص على الشاشة + خاتمة التجربة المجانية 30 يوماً عبر debtaman.com والرقم 736664065)",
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

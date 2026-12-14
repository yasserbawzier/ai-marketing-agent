import os
import sys
import io
import json
import html
import time
import random
from datetime import datetime, timezone
import requests
from PIL import Image
from ddgs import DDGS
from google import genai
from google.genai import types

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

DAILY_IMAGES_COUNT = int(os.environ.get("DAILY_IMAGES_COUNT", "5"))
DAILY_VIDEOS_COUNT = int(os.environ.get("DAILY_VIDEOS_COUNT", "2"))

HISTORY_FILE = "docs/history.json"
STATE_FILE = "docs/state.json"
APP_FILE = "my_app.txt"
FEATURES_FILE = "features.txt"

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

# استعلامات دقيقة تستهدف إعلانات التطبيقات الاحترافية فقط (ميزة / إعلان عام / شرح استخدام)
IMAGE_INSPIRATION_QUERIES = [
    "fintech mobile app social media ad poster design dribbble",
    "mobile app feature showcase promo banner ui design behance",
    "saas mobile app launch advertisement poster typography dribbble",
    "bento grid mobile app feature ad design dribbble",
    "banking payment app marketing poster 3d mockup behance",
    "mobile app how to use tutorial social media carousel design",
    "arabic mobile app social media ad design behance",
    "pos accounting mobile app promo graphic design poster",
    "mobile app isometric 3d studio ad banner dribbble",
    "minimalist mobile app product ad poster behance",
]

VIDEO_INSPIRATION_QUERIES = [
    "mobile app promo video motion graphics dribbble",
    "fintech app commercial animation ui reel behance",
    "saas mobile app launch promo video motion design",
    "mobile app feature showcase animation video",
    "app walkthrough explainer motion graphics video",
    "3d smartphone app promo video commercial",
    "mobile banking app advertisement motion graphics",
]

AD_ANGLES = [
    ("إعلان ميزة محددة", "ركز على إبراز ميزة واحدة قوية من التطبيق وكيف تحل مشكلة حقيقية للتاجر فوراً."),
    ("إعلان عام للتطبيق", "قدّم التطبيق كحل شامل وموثوق لإدارة ديون المحلات والبقالات بدون إنترنت."),
    ("إعلان شرح استخدام", "اعرض بساطة وسرعة استخدام التطبيق في خطوات واضحة (مثلاً: سجّل الفاتورة أو أرسل الكشف في ثانيتين)."),
]

FEATURE_SCREEN_MAP = [
    (["فاتورة", "تفصيلية", "أصناف", "سريعة"], "assets/screens/invoice_detailed.png", "شاشة الفاتورة التفصيلية بالأصناف والحساب التلقائي"),
    (["أبناء", "خلافات", "إشعارات", "ولي الأمر"], "assets/screens/invoice_details.png", "نافذة تفاصيل الفاتورة مع أزرار الإرسال الفوري بالواتساب"),
    (["تصنيف", "3 ألوان", "ألوان", "العملاء"], "assets/screens/customers.png", "شاشة العملاء بالأرصدة الملونة (عليه فلوس / له فلوس / مسدّد)"),
    (["سند", "قبض", "دفعة"], "assets/screens/receipt_details.png", "سند القبض المالي المعتمد مع الإرسال عبر واتساب"),
    (["سقف", "آخر سداد", "تجاوزه"], "assets/screens/customer_details.png", "تفاصيل العميل: الرصيد وسقف الدين وآخر سداد"),
    (["كشف حساب", "باركود", "PDF رسمي"], "assets/screens/statement_pdf.png", "كشف حساب PDF رسمي بباركود QR وشعار أمان الديون"),
    (["تقرير الديون", "الشامل", "الجرد", "أرصدة"], "assets/screens/reports_export.png", "شاشة تصدير تقرير أرصدة جميع العملاء PDF"),
    (["الحركات", "جزئياً", "غير المسددة"], "assets/screens/transactions.png", "شاشة الحركات الشاملة والفواتير المسددة جزئياً"),
    (["قوالب", "رسائل"], "assets/screens/statement_ready.png", "نافذة جاهزية إرسال الكشف والرسائل عبر واتساب"),
    (["سحابية", "احتياطي", "ضاع", "أوفلاين"], "assets/screens/cloud_backup.png", "شاشة المزامنة السحابية والنسخ الاحتياطي الآمن"),
]

DEFAULT_FEATURES = [
    {"name": "الفاتورة السريعة والتفصيلية بالأصناف", "desc": "أنشئ فاتورة سريعة في ثانيتين أو تفصيلية بالأصناف بحساب تلقائي دقيق."},
    {"name": "إنهاء خلافات مشتريات الأبناء وإشعارات الواتساب", "desc": "أرسل الفاتورة مباشرة لولي الأمر عبر الواتساب لتنتهي الخلافات للأبد."},
    {"name": "تقرير أرصدة جميع العملاء والجرد الفوري", "desc": "استخرج تقريراً شاملاً بكل الديون والإجمالي العام بضغطة زر."},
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
    return text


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
    haystack = f"{feature['name']} {feature['desc']}"
    for keywords, screen_path, desc in FEATURE_SCREEN_MAP:
        if any(kw in haystack for kw in keywords):
            return screen_path, desc
    return "assets/screens/customers.png", "واجهة تطبيق أمان الديون الحقيقية"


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


def call_gemini(contents, expect_json=False):
    client = genai.Client(api_key=GEMINI_API_KEY)
    last_err = None
    for attempt in range(2):
        for model_name in GEMINI_MODELS:
            try:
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
                print(f"Model {model_name} failed: {err_str[:160]}")
                last_err = e
                if "503" in err_str or "429" in err_str or "UNAVAILABLE" in err_str:
                    time.sleep(2)
        time.sleep(2)
    raise RuntimeError(f"All Gemini models failed. Last error: {last_err}")


def parse_json_safely(raw_text):
    clean = raw_text.strip()
    if clean.startswith("```"):
        clean = clean.split("\n", 1)[1] if "\n" in clean else clean
        if clean.endswith("```"):
            clean = clean.rsplit("```", 1)[0]
    return json.loads(clean.strip())


def download_clean_image(url):
    r = requests.get(
        url,
        timeout=12,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
    )
    if not r.ok or len(r.content) < 12_000 or len(r.content) > 8_000_000:
        return None
    im = Image.open(io.BytesIO(r.content)).convert("RGB")
    w, h = im.size
    ratio = w / max(h, 1)
    if w < 420 or h < 320 or ratio > 2.6 or ratio < 0.40:
        return None
    im.thumbnail((1100, 1100))
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=88)
    return buf.getvalue()


def validate_app_ad_image(img_bytes):
    """التحقق عبر Gemini Vision أن الصورة إعلان احترافي لتطبيق جوال فقط"""
    prompt = """
أنت مدير فني صارم تفحص صورة مرشحة لتكون «مرجع إلهام لإعلان تطبيق جوال».

اقبل الصورة (`is_valid_app_ad: true`) **فقط** إذا كانت:
- بوستر إعلاني لتطبيق جوال، أو عرض ميزة تطبيق، أو شرح استخدام تطبيق، أو تصميم UI/App Promo احترافي.
- جودتها البصرية 7/10 فأعلى.

ارفض الصورة فوراً (`is_valid_app_ad: false`) إذا كانت:
- غير متعلقة بالتطبيقات (مثل ملابس، طعام، طبيعة، شعارات عامة بلا تطبيق، أو صور فوتوغرافية عشوائية).
- أو يغلب عليها وجود أشخاص/وجوه بشرية بشكل أساسي.

أعد JSON فقط:
{
  "is_valid_app_ad": true/false,
  "quality": 1-10,
  "style_label": "اسم الأسلوب البصري بالعربية",
  "layout_summary": "وصف سريع لتوزيع العناصر والإضاءة والزاوية في الصورة المرجعية"
}
"""
    img_part = types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg")
    return parse_json_safely(call_gemini([prompt, img_part], expect_json=True))


def fetch_verified_image_inspirations(target_count):
    state = load_json(STATE_FILE, {})
    used_urls = set(state.get("used_inspiration_urls", []))
    queries = random.sample(IMAGE_INSPIRATION_QUERIES, k=len(IMAGE_INSPIRATION_QUERIES))

    collected = []
    checked = 0
    max_checks = target_count * 5

    for query in queries:
        if len(collected) >= target_count or checked >= max_checks:
            break
        try:
            with DDGS() as ddgs:
                results = list(ddgs.images(query, max_results=12))
        except Exception as e:
            print(f"[Images] DDGS error: {e}")
            continue

        random.shuffle(results)
        for item in results:
            if len(collected) >= target_count or checked >= max_checks:
                break
            img_url = item.get("image") or ""
            source_url = item.get("url") or img_url
            if not img_url or img_url in used_urls:
                continue

            try:
                clean_bytes = download_clean_image(img_url)
                if not clean_bytes:
                    continue
                checked += 1
                verdict = validate_app_ad_image(clean_bytes)
                if verdict.get("is_valid_app_ad") and int(verdict.get("quality", 0)) >= 7:
                    used_urls.add(img_url)
                    collected.append({
                        "bytes": clean_bytes,
                        "img_url": img_url,
                        "source_url": source_url,
                        "query": query,
                        "quality": int(verdict.get("quality", 8)),
                        "style_label": verdict.get("style_label", "إعلان تطبيق احترافي"),
                        "layout_summary": verdict.get("layout_summary", ""),
                    })
                    print(f"[Images] Collected {len(collected)}/{target_count}: {verdict.get('style_label')}")
            except Exception as e:
                print(f"[Images] Skip candidate: {str(e)[:100]}")

    state["used_inspiration_urls"] = list(used_urls)[-250:]
    save_json(STATE_FILE, state)
    return collected


def validate_app_ad_video(title, desc, thumb_bytes=None):
    """التحقق أن الفيديو المرجعي يخص إعلان تطبيق أو موشن جرافيك لتطبيق"""
    prompt = f"""
أنت مخرج موشن جرافيك تفحص فيديو مرشحاً من الإنترنت ليكون «مرجع إلهام لإعلان فيديو لتطبيق جوال».
عنوان الفيديو: {title}
وصف الفيديو: {desc[:300]}

اقبل الفيديو (`is_valid_app_video: true`) فقط إذا كان يخص إعلان تطبيق جوال، عرض ميزة تطبيق، موشن جرافيك واجهات UI، أو فيديو شرح استخدام تطبيق.
ارفض أي فيديو لا يخص التطبيقات (أغاني، ألعاب عشوائية، فلوقات، أخبار، إلخ).

أعد JSON فقط:
{{
  "is_valid_app_video": true/false,
  "style_label": "اسم أسلوب الفيديو بالعربية (مثل: موشن جرافيك 3D للهاتف، استعراض ميزة، شرح استخدام سريع...)"
}}
"""
    parts = [prompt]
    if thumb_bytes:
        parts.append(types.Part.from_bytes(data=thumb_bytes, mime_type="image/jpeg"))
    return parse_json_safely(call_gemini(parts, expect_json=True))


def fetch_verified_video_inspirations(target_count):
    state = load_json(STATE_FILE, {})
    used_vids = set(state.get("used_video_urls", []))
    queries = random.sample(VIDEO_INSPIRATION_QUERIES, k=len(VIDEO_INSPIRATION_QUERIES))

    collected = []
    checked = 0
    max_checks = target_count * 6

    for query in queries:
        if len(collected) >= target_count or checked >= max_checks:
            break
        try:
            with DDGS() as ddgs:
                results = list(ddgs.videos(query, max_results=10))
        except Exception as e:
            print(f"[Videos] DDGS error: {e}")
            continue

        random.shuffle(results)
        for item in results:
            if len(collected) >= target_count or checked >= max_checks:
                break
            vid_url = item.get("content") or ""
            if not vid_url or vid_url in used_vids:
                continue

            title = item.get("title") or ""
            desc = item.get("description") or ""
            imgs = item.get("images") or {}
            thumb_url = imgs.get("large") or imgs.get("medium") or imgs.get("small") or ""

            thumb_bytes = None
            if thumb_url:
                try:
                    thumb_bytes = download_clean_image(thumb_url)
                except Exception:
                    thumb_bytes = None

            try:
                checked += 1
                verdict = validate_app_ad_video(title, desc, thumb_bytes)
                if verdict.get("is_valid_app_video"):
                    used_vids.add(vid_url)
                    collected.append({
                        "video_url": vid_url,
                        "title": title,
                        "duration": item.get("duration", ""),
                        "publisher": item.get("publisher", ""),
                        "thumb_bytes": thumb_bytes,
                        "query": query,
                        "style_label": verdict.get("style_label", "فيديو إعلان تطبيق احترافي"),
                    })
                    print(f"[Videos] Collected {len(collected)}/{target_count}: {title[:60]}")
            except Exception as e:
                print(f"[Videos] Skip candidate: {str(e)[:100]}")

    state["used_video_urls"] = list(used_vids)[-200:]
    save_json(STATE_FILE, state)
    return collected


def build_image_prompt_and_copy(app_profile, feature, screen_path, screen_desc, insp, angle_name, angle_desc):
    prompt = f"""
أنت مخرج فني محترف (Senior Art Director) تصمم بوسترات إعلانات تطبيقات بهوية «أمان الديون».

بيانات التطبيق والهوية:
{app_profile}
- الألوان الرسمية: الكحلي #062038، التركواز الزمردي #00A884، التوهج #2EE6B8، سطح التطبيق #FAF9FC.
- القيود الصارمة: ممنوع منعاً باتاً ظهور أي أشخاص أو وجوه أو أيدٍ بشرية أو حيوانات.
- زاوية الإعلان المطلوبة: {angle_name} — {angle_desc}
- الميزة/المحور: {feature['name']} ({feature['desc']})
- شاشة التطبيق الحقيقية المقترحة للتركيب في Figma: {screen_path} ({screen_desc})
- الفكرة البصرية المستلهمة من الصورة المرفقة: {insp['style_label']} — {insp['layout_summary']}

أعد JSON صالحاً فقط بهذه الحقول:
{{
  "title": "عنوان عربي قصير وجذاب للبوستر (4 إلى 7 كلمات بإملاء سليم 100%)",
  "custom_prompt": "برومبت التعديل/التوليد الخاص بنا (بالعربية الواضحة أو الإنجليزية التقنية لـ Nano Banana 3D) لإنتاج مشهد استوديو 3D مستوحى من تكوين هذه الصورة المرجعية بألوان أمان الديون (#062038 و #00A884 و #2EE6B8)، مع تحديد مكان فارغ للهاتف والشعار والعنوان العربي، وبشرط صارم: صفر أشخاص، صفر أيدٍ، صفر نصوص مشوهة، بالإضافة لملاحظة سريعة لشاشة التطبيق المقترحة ({screen_path})",
  "ad_copy": "نص إعلاني عربي احترافي (3 أسطر بحد أقصى 260 حرفاً) يناسب زاوية '{angle_name}' ويبرز التجربة المجانية 30 يوماً"
}}
"""
    img_part = types.Part.from_bytes(data=insp["bytes"], mime_type="image/jpeg")
    return parse_json_safely(call_gemini([prompt, img_part], expect_json=True))


def build_video_prompt_and_copy(app_profile, feature, screen_path, screen_desc, vid, angle_name, angle_desc):
    prompt = f"""
أنت مخرج فيديوهات موشن جرافيك إعلانية للتطبيقات (Reels / TikTok / حالات واتساب).

بيانات التطبيق والقيود الصارمة:
{app_profile}
- الألوان الرسمية: #062038، #00A884، #2EE6B8.
- القيود الصارمة: صفر أشخاص أو وجوه أو أيدٍ أو حيوانات، وصفر موسيقى أو ألحان (فقط مؤثرات صوتية SFX وتعليق صوتي عربي بصوت Charon).
- زاوية الإعلان: {angle_name} — {angle_desc}
- الميزة/المحور: {feature['name']} ({feature['desc']})
- شاشة التطبيق الحقيقية المقترحة: {screen_path} ({screen_desc})
- الفيديو المرجعي المستلهم منه: {vid['title']} ({vid['style_label']})

أعد JSON صالحاً فقط بهذه الحقول:
{{
  "title": "عنوان جذاب لفكرة الفيديو (4 إلى 7 كلمات)",
  "custom_prompt": "برومبت التعديل والإخراج الخاص بنا (للتنفيذ في Blender / Remotion / مولدات الفيديو) يحاكي إيقاع وزوايا كاميرا الفيديو المرجعي بأسلوب موشن جرافيك 3D للهاتف وألوان #062038 و #00A884، مقسّم لمشاهد سريعة مع تحديد المؤثرات الصوتية SFX ونص التعليق الصوتي بصوت Charon وذكر التجربة المجانية 30 يوماً و debtaman.com و 736664065 — بدون أي أشخاص أو موسيقى",
  "ad_copy": "نص منشور عربي قصير (3 أسطر) يرافق الفيديو عند نشره"
}}
"""
    parts = [prompt]
    if vid.get("thumb_bytes"):
        parts.append(types.Part.from_bytes(data=vid["thumb_bytes"], mime_type="image/jpeg"))
    return parse_json_safely(call_gemini(parts, expect_json=True))


def send_telegram_photo(img_bytes, caption):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto"
    resp = requests.post(
        url,
        data={"chat_id": TELEGRAM_CHAT_ID, "caption": caption[:1020], "parse_mode": "HTML"},
        files={"photo": ("inspiration.jpg", img_bytes, "image/jpeg")},
        timeout=35,
    )
    if not resp.ok:
        print("Telegram sendPhoto error:", resp.text)


def send_telegram_message(text):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    for chunk in [text[i : i + 3900] for i in range(0, len(text), 3900)]:
        requests.post(
            url,
            data={"chat_id": TELEGRAM_CHAT_ID, "text": chunk, "parse_mode": "HTML", "disable_web_page_preview": False},
            timeout=20,
        )


def run_image_job(app_profile, history, count=DAILY_IMAGES_COUNT):
    inspirations = fetch_verified_image_inspirations(count)
    if not inspirations:
        print("[Images] No verified inspirations found.")
        send_telegram_message("⚠️ لم يتم العثور على صور إلهامية مطابقة في هذا التشغيل (تحقق من سجل GitHub Actions).")
        return

    for idx, insp in enumerate(inspirations, start=1):
        feature, _, _ = pick_next_feature()
        screen_path, screen_desc = pick_matching_screen(feature)
        angle_name, angle_desc = AD_ANGLES[(idx - 1) % len(AD_ANGLES)]

        try:
            plan = build_image_prompt_and_copy(app_profile, feature, screen_path, screen_desc, insp, angle_name, angle_desc)
        except Exception as e:
            print(f"[Images] Plan error: {e}")
            continue

        ad_id = f"img_{int(datetime.now(timezone.utc).timestamp())}_{idx}"
        out_dir = os.path.join("docs", "generated", ad_id)
        os.makedirs(out_dir, exist_ok=True)
        insp_path = os.path.join(out_dir, "inspiration.jpg")
        with open(insp_path, "wb") as f:
            f.write(insp["bytes"])

        title = plan.get("title", feature["name"]).strip()
        custom_prompt = plan.get("custom_prompt", "").strip()
        short_copy = plan.get("ad_copy", "").strip()
        full_ad_copy = f"{short_copy}\n\n{AD_FOOTER}"

        caption = (
            f"🎨 <b>إلهام صورة ({idx}/{len(inspirations)}) — {html.escape(angle_name)}</b>\n"
            f"🎯 المحور: <b>{html.escape(feature['name'])}</b>\n"
            f"✨ العنوان: {html.escape(title)}\n"
            f"🔗 المصدر: {html.escape(insp['source_url'][:180])}"
        )
        send_telegram_photo(insp["bytes"], caption)

        details_msg = (
            f"🤖 <b>برومبت التعديل الخاص بنا (Nano Banana + Figma):</b>\n"
            f"<pre>{html.escape(custom_prompt)}</pre>\n\n"
            f"📢 <b>النص الإعلاني الجاهز:</b>\n"
            f"<pre>{html.escape(full_ad_copy)}</pre>"
        )
        send_telegram_message(details_msg)

        entry = {
            "id": ad_id,
            "date": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "type": "image",
            "ad_angle": angle_name,
            "feature_name": feature["name"],
            "style_name": insp["style_label"],
            "title": title,
            "image_url": f"generated/{ad_id}/inspiration.jpg",
            "inspiration_local": f"generated/{ad_id}/inspiration.jpg",
            "source_url": insp["source_url"],
            "screen_suggestion": screen_path,
            "prompt": custom_prompt,
            "ad_copy": full_ad_copy,
            "generated": {},
        }
        history.insert(0, entry)
        save_json(HISTORY_FILE, history)
        print(f"[Images] Saved & sent {ad_id}")


def run_video_job(app_profile, history, count=DAILY_VIDEOS_COUNT):
    videos = fetch_verified_video_inspirations(count)
    if not videos:
        print("[Videos] No verified video inspirations found.")
        send_telegram_message("⚠️ لم يتم العثور على فيديوهات إلهامية مطابقة في هذا التشغيل (تحقق من سجل GitHub Actions).")
        return

    for idx, vid in enumerate(videos, start=1):
        feature, _, _ = pick_next_feature()
        screen_path, screen_desc = pick_matching_screen(feature)
        angle_name, angle_desc = AD_ANGLES[(idx - 1) % len(AD_ANGLES)]

        try:
            plan = build_video_prompt_and_copy(app_profile, feature, screen_path, screen_desc, vid, angle_name, angle_desc)
        except Exception as e:
            print(f"[Videos] Plan error: {e}")
            continue

        vid_id = f"vid_{int(datetime.now(timezone.utc).timestamp())}_{idx}"
        out_dir = os.path.join("docs", "generated", vid_id)
        os.makedirs(out_dir, exist_ok=True)
        thumb_rel = ""
        if vid.get("thumb_bytes"):
            thumb_path = os.path.join(out_dir, "thumbnail.jpg")
            with open(thumb_path, "wb") as f:
                f.write(vid["thumb_bytes"])
            thumb_rel = f"generated/{vid_id}/thumbnail.jpg"

        title = plan.get("title", vid["title"] or feature["name"]).strip()
        custom_prompt = plan.get("custom_prompt", "").strip()
        short_copy = plan.get("ad_copy", "").strip()
        full_ad_copy = f"{short_copy}\n\n{AD_FOOTER}"

        header_msg = (
            f"🎬 <b>إلهام فيديو ({idx}/{len(videos)}) — {html.escape(angle_name)}</b>\n"
            f"🎯 المحور: <b>{html.escape(feature['name'])}</b>\n"
            f"🎞️ الستايل: <i>{html.escape(vid['style_label'])}</i>\n"
            f"🔗 رابط الفيديو المرجعي: {html.escape(vid['video_url'])}"
        )
        if vid.get("thumb_bytes"):
            send_telegram_photo(vid["thumb_bytes"], header_msg)
        else:
            send_telegram_message(header_msg)

        details_msg = (
            f"🤖 <b>برومبت التعديل والإخراج الخاص بنا (صفر أرواح • صفر موسيقى):</b>\n"
            f"<pre>{html.escape(custom_prompt)}</pre>\n\n"
            f"📢 <b>النص الإعلاني الجاهز:</b>\n"
            f"<pre>{html.escape(full_ad_copy)}</pre>"
        )
        send_telegram_message(details_msg)

        entry = {
            "id": vid_id,
            "date": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "type": "video",
            "ad_angle": angle_name,
            "feature_name": feature["name"],
            "style_name": vid["style_label"],
            "title": title,
            "image_url": thumb_rel,
            "inspiration_local": thumb_rel,
            "source_url": vid["video_url"],
            "screen_suggestion": screen_path,
            "prompt": custom_prompt,
            "ad_copy": full_ad_copy,
            "generated": {},
        }
        history.insert(0, entry)
        save_json(HISTORY_FILE, history)
        print(f"[Videos] Saved & sent {vid_id}")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "both"
    app_profile = load_app_profile()
    history = load_json(HISTORY_FILE, [])

    if mode in ("image", "both"):
        run_image_job(app_profile, history, count=DAILY_IMAGES_COUNT)
    if mode in ("video", "both"):
        run_video_job(app_profile, history, count=DAILY_VIDEOS_COUNT)


if __name__ == "__main__":
    main()

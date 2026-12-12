import os
import sys
import io
import json
import html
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

HISTORY_FILE = "docs/history.json"
APP_FILE = "my_app.txt"

GEMINI_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-3-flash-preview",
    "gemini-2.5-flash",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
}


def load_app_profile():
    if not os.path.exists(APP_FILE):
        return "تطبيق موبايل حديث", ["mobile app ad poster design"], ["mobile app promo video"]
    with open(APP_FILE, "r", encoding="utf-8") as f:
        text = f.read()

    img_kw = ["fintech mobile app UI mockup poster design clean 3d", "modern corporate banking app social media ad graphic no people"]
    vid_kw = ["mobile app UI motion graphics promo video", "fintech app 3d smartphone commercial animation"]

    for line in text.splitlines():
        if line.strip().startswith("IMAGE_KEYWORDS:"):
            parts = [x.strip() for x in line.split(":", 1)[1].split(",") if x.strip()]
            if parts:
                img_kw = parts
        elif line.strip().startswith("VIDEO_KEYWORDS:"):
            parts = [x.strip() for x in line.split(":", 1)[1].split(",") if x.strip()]
            if parts:
                vid_kw = parts

    return text, img_kw, vid_kw


def load_history():
    os.makedirs("docs", exist_ok=True)
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def save_history(history):
    os.makedirs("docs", exist_ok=True)
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def call_gemini(contents):
    client = genai.Client(api_key=GEMINI_API_KEY)
    last_err = None
    for model_name in GEMINI_MODELS:
        try:
            print(f"Trying Gemini model: {model_name}")
            response = client.models.generate_content(
                model=model_name,
                contents=contents,
            )
            if response and response.text:
                return response.text.strip()
        except Exception as e:
            print(f"Model {model_name} failed: {e}")
            last_err = e
    raise RuntimeError(f"All Gemini models failed. Last error: {last_err}")


def split_sections(text):
    analysis = text
    prompt_box = ""
    if "===PROMPT===" in text:
        parts = text.split("===PROMPT===", 1)
        analysis = parts[0].replace("===ANALYSIS===", "").strip()
        prompt_box = parts[1].strip()
    return analysis, prompt_box


def download_valid_image(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code != 200 or len(r.content) < 10000:
            return None
        img = Image.open(io.BytesIO(r.content))
        if img.width < 300 or img.height < 300:
            return None
        if img.mode != "RGB":
            img = img.convert("RGB")
        img.thumbnail((1280, 1280))
        out = io.BytesIO()
        img.save(out, format="JPEG", quality=88)
        return out.getvalue()
    except Exception:
        return None


def send_telegram_message(text):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    chunks = [text[i : i + 3900] for i in range(0, len(text), 3900)]
    for chunk in chunks:
        resp = requests.post(
            url,
            data={
                "chat_id": TELEGRAM_CHAT_ID,
                "text": chunk,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            },
            timeout=20,
        )
        if not resp.ok:
            requests.post(
                url,
                data={"chat_id": TELEGRAM_CHAT_ID, "text": chunk},
                timeout=20,
            )


def send_telegram_photo(img_bytes, caption):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto"
    resp = requests.post(
        url,
        data={
            "chat_id": TELEGRAM_CHAT_ID,
            "caption": caption[:1000],
            "parse_mode": "HTML",
        },
        files={"photo": ("ad_creative.jpg", img_bytes, "image/jpeg")},
        timeout=30,
    )
    if not resp.ok:
        print("Telegram sendPhoto error:", resp.text)


def run_image_job(app_profile, keywords, history):
    seen_urls = {item.get("image_url") for item in history}
    random.shuffle(keywords)

    selected = None
    img_bytes = None
    used_kw = ""

    ddgs = DDGS(timeout=15)
    for kw in keywords:
        try:
            print(f"Searching images for: {kw}")
            results = ddgs.images(query=kw, max_results=25)
            random.shuffle(results)
            for item in results:
                img_url = item.get("image")
                if not img_url or img_url in seen_urls:
                    continue
                data = download_valid_image(img_url)
                if data:
                    selected = item
                    img_bytes = data
                    used_kw = kw
                    break
            if selected:
                break
        except Exception as e:
            print(f"Image search error for '{kw}': {e}")

    if not selected or not img_bytes:
        print("No new valid image found this run.")
        return

    prompt = f"""
أنت خبير تسويق إعلاني وتصميم إبداعي لتطبيقات الجوال.
هذه معلومات التطبيق الذي نعمل عليه وهويته وشروطه الإلزامية:
{app_profile}

انظر جيداً إلى الصورة الإعلانية المرفقة، وقدم لي ردك مقسماً بالضبط بعلامتين كالتالي:

===ANALYSIS===
1. **تحليل الإعلان:** لماذا هذا التصميم جذاب وما الفكرة الإبداعية فيه؟ (باختصار ووضوح بالعربية)
2. **أي صور من تطبيقنا نرفعها مع البرومبت:** اقترح عليّ بالضبط أي واجهة من تطبيق (أمان الديون) أرفعها مع هذه الصورة (مثلاً: واجهة قائمة العملاء، أو الفاتورة التفصيلية، أو سند القبض) + صورة الشعار.

===PROMPT===
اكتب هنا برومبت احترافي جاهز للنسخ **باللغة العربية الفصحى الواضحة بالكامل** (بدون أي جمل إنجليزية باستثناء رابط الموقع debtaman.com)، ومصاغ خصيصاً لأرسله لأداة توليد وتعديل الصور بالذكاء الاصطناعي مع عدة صور مرفقة، بحيث يتبع التعليمات التالية بدقة:
1. يبدأ بتوجيه صريح للصور المرفقة هكذا:
   "صمّم إعلاناً احترافياً لتطبيق (أمان الديون) بالاعتماد على **الصورة الأولى** كمرجع للستايل العام، التوزيع البصري، الإضاءة، وزاوية العرض فقط (مع تجاهل نصوصها الأصلية تماماً وإزالة أي أشخاص أو وجوه أو أيدي بشرية إن وجدت فيها). واستخدم **صور واجهات التطبيق المرفقة** لعرضها بدقة ووضوح داخل شاشة الجوال والبطاقات العائمة في التصميم، وضع **صورة الشعار المرفقة** (شعار درع أمان الديون) بشكل واضح وفخم في مكان بارز."
2. يصف بدقة كيف نطبق نفس أسلوب الصورة الأولى ولكن بألوان وهوية تطبيق (أمان الديون): الكحلي الداكن الفخم (#062343)، الفضي المعدني، الخلفية النظيفة، مع لمسات الأخضر الزمردي والأحمر القرمزي من واجهة التطبيق.
3. يحدد بالضبط **النصوص العربية** المطلوب كتابتها داخل التصميم الإعلاني بخط عربي عصري عريض وواضح ومقروء (عنوان رئيسي قوي وجذاب يناسب أصحاب المحلات والتجار + سطر فرعي يبرز ميزة واحدة قوية + زر أو عبارة الدعوة للتحميل: "جرّبه مجاناً 30 يوماً — debtaman.com").
4. يختم بتأكيد صارم: "تصميم جرافيك عصري ونظيف بجودة 4K مثل إعلانات الشركات التقنية والبنكية الكبرى، بدون أي صور أشخاص أو وجوه أو أيدي بشرية أو كائنات حية أو أرواح نهائياً، وبدون ذكر Google Play أو App Store."

مهم جداً: اكتب نص البرومبت العربي الجاهز للنسخ فقط داخل هذا القسم بدون أي مقدمات أو شروحات إضافية.
"""

    ai_text = call_gemini([
        types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"),
        prompt,
    ])
    analysis, ready_prompt = split_sections(ai_text)

    title = selected.get("title") or "إعلان تطبيق إبداعي"
    source_url = selected.get("url") or selected.get("image")

    caption = (
        f"🎨 <b>فكرة صورة إعلانية جديدة!</b>\n"
        f"🔎 كلمة البحث: <i>{html.escape(used_kw)}</i>\n"
        f"🔗 <a href=\"{html.escape(source_url)}\">رابط المصدر الأصلي</a>"
    )
    send_telegram_photo(img_bytes, caption)

    msg = f"📊 <b>التحليل والواجهات المقترحة:</b>\n{html.escape(analysis)}"
    if ready_prompt:
        msg += f"\n\n📋 <b>البرومبت العربي الجاهز (اضغط عليه للنسخ وأرفق معه الصورة الأولى + واجهات التطبيق + الشعار):</b>\n<pre>{html.escape(ready_prompt)}</pre>"
    send_telegram_message(msg)

    entry = {
        "id": f"img_{int(datetime.now(timezone.utc).timestamp())}",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "type": "image",
        "title": title,
        "keyword": used_kw,
        "image_url": selected.get("image"),
        "source_url": source_url,
        "analysis": analysis,
        "prompt": ready_prompt,
    }
    history.insert(0, entry)
    save_history(history)
    print("Image job completed successfully!")


def run_video_job(app_profile, keywords, history):
    seen_urls = {item.get("source_url") for item in history}
    random.shuffle(keywords)

    selected = None
    used_kw = ""
    ddgs = DDGS(timeout=15)

    for kw in keywords:
        try:
            print(f"Searching videos for: {kw}")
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
        print("No new video found this run.")
        return

    vid_url = selected.get("content", "")
    title = selected.get("title", "فيديو إعلاني")
    desc = selected.get("description", "")
    duration = selected.get("duration", "")
    thumb_url = ""
    images_dict = selected.get("images") or {}
    if isinstance(images_dict, dict):
        thumb_url = images_dict.get("large") or images_dict.get("medium") or ""

    thumb_bytes = download_valid_image(thumb_url) if thumb_url else None

    prompt = f"""
أنت مخرج إعلانات ومخطط فيديوهات موشن جرافيك قصيرة (Reels / TikTok) لتطبيقات الجوال.
هذه معلومات التطبيق الذي نعمل عليه وشروطه الإلزامية:
{app_profile}

وجدنا هذا الفيديو الإعلاني في السوق:
- العنوان: {title}
- الوصف: {desc}
- المدة: {duration}
- الرابط: {vid_url}

مهم جداً: يجب أن تكون كل المشاهد المقترحة **موشن جرافيك، تحريك واجهات التطبيق، ونصوص متحركة نظيفة بدون أي ظهور لأشخاص أو وجوه أو أيدي بشرية أو كائنات حية نهائياً**، ومع ذكر التحميل عبر الموقع debtaman.com فقط (بدون Google Play أو App Store).

قدم لي ردك مقسماً بالضبط بعلامتين كالتالي:

===ANALYSIS===
1. **فكرة الفيديو ولماذا يجذب المشاهدين.**
2. **خطوات التنفيذ والمشاهد (Shot List):** تفاصيل المشهد 1، المشهد 2، المشهد 3... (باستخدام لقطات شاشة تطبيق أمان الديون + الموشن جرافيك + الشعار).

===PROMPT===
اكتب هنا السكريبت العربي الكامل (التعليق الصوتي باللهجة العربية البسيطة بلمسة يمنية حضرمية + النصوص المكتوبة على الشاشة) جاهزاً للتنفيذ، مع هوك قوي جداً في أول 3 ثوانٍ وخاتمة: "جرّبه مجاناً 30 يوماً — حمّله الآن عبر موقعنا debtaman.com".
"""

    contents = [prompt]
    if thumb_bytes:
        contents.insert(0, types.Part.from_bytes(data=thumb_bytes, mime_type="image/jpeg"))

    ai_text = call_gemini(contents)
    analysis, script_text = split_sections(ai_text)

    if thumb_bytes:
        caption = (
            f"🎬 <b>فكرة فيديو إعلاني جديد!</b>\n"
            f"📌 {html.escape(title)}\n"
            f"🔗 <a href=\"{html.escape(vid_url)}\">شاهد الفيديو الأصلي من هنا</a>"
        )
        send_telegram_photo(thumb_bytes, caption)

    msg = (
        f"🎬 <b>تحليل وخطوات تنفيذ الفيديو:</b>\n"
        f"🔗 {html.escape(vid_url)}\n\n"
        f"{html.escape(analysis)}"
    )
    if script_text:
        msg += f"\n\n📝 <b>السكريبت الجاهز لتطبيقك (اضغط للنسخ):</b>\n<pre>{html.escape(script_text)}</pre>"
    send_telegram_message(msg)

    entry = {
        "id": f"vid_{int(datetime.now(timezone.utc).timestamp())}",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "type": "video",
        "title": title,
        "keyword": used_kw,
        "image_url": thumb_url,
        "source_url": vid_url,
        "analysis": analysis,
        "prompt": script_text,
    }
    history.insert(0, entry)
    save_history(history)
    print("Video job completed successfully!")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "image"
    app_profile, img_kw, vid_kw = load_app_profile()
    history = load_history()

    if mode in ("image", "both"):
        run_image_job(app_profile, img_kw, history)
    if mode in ("video", "both"):
        run_video_job(app_profile, vid_kw, history)


if __name__ == "__main__":
    main()

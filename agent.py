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
from PIL import Image, ImageChops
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
ASSETS_DIR = "assets"
IMAGES_LIST_FILE = "assets/images_list.txt"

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

# استعلامات مركّزة 100% على بوسترات إعلانات تطبيقات الجوال الاحترافية (بدون فواتير ورقية!)
PRO_DESIGN_QUERIES = [
    "site:dribbble.com fintech mobile app promo banner iphone mockup",
    "site:dribbble.com banking app bento grid UI presentation",
    "site:behance.net fintech mobile app social media ad poster smartphone",
    "site:behance.net mobile app store screenshot presentation fintech",
    "site:pinterest.com fintech mobile app advertisement poster smartphone UI",
    "site:dribbble.com digital wallet app marketing graphic smartphone",
    "site:behance.net saas mobile app launch poster 3d smartphone",
]

FEATURES = [
    {
        "id": 1,
        "name": "الفاتورة السريعة والتفصيلية بالأصناف",
        "desc": "أنشئ فاتورة سريعة بالمبلغ والملاحظة في ثانيتين، أو فاتورة تفصيلية بالمنتجات والكميات والأسعار مع حساب تلقائي للإجمالي.",
        "default_screen": "screens/invoice_detailed.png",
        "second_screen": "screens/invoice_quick.png",
        "default_element": "elements/card_debt.png",
    },
    {
        "id": 2,
        "name": "إنهاء خلافات مشتريات الأبناء وإشعارات الواتساب",
        "desc": "سجّل الملاحظة مثل (شلها ابنه أحمد) وأرسل الفاتورة مباشرة لولي الأمر عبر الواتساب أو SMS لتنتهي الخلافات للأبد.",
        "default_screen": "screens/invoice_quick.png",
        "second_screen": "screens/invoice_details.png",
        "default_element": "elements/card_debt.png",
    },
    {
        "id": 3,
        "name": "تصنيف العملاء الذكي بـ 3 ألوان واضحة",
        "desc": "اعرف حالة كل عميل بنظرة واحدة: أحمر (عليه فلوس)، أزرق (له فلوس)، أخضر (مسدّد بالكامل) مع بحث وفلاتر فورية.",
        "default_screen": "screens/customers.png",
        "second_screen": "screens/customer_details.png",
        "default_element": "elements/card_paid.png",
    },
    {
        "id": 4,
        "name": "سند القبض المالي المعتمد وتحديث الرصيد فوراً",
        "desc": "سجّل أي دفعة مستلمة وأصدر سند قبض معتمد وأرسله للعميل فوراً عبر الواتساب أو SMS مع خصم تلقائي من رصيده.",
        "default_screen": "screens/receipt_details.png",
        "second_screen": "screens/receipt_add.png",
        "default_element": "elements/card_paid.png",
    },
    {
        "id": 5,
        "name": "تحديد سقف الدين للعميل ومتابعة آخر سداد",
        "desc": "احمِ تجارتك بوضع سقف دين لكل عميل وتنبيه تلقائي عند تجاوزه، مع معرفة آخر تاريخ سداد والاتصال أو المراسلة بضغطة زر.",
        "default_screen": "screens/customer_details.png",
        "second_screen": "screens/add_customer.png",
        "default_element": "elements/card_debt.png",
    },
    {
        "id": 6,
        "name": "كشف حساب PDF رسمي بباركود وإرساله بالواتساب",
        "desc": "صدّر كشف حساب PDF رسمي بشعار متجرك وأرسله للعميل على الواتساب بضغطة زر واحدة.",
        "default_screen": "screens/statement_ready.png",
        "second_screen": "screens/statement_pdf.png",
        "default_element": "elements/card_credit.png",
    },
    {
        "id": 7,
        "name": "تقرير الديون الشامل والجرد الفوري بضغطة زر",
        "desc": "وداعاً للآلة الحاسبة والورقة والقلم؛ استخرج تقريراً شاملاً جاهزاً للطباعة بكل العملاء المدينين والإجمالي العام للديون فوراً.",
        "default_screen": "screens/debt_report_total.png",
        "second_screen": "screens/reports_export.png",
        "default_element": "elements/card_debt.png",
    },
    {
        "id": 8,
        "name": "سجل الحركات الشامل ومتابعة الفواتير المسددة جزئياً",
        "desc": "راقب آلاف الفواتير وسندات القبض واعرف الفواتير غير المسددة والمسددة جزئياً بكل دقة ووضوح.",
        "default_screen": "screens/transactions.png",
        "second_screen": "screens/statement.png",
        "default_element": "elements/card_debt.png",
    },
    {
        "id": 9,
        "name": "تخصيص قوالب رسائل الواتساب والـ SMS باسم متجرك",
        "desc": "عدّل نص رسائل الفواتير وسندات القبض كما تحب ليظهر اسم متجرك واسم العميل والمبلغ والتاريخ تلقائياً.",
        "default_screen": "screens/message_templates.png",
        "second_screen": "screens/invoice_details.png",
        "default_element": "elements/card_paid.png",
    },
    {
        "id": 10,
        "name": "المزامنة السحابية والنسخ الاحتياطي الآمن",
        "desc": "احفظ حسابات متجرك وبيانات عملائك على الإنترنت واسترجعها بأمان في أي وقت حتى لو ضاع أو تعطل جوالك.",
        "default_screen": "screens/cloud_backup.png",
        "second_screen": "screens/login.png",
        "default_element": "elements/card_credit.png",
    },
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
        "mobile app UI motion graphics promo video",
        "fintech app 3d smartphone commercial animation",
        "modern saas mobile app typography promo video",
    ]
    for line in text.splitlines():
        if line.strip().startswith("VIDEO_KEYWORDS:"):
            parts = [x.strip() for x in line.split(":", 1)[1].split(",") if x.strip()]
            if parts:
                vid_kw = parts

    images_catalog = ""
    if os.path.exists(IMAGES_LIST_FILE):
        with open(IMAGES_LIST_FILE, "r", encoding="utf-8") as f:
            images_catalog = f.read()

    return text, images_catalog, vid_kw


def pick_next_feature():
    state = load_json(STATE_FILE, {"used_features": [], "cycle": 1})
    used = state.get("used_features", [])
    remaining = [f for f in FEATURES if f["id"] not in used]
    if not remaining:
        used = []
        state["cycle"] = state.get("cycle", 1) + 1
        remaining = FEATURES

    chosen = remaining[0]
    used.append(chosen["id"])
    state["used_features"] = used
    state["last_feature_id"] = chosen["id"]
    state["total_features"] = len(FEATURES)
    save_json(STATE_FILE, state)
    return chosen, len(used), len(FEATURES)


def resolve_asset_path(rel_path, fallback_path):
    for candidate in (rel_path, fallback_path):
        if candidate:
            full = os.path.join(ASSETS_DIR, candidate.lstrip("/"))
            if os.path.exists(full):
                return full
    screens_dir = os.path.join(ASSETS_DIR, "screens")
    if os.path.isdir(screens_dir):
        for fn in sorted(os.listdir(screens_dir)):
            if fn.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                return os.path.join(screens_dir, fn)
    return None


def image_to_data_uri(full_path, auto_trim=False):
    if not full_path or not os.path.exists(full_path):
        return ""
    img = Image.open(full_path).convert("RGBA")
    if auto_trim:
        rgb = img.convert("RGB")
        bg_color = rgb.getpixel((5, 5))
        bg = Image.new("RGB", rgb.size, bg_color)
        diff = ImageChops.difference(rgb, bg).convert("L")
        mask = diff.point(lambda p: 255 if p > 18 else 0)
        bbox = mask.getbbox()
        if bbox:
            pad = 14
            left = max(0, bbox[0] - pad)
            top = max(0, bbox[1] - pad)
            right = min(img.width, bbox[2] + pad)
            bottom = min(img.height, bbox[3] + pad)
            img = img.crop((left, top, right, bottom))

    img.thumbnail((1100, 1400))
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    return f"data:image/png;base64,{b64}"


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


def inspect_inspiration_image(img_bytes):
    """فلتر صارم جداً: يقبل فقط بوسترات وتصاميم إعلانات تطبيقات جوال احترافية فيها جوال Smartphone وتوزيع إبداعي"""
    check_prompt = """
Inspect this image VERY STRICTLY. Return JSON:
{"valid": true or false, "layout_summary": "short description of visual layout, background mood, card placement, and phone angle", "reason": "short reason"}

Return valid=true ONLY IF:
1. It is a REAL professional mobile app advertisement poster, Dribbble/Behance mobile app UI showcase, App Store screenshot promo, or modern fintech Bento Grid marketing graphic.
2. It visibly features at least ONE smartphone/mobile UI screen AND polished marketing graphic design (background, typography, visual hierarchy).
3. It has NO cartoons/animals/memes, NO plain blank Word/PDF invoice documents, NO spreadsheets, and NO dominant human portraits/faces.

Return valid=false for blank invoice templates, paper forms, cartoons, food, plain web tables, or unrelated stock photos.
"""
    try:
        res = parse_json_safely(
            call_gemini([types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"), check_prompt], expect_json=True)
        )
        ok = bool(res.get("valid", False))
        summary = res.get("layout_summary", "")
        print(f"Strict filter -> valid={ok} | {res.get('reason', '')}")
        return ok, summary
    except Exception as e:
        print(f"Filter error: {e}")
        return False, ""


def find_pro_inspiration(seen_urls):
    queries = PRO_DESIGN_QUERIES.copy()
    random.shuffle(queries)
    ddgs = DDGS(timeout=15)
    checked = 0
    fallback = None

    for kw in queries:
        try:
            print(f"Searching pro mobile app posters: {kw}")
            results = ddgs.images(query=kw, max_results=20)
            random.shuffle(results)
            for item in results:
                img_url = item.get("image")
                if not img_url or img_url in seen_urls:
                    continue
                data = download_valid_image(img_url)
                if not data:
                    continue
                if fallback is None:
                    fallback = (item, data, kw, "Modern clean mobile app presentation with bold typography and smartphone showcase")
                checked += 1
                ok, summary = inspect_inspiration_image(data)
                if ok:
                    return item, data, kw, summary
                if checked >= 12:
                    return fallback
        except Exception as e:
            print(f"Search error for '{kw}': {e}")
    return fallback if fallback else (None, None, "", "")


def extract_section(text, tag, next_tags):
    if tag not in text:
        return ""
    part = text.split(tag, 1)[1]
    for nt in next_tags:
        if nt in part:
            part = part.split(nt, 1)[0]
    part = part.strip()
    if part.startswith("```"):
        part = part.split("\n", 1)[1] if "\n" in part else part
        if part.endswith("```"):
            part = part.rsplit("```", 1)[0]
    return part.strip()


def wrap_in_agency_shell(w, h, inner_html, logo_uri, screen1_uri, screen2_uri, element_uri):
    # استبدال الصور الحقيقية بدقة وإزالة أي وسم لصورة غير موجودة
    html_body = inner_html
    html_body = html_body.replace("{{LOGO}}", logo_uri)
    html_body = html_body.replace("{{SCREEN_1}}", screen1_uri)
    if screen2_uri:
        html_body = html_body.replace("{{SCREEN_2}}", screen2_uri)
    else:
        html_body = re.sub(r'<img[^>]*\{\{SCREEN_2\}\}[^>]*>', '', html_body)
    if element_uri:
        html_body = html_body.replace("{{ELEMENT}}", element_uri)
    else:
        html_body = re.sub(r'<img[^>]*\{\{ELEMENT\}\}[^>]*>', '', html_body)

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
    position: absolute; inset: 0; pointer-events: none; z-index: 50; opacity: 0.045;
    background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
  }
  /* مجسّم جوال احترافي بـ Dynamic Island وإطار تيتانيوم وظل استوديو */
  .iphone-frame {
    position: relative;
    background: linear-gradient(145deg, #334155 0%, #0b1120 45%, #1e293b 100%);
    padding: 11px;
    border-radius: 44px;
    box-shadow: 0 36px 80px -14px rgba(0,0,0,0.62), inset 0 1px 1px rgba(255,255,255,0.35), 0 0 0 1.5px rgba(255,255,255,0.16);
    display: inline-block;
  }
  .iphone-frame::before {
    content: "";
    position: absolute;
    top: 18px;
    left: 50%;
    transform: translateX(-50%);
    width: 88px;
    height: 22px;
    background: #020617;
    border-radius: 999px;
    z-index: 15;
    box-shadow: inset 0 0 0 1px rgba(255,255,255,0.08);
  }
  .iphone-screen {
    display: block;
    border-radius: 34px;
    object-fit: cover;
    object-position: top;
    background: #ffffff;
  }
  .glass-card {
    background: rgba(255, 255, 255, 0.09);
    border: 1px solid rgba(255, 255, 255, 0.18);
    backdrop-filter: blur(14px);
    box-shadow: 0 20px 45px rgba(0, 0, 0, 0.25);
  }
  .floating-ui {
    border-radius: 20px;
    box-shadow: 0 26px 60px rgba(0, 0, 0, 0.48), 0 0 0 2px rgba(255, 255, 255, 0.28);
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


def fallback_html(fmt, title, subtitle):
    t = html.escape(title)
    s = html.escape(subtitle)
    if fmt == "facebook":
        return f"""
        <div class="w-full h-full bg-gradient-to-br from-[#062343] via-[#092e57] to-[#031326] text-white p-10 flex items-center justify-between gap-8 relative">
          <div class="flex-1 flex flex-col justify-between h-full">
            <div class="flex items-center gap-4">
              <img src="{{{{LOGO}}}}" class="w-16 h-16 rounded-2xl shadow-xl border border-white/20" />
              <div><div class="text-2xl font-black">أمان الديون</div><div class="text-sm text-slate-300">دقة وأمان في متابعة حساباتكم</div></div>
            </div>
            <div>
              <h1 class="text-4xl font-black leading-tight mb-3">{t}</h1>
              <p class="text-lg text-slate-300 leading-relaxed">{s}</p>
            </div>
            <div class="flex items-center justify-between glass-card rounded-2xl px-5 py-3">
              <span class="bg-emerald-500 text-white font-extrabold px-5 py-2 rounded-xl text-base">جرّبه مجاناً 30 يوماً</span>
              <span class="font-black text-xl tracking-wide" dir="ltr">debtaman.com</span>
            </div>
          </div>
          <div class="relative flex items-center justify-center">
            <div class="iphone-frame"><img src="{{{{SCREEN_1}}}}" class="iphone-screen w-[280px] h-[500px]" /></div>
            <img src="{{{{ELEMENT}}}}" class="floating-ui w-[220px] absolute -left-4 bottom-6 -rotate-3" />
          </div>
        </div>"""
    h_img = "h-[820px] w-[440px]" if fmt == "whatsapp" else "h-[600px] w-[360px]"
    pad = "p-16" if fmt == "whatsapp" else "p-12"
    return f"""
    <div class="w-full h-full bg-gradient-to-br from-[#062343] via-[#0a3360] to-[#031326] text-white {pad} flex flex-col justify-between relative">
      <div class="flex items-center justify-between">
        <div class="flex items-center gap-4">
          <img src="{{{{LOGO}}}}" class="w-18 h-18 rounded-2xl shadow-xl border border-white/20" style="width:72px;height:72px;" />
          <div><div class="text-3xl font-black">أمان الديون</div><div class="text-base text-slate-300">دقة وأمان في متابعة حساباتكم</div></div>
        </div>
        <div class="glass-card px-5 py-2 rounded-full text-emerald-300 font-extrabold text-lg">تجربة 30 يوماً مجاناً</div>
      </div>
      <div class="text-center my-2">
        <h1 class="text-5xl font-black leading-tight mb-3">{t}</h1>
        <p class="text-2xl text-slate-300">{s}</p>
      </div>
      <div class="flex-1 flex items-center justify-center relative">
        <div class="iphone-frame"><img src="{{{{SCREEN_1}}}}" class="iphone-screen {h_img}" /></div>
        <img src="{{{{ELEMENT}}}}" class="floating-ui w-[320px] absolute left-4 bottom-10 -rotate-3" />
      </div>
      <div class="glass-card rounded-2xl px-7 py-4 flex items-center justify-between">
        <span class="bg-emerald-500 text-white font-extrabold px-6 py-3 rounded-xl text-xl">حمّله مجاناً الآن</span>
        <span class="font-black text-2xl" dir="ltr">debtaman.com</span>
      </div>
    </div>"""


def render_all_formats(ad_id, html_map, meta, logo_uri, screen1_uri, screen2_uri, element_uri):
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
            inner = html_map.get(fmt, "")
            if len(inner) < 120 or "{{SCREEN_1}}" not in inner:
                print(f"Using luxury fallback for {fmt}")
                inner = fallback_html(fmt, meta.get("headline", "أمان الديون"), meta.get("subheadline", ""))

            full_html = wrap_in_agency_shell(w, h, inner, logo_uri, screen1_uri, screen2_uri, element_uri)
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
            page.set_content(full_html, wait_until="networkidle")
            page.wait_for_timeout(1200)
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


def run_image_job(app_profile, images_catalog, history):
    feature, step_num, total_features = pick_next_feature()
    seen_urls = {item.get("image_url") for item in history}

    selected, insp_bytes, used_kw, layout_summary = find_pro_inspiration(seen_urls)
    if not selected or not insp_bytes:
        print("No valid inspiration image found.")
        return

    prompt = f"""
أنت مدير فني ومصمم جرافيك عالمي (بمستوى Apple و Stripe و Dribbble Top Shots) ومتخصص في إعلانات تطبيقات الفنتك باستخدام Tailwind CSS.

معلومات التطبيق وشروطه الصارمة:
{app_profile}

ميزة اليوم التي يجب أن يركز عليها الإعلان بالكامل:
- اسم الميزة: {feature['name']}
- وصف الميزة: {feature['desc']}

قائمة صور التطبيق المتوفرة في مجلد assets:
{images_catalog}

تحليل الصورة الإلهامية المرفقة: {layout_summary}

مهمتك الآن:
انظر جيداً إلى **الصورة الإلهامية المرفقة** وقلّد **فعلياً تركيبتها البصرية وتوزيع عناصرها ومزاجها اللوني (فاتح نظيف أم داكن فخم، شبكة Bento Grid أم جوالين متداخلين أم تقسيم قطري أم بطاقات عائمة)**، لكن طوّعها بالكامل لهوية تطبيق **(أمان الديون)** (#062343 كحلي داكن، فضي، أبيض نظيف، أخضر زمردي #10b981، أحمر قرمزي #dc2626) وبدون أي أشخاص أو وجوه أو أيدي أو أرواح نهائياً!

أعد لي الرد مقسّماً بالضبط بهذه العلامات الأربع (بدون أي كلام خارجها):

===META_JSON===
{{
  "selected_screen_1": "أفضل شاشة رئيسية من قائمة screens/... لميزة اليوم",
  "selected_screen_2": "شاشة ثانية مكملة من قائمة screens/... أو اتركها فارغة",
  "selected_element": "أفضل بطاقة مقتطعة من elements/... أو اتركها فارغة",
  "headline": "عنوان عربي قوي من 4 إلى 7 كلمات بإملاء سليم 100%",
  "subheadline": "سطر فرعي عربي واضح من 8 إلى 14 كلمة",
  "ad_copy": "نص إعلاني عربي قصير وقوي (3 أسطر فقط بحد أقصى 320 حرفاً لأن الروابط الرسمية ستضاف أسفله تلقائياً) بلمسة يمنية حضرمية قريبة ومهنية وإملاء عربي سليم 100% يركز على ميزة اليوم والتجربة المجانية 30 يوماً بدون تكرار الروابط",
  "flow_prompt": "برومبت عربي كامل وجاهز للنسخ لأداة التصميم بالذكاء الاصطناعي (Flow) يبدأ بـ: صمّم إعلاناً احترافياً لتطبيق (أمان الديون) بالاعتماد على الصورة الأولى كمرجع للستايل العام والتوزيع والإضاءة فقط مع تجاهل نصوصها وإزالة أي أشخاص إن وجدوا، واستخدم صور واجهات التطبيق المرفقة وشعار الدرع المرفق، ويحدد الألوان والنصوص العربية وميزة اليوم ورابط debtaman.com بدون أي أشخاص أو أرواح."
}}

===HTML_IG===
اكتب هنا كود HTML واحد باستخدام Tailwind CSS فقط (داخل `<div class="w-full h-full ...">...</div>`) لمقاس إنستقرام **1080×1350** يحاكي فعلياً توزيع ومزاج الصورة الإلهامية!
قواعد صارمة جداً لجمال التصميم وعدم القص:
1. استخدم بالضبط هذه الرموز للصور: `{{{{LOGO}}}}` للشعار، و `{{{{SCREEN_1}}}}` داخل `<div class="iphone-frame"><img src="{{{{SCREEN_1}}}}" class="iphone-screen ..." /></div>` (يمكنك إضافة `{{{{SCREEN_2}}}}` كجوال ثانٍ مائل إذا الصورة الإلهامية فيها شاشتين، و `{{{{ELEMENT}}}}` بكلاس `floating-ui` كبطاقة طائرة!).
2. يمكنك استخدام أيقونات Lucide هكذا `<i data-lucide="shield-check" class="w-6 h-6"></i>` وأيقونات واتساب/أندرويد الرسمية من `https://cdn.simpleicons.org/whatsapp/25D366` أو `https://cdn.simpleicons.org/android/3DDC84`.
3. حافظ على هوامش داخلية مريحة (`p-12`) ولا تجعل أي نص أو عنصر يخرج خارج حدود 1080×1350!
4. اجعل الخط العربي ضخماً وجريئاً وواضحاً، وأبرز شعار واسم **أمان الديون** + دعوة واضحة **"جرّبه مجاناً 30 يوماً"** + **`debtaman.com`** (ممنوع ذكر Google Play أو App Store).
5. ممنوع أي صور خارجية من الإنترنت إلا أيقونات simpleicons.

===HTML_FB===
نفس روح وتصميم الإعلان الإبداعي أعلاه لكن موزّعاً أفقياً باحترافية لمقاس فيسبوك **1200×630** (`<div class="w-full h-full ...">...</div>`) بهوامش مريحة (`p-9`) وبدون أي قص للعناصر.

===HTML_WA===
نفس روح وتصميم الإعلان الإبداعي أعلاه لكن موزّعاً عمودياً فخماً لمقاس حالة واتساب **1080×1920** (`<div class="w-full h-full ...">...</div>`) بهوامش علوية وسفلية مريحة (`p-14`) ليظهر كتصميم ستوري/حالة احترافي كامل الشاشة.
"""

    raw_response = call_gemini(
        [types.Part.from_bytes(data=insp_bytes, mime_type="image/jpeg"), prompt],
        expect_json=False,
    )

    meta_raw = extract_section(raw_response, "===META_JSON===", ["===HTML_IG===", "===HTML_FB===", "===HTML_WA==="])
    meta = parse_json_safely(meta_raw)

    html_map = {
        "instagram": extract_section(raw_response, "===HTML_IG===", ["===HTML_FB===", "===HTML_WA==="]),
        "facebook": extract_section(raw_response, "===HTML_FB===", ["===HTML_WA==="]),
        "whatsapp": extract_section(raw_response, "===HTML_WA===", []),
    }

    ad_id = f"ad_{int(datetime.now(timezone.utc).timestamp())}"
    logo_path = resolve_asset_path("logo.png", "logo.png")
    screen1_path = resolve_asset_path(meta.get("selected_screen_1"), feature["default_screen"])
    screen2_path = resolve_asset_path(meta.get("selected_screen_2"), feature.get("second_screen"))
    element_path = resolve_asset_path(meta.get("selected_element"), feature.get("default_element")) if meta.get("selected_element") != "" else None

    logo_uri = image_to_data_uri(logo_path, auto_trim=False)
    screen1_uri = image_to_data_uri(screen1_path, auto_trim=False)
    screen2_uri = image_to_data_uri(screen2_path, auto_trim=False) if screen2_path else ""
    element_uri = image_to_data_uri(element_path, auto_trim=True) if element_path else ""

    generated_paths = render_all_formats(ad_id, html_map, meta, logo_uri, screen1_uri, screen2_uri, element_uri)

    insp_local_rel = f"generated/{ad_id}/inspiration.jpg"
    with open(os.path.join("docs", insp_local_rel), "wb") as f:
        f.write(insp_bytes)

    insp_caption = (
        f"💡 <b>الصورة الإلهامية</b>\n"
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
        "feature_id": feature["id"],
        "feature_name": feature["name"],
        "title": meta.get("headline", feature["name"]),
        "keyword": used_kw,
        "image_url": selected.get("image"),
        "inspiration_local": insp_local_rel,
        "source_url": selected.get("url") or selected.get("image"),
        "prompt": meta.get("flow_prompt", ""),
        "ad_copy": full_ad_copy,
        "generated": generated_paths,
    }
    history.insert(0, entry)
    save_json(HISTORY_FILE, history)
    print(f"Agency-grade Ad {ad_id} generated and sent successfully!")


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
  "storyboard": "خطوات ومشاهد الموشن جرافيك (المشهد 1، المشهد 2، المشهد 3...) باستخدام لقطات شاشة تطبيق أمان الديون فقط بدون أي أشخاص",
  "script": "السكريبت العربي الكامل (الهوك + التعليق الصوتي بلمسة يمنية حضرمية + النصوص على الشاشة + خاتمة التجربة المجانية 30 يوماً عبر debtaman.com)",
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
        "feature_id": feature["id"],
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
    app_profile, images_catalog, vid_kw = load_app_profile()
    history = load_json(HISTORY_FILE, [])

    if mode in ("image", "both"):
        run_image_job(app_profile, images_catalog, history)
    if mode in ("video", "both"):
        run_video_job(app_profile, vid_kw, history)


if __name__ == "__main__":
    main()

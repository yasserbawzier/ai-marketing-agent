import os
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

GEMINI_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-3-flash-preview",
    "gemini-2.5-flash",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
}

# دورة الـ 10 مميزات الحقيقية لتطبيق أمان الديون (لن تتكرر أي ميزة حتى تكتمل الدورة)
FEATURES = [
    {
        "id": 1,
        "name": "الفاتورة السريعة والتفصيلية بالأصناف",
        "desc": "أنشئ فاتورة سريعة بالمبلغ والملاحظة في ثانيتين، أو فاتورة تفصيلية بالمنتجات والكميات والأسعار مع حساب تلقائي للإجمالي.",
        "default_screen": "screens/invoice_detailed.png",
        "default_element": "elements/card_debt.png",
        "brand_icon": "android",
    },
    {
        "id": 2,
        "name": "إنهاء خلافات مشتريات الأبناء وإشعارات الواتساب",
        "desc": "سجّل الملاحظة مثل (شلها ابنه أحمد) وأرسل الفاتورة مباشرة لولي الأمر عبر الواتساب أو SMS لتنتهي الخلافات للأبد.",
        "default_screen": "screens/invoice_quick.png",
        "default_element": "elements/card_debt.png",
        "brand_icon": "whatsapp",
    },
    {
        "id": 3,
        "name": "تصنيف العملاء الذكي بـ 3 ألوان واضحة",
        "desc": "اعرف حالة كل عميل بنظرة واحدة: أحمر (عليه فلوس)، أزرق (له فلوس)، أخضر (مسدّد بالكامل) مع بحث وفلاتر فورية.",
        "default_screen": "screens/customers.png",
        "default_element": "elements/card_paid.png",
        "brand_icon": "android",
    },
    {
        "id": 4,
        "name": "سند القبض المالي المعتمد وتحديث الرصيد فوراً",
        "desc": "سجّل أي دفعة مستلمة وأصدر سند قبض معتمد وأرسله للعميل فوراً عبر الواتساب أو SMS مع خصم تلقائي من رصيده.",
        "default_screen": "screens/receipt_details.png",
        "default_element": "elements/card_paid.png",
        "brand_icon": "whatsapp",
    },
    {
        "id": 5,
        "name": "تحديد سقف الدين للعميل ومتابعة آخر سداد",
        "desc": "احمِ تجارتك بوضع سقف دين لكل عميل وتنبيه تلقائي عند تجاوزه، مع معرفة آخر تاريخ سداد والاتصال أو المراسلة بضغطة زر.",
        "default_screen": "screens/customer_details.png",
        "default_element": "elements/card_debt.png",
        "brand_icon": "whatsapp",
    },
    {
        "id": 6,
        "name": "كشف حساب PDF رسمي بباركود وإرساله بالواتساب",
        "desc": "صدّر كشف حساب PDF رسمي بشعار متجرك وأرسله للعميل على الواتساب بضغطة زر واحدة.",
        "default_screen": "screens/statement_ready.png",
        "default_element": "elements/card_credit.png",
        "brand_icon": "whatsapp",
    },
    {
        "id": 7,
        "name": "تقرير الديون الشامل والجرد الفوري بضغطة زر",
        "desc": "وداعاً للآلة الحاسبة والورقة والقلم؛ استخرج تقريراً شاملاً جاهزاً للطباعة بكل العملاء المدينين والإجمالي العام للديون فوراً.",
        "default_screen": "screens/debt_report_total.png",
        "default_element": "elements/card_debt.png",
        "brand_icon": "android",
    },
    {
        "id": 8,
        "name": "سجل الحركات الشامل ومتابعة الفواتير المسددة جزئياً",
        "desc": "راقب آلاف الفواتير وسندات القبض واعرف الفواتير غير المسددة والمسددة جزئياً بكل دقة ووضوح.",
        "default_screen": "screens/transactions.png",
        "default_element": "elements/card_debt.png",
        "brand_icon": "android",
    },
    {
        "id": 9,
        "name": "تخصيص قوالب رسائل الواتساب والـ SMS باسم متجرك",
        "desc": "عدّل نص رسائل الفواتير وسندات القبض كما تحب ليظهر اسم متجرك واسم العميل والمبلغ والتاريخ تلقائياً.",
        "default_screen": "screens/message_templates.png",
        "default_element": "elements/card_paid.png",
        "brand_icon": "whatsapp",
    },
    {
        "id": 10,
        "name": "المزامنة السحابية والنسخ الاحتياطي الآمن",
        "desc": "احفظ حسابات متجرك وبيانات عملائك على الإنترنت واسترجعها بأمان في أي وقت حتى لو ضاع أو تعطل جوالك.",
        "default_screen": "screens/cloud_backup.png",
        "default_element": "elements/card_credit.png",
        "brand_icon": "android",
    },
]

THEMES = {
    "dark_luxury_navy": {
        "bg": "radial-gradient(circle at 20% 20%, #0d3b66 0%, #062343 55%, #031326 100%)",
        "text": "#ffffff",
        "subtext": "#cbd5e1",
        "card_bg": "rgba(255, 255, 255, 0.08)",
        "card_border": "rgba(255, 255, 255, 0.16)",
        "badge_bg": "rgba(16, 185, 129, 0.18)",
        "badge_text": "#6ee7b7",
        "cta_bg": "linear-gradient(135deg, #10b981 0%, #059669 100%)",
        "cta_text": "#ffffff",
        "glow": "rgba(56, 189, 248, 0.25)",
    },
    "clean_corporate_light": {
        "bg": "linear-gradient(145deg, #f8fafc 0%, #eef2f7 60%, #e2e8f0 100%)",
        "text": "#062343",
        "subtext": "#334155",
        "card_bg": "#ffffff",
        "card_border": "rgba(6, 35, 67, 0.12)",
        "badge_bg": "#062343",
        "badge_text": "#ffffff",
        "cta_bg": "linear-gradient(135deg, #062343 0%, #0d3b66 100%)",
        "cta_text": "#ffffff",
        "glow": "rgba(6, 35, 67, 0.12)",
    },
    "emerald_trust_fintech": {
        "bg": "radial-gradient(circle at 80% 15%, #065f46 0%, #062343 60%, #041529 100%)",
        "text": "#ffffff",
        "subtext": "#d1fae5",
        "card_bg": "rgba(255, 255, 255, 0.09)",
        "card_border": "rgba(110, 231, 183, 0.25)",
        "badge_bg": "#ffffff",
        "badge_text": "#065f46",
        "cta_bg": "linear-gradient(135deg, #25D366 0%, #059669 100%)",
        "cta_text": "#ffffff",
        "glow": "rgba(37, 211, 102, 0.22)",
    },
    "crimson_alert_modern": {
        "bg": "radial-gradient(circle at 15% 85%, #7f1d1d 0%, #062343 58%, #031224 100%)",
        "text": "#ffffff",
        "subtext": "#e2e8f0",
        "card_bg": "rgba(255, 255, 255, 0.08)",
        "card_border": "rgba(248, 113, 113, 0.25)",
        "badge_bg": "rgba(220, 38, 38, 0.25)",
        "badge_text": "#fecaca",
        "cta_bg": "linear-gradient(135deg, #10b981 0%, #047857 100%)",
        "cta_text": "#ffffff",
        "glow": "rgba(239, 68, 68, 0.22)",
    },
}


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

    img_kw = [
        "fintech mobile app UI mockup poster design clean 3d",
        "modern corporate banking app social media ad graphic no people",
        "invoice accounting mobile app promo banner design minimal",
        "saas mobile app feature advertisement poster 3d smartphone",
    ]
    vid_kw = [
        "mobile app UI motion graphics promo video",
        "fintech app 3d smartphone commercial animation",
        "invoice accounting app explainer motion graphics video",
    ]

    for line in text.splitlines():
        if line.strip().startswith("IMAGE_KEYWORDS:"):
            parts = [x.strip() for x in line.split(":", 1)[1].split(",") if x.strip()]
            if parts:
                img_kw = parts
        elif line.strip().startswith("VIDEO_KEYWORDS:"):
            parts = [x.strip() for x in line.split(":", 1)[1].split(",") if x.strip()]
            if parts:
                vid_kw = parts

    images_catalog = ""
    if os.path.exists(IMAGES_LIST_FILE):
        with open(IMAGES_LIST_FILE, "r", encoding="utf-8") as f:
            images_catalog = f.read()

    return text, images_catalog, img_kw, vid_kw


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
    # آخر حل احتياطي: أول صورة موجودة في مجلد screens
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
        # قص تلقائي ذكي للهوامش البيضاء حول البطاقات المقتطعة مع إبقاء الظل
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


def build_poster_html(fmt, design, logo_uri, screen_uri, element_uri):
    theme_key = design.get("theme", "dark_luxury_navy")
    t = THEMES.get(theme_key, THEMES["dark_luxury_navy"])

    badge = html.escape(design.get("badge_text", "أمان الديون"))
    headline = html.escape(design.get("headline", "أدر دفتر ديونك باحترافية"))
    subheadline = html.escape(design.get("subheadline", "دقة وأمان في متابعة حسابات عملائك بضغطة زر"))
    cta = html.escape(design.get("cta_text", "جرّبه مجاناً 30 يوماً — debtaman.com"))
    pills = design.get("feature_pills", [])[:3]
    brand_icon = design.get("brand_icon", "whatsapp")

    brand_icon_html = ""
    if brand_icon == "whatsapp":
        brand_icon_html = '<img src="https://cdn.simpleicons.org/whatsapp/25D366" class="brand-svg" onerror="this.style.display=\'none\'">'
    elif brand_icon == "android":
        brand_icon_html = '<img src="https://cdn.simpleicons.org/android/3DDC84" class="brand-svg" onerror="this.style.display=\'none\'">'

    pills_html = ""
    for p in pills:
        ic = html.escape(p.get("icon", "check-circle"))
        tx = html.escape(p.get("text", ""))
        pills_html += f'''
        <div class="pill">
            <i data-lucide="{ic}" class="pill-icon"></i>
            <span>{tx}</span>
        </div>'''

    floating_html = ""
    if element_uri:
        floating_html = f'<img src="{element_uri}" class="floating-card" alt="UI Element">'

    if fmt == "facebook":
        w, h = 1200, 630
        body_cls = "fmt-fb"
    elif fmt == "whatsapp":
        w, h = 1080, 1920
        body_cls = "fmt-wa"
    else:
        w, h = 1080, 1350
        body_cls = "fmt-ig"

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@600;700;800;900&display=swap" rel="stylesheet">
<script src="https://unpkg.com/lucide@latest"></script>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: {w}px;
    height: {h}px;
    overflow: hidden;
    font-family: 'Cairo', sans-serif;
    background: {t['bg']};
    color: {t['text']};
    position: relative;
  }}
  .orb-1 {{
    position: absolute; width: 650px; height: 650px; border-radius: 50%;
    background: {t['glow']}; filter: blur(110px); top: -180px; left: -140px; z-index: 0;
  }}
  .orb-2 {{
    position: absolute; width: 550px; height: 550px; border-radius: 50%;
    background: {t['glow']}; filter: blur(110px); bottom: -180px; right: -120px; z-index: 0;
  }}
  .grid-overlay {{
    position: absolute; inset: 0; z-index: 0; opacity: 0.05;
    background-image: linear-gradient({t['text']} 1px, transparent 1px), linear-gradient(90deg, {t['text']} 1px, transparent 1px);
    background-size: 48px 48px;
  }}

  .wrap {{
    position: relative; z-index: 2; width: 100%; height: 100%;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  .header {{
    display: flex; align-items: center; justify-content: space-between;
  }}
  .brand {{
    display: flex; align-items: center; gap: 16px;
  }}
  .logo {{
    width: 72px; height: 72px; border-radius: 18px;
    box-shadow: 0 12px 30px rgba(0,0,0,0.35);
    border: 2px solid rgba(255,255,255,0.2);
  }}
  .brand-name {{ font-size: 32px; font-weight: 900; line-height: 1.1; }}
  .brand-tag {{ font-size: 16px; color: {t['subtext']}; font-weight: 600; }}

  .badge {{
    display: inline-flex; align-items: center; gap: 10px;
    background: {t['badge_bg']}; color: {t['badge_text']};
    padding: 10px 22px; border-radius: 999px;
    font-size: 20px; font-weight: 800;
    border: 1px solid {t['card_border']};
  }}
  .brand-svg {{ width: 26px; height: 26px; }}

  .headline {{ font-weight: 900; line-height: 1.25; }}
  .subheadline {{ color: {t['subtext']}; font-weight: 600; line-height: 1.5; }}

  .pills {{ display: flex; flex-wrap: wrap; gap: 12px; }}
  .pill {{
    display: inline-flex; align-items: center; gap: 10px;
    background: {t['card_bg']}; border: 1px solid {t['card_border']};
    padding: 10px 18px; border-radius: 14px; font-size: 20px; font-weight: 700;
    backdrop-filter: blur(10px);
  }}
  .pill-icon {{ width: 22px; height: 22px; color: #34d399; flex-shrink: 0; }}

  .phone-stage {{
    position: relative; display: flex; align-items: center; justify-content: center;
  }}
  .phone-frame {{
    background: #0b1220;
    border-radius: 42px;
    padding: 12px;
    box-shadow: 0 35px 80px rgba(0, 0, 0, 0.55), 0 0 0 2px rgba(255,255,255,0.18);
    position: relative;
  }}
  .phone-screen {{
    display: block; border-radius: 32px; object-fit: cover; object-position: top;
    background: #ffffff;
  }}
  .floating-card {{
    position: absolute;
    border-radius: 20px;
    box-shadow: 0 24px 55px rgba(0, 0, 0, 0.45), 0 0 0 2px rgba(255,255,255,0.25);
    transform: rotate(-3deg);
    z-index: 5;
  }}

  .footer {{
    display: flex; align-items: center; justify-content: space-between;
    background: {t['card_bg']}; border: 1px solid {t['card_border']};
    border-radius: 22px; padding: 18px 28px;
    backdrop-filter: blur(12px);
  }}
  .cta-btn {{
    background: {t['cta_bg']}; color: {t['cta_text']};
    padding: 14px 28px; border-radius: 16px;
    font-size: 22px; font-weight: 800;
    display: inline-flex; align-items: center; gap: 10px;
    box-shadow: 0 10px 25px rgba(0,0,0,0.25);
  }}
  .site-url {{
    font-size: 24px; font-weight: 900; letter-spacing: 0.5px; direction: ltr;
    display: flex; align-items: center; gap: 10px;
  }}

  /* === مقاس إنستقرام 1080x1350 === */
  .fmt-ig .wrap {{ padding: 48px 54px; gap: 22px; }}
  .fmt-ig .headline {{ font-size: 50px; margin-bottom: 10px; }}
  .fmt-ig .subheadline {{ font-size: 24px; }}
  .fmt-ig .phone-stage {{ flex: 1; margin: 10px 0; }}
  .fmt-ig .phone-screen {{ width: 390px; height: 615px; }}
  .fmt-ig .floating-card {{ width: 350px; left: 10px; bottom: 45px; }}

  /* === مقاس حالة واتساب 1080x1920 === */
  .fmt-wa .wrap {{ padding: 78px 60px; gap: 30px; }}
  .fmt-wa .logo {{ width: 86px; height: 86px; }}
  .fmt-wa .brand-name {{ font-size: 38px; }}
  .fmt-wa .headline {{ font-size: 62px; margin-bottom: 14px; text-align: center; }}
  .fmt-wa .subheadline {{ font-size: 28px; text-align: center; }}
  .fmt-wa .pills {{ justify-content: center; gap: 14px; }}
  .fmt-wa .pill {{ font-size: 23px; padding: 12px 22px; }}
  .fmt-wa .phone-stage {{ flex: 1; }}
  .fmt-wa .phone-screen {{ width: 470px; height: 840px; }}
  .fmt-wa .floating-card {{ width: 410px; left: -10px; bottom: 75px; }}
  .fmt-wa .footer {{ flex-direction: column; gap: 14px; padding: 24px; text-align: center; }}
  .fmt-wa .cta-btn {{ font-size: 26px; padding: 18px 38px; }}

  /* === مقاس منشور فيسبوك 1200x630 === */
  .fmt-fb .wrap {{
    flex-direction: row; padding: 40px 48px; gap: 36px; align-items: center;
  }}
  .fmt-fb .left-col {{
    flex: 1.25; display: flex; flex-direction: column; justify-content: space-between; height: 100%;
  }}
  .fmt-fb .right-col {{
    flex: 0.85; height: 100%; display: flex; align-items: center; justify-content: center;
  }}
  .fmt-fb .logo {{ width: 58px; height: 58px; border-radius: 14px; }}
  .fmt-fb .brand-name {{ font-size: 26px; }}
  .fmt-fb .badge {{ font-size: 16px; padding: 7px 16px; }}
  .fmt-fb .headline {{ font-size: 38px; margin: 8px 0 6px; }}
  .fmt-fb .subheadline {{ font-size: 19px; }}
  .fmt-fb .pill {{ font-size: 16px; padding: 7px 14px; }}
  .fmt-fb .phone-screen {{ width: 295px; height: 505px; }}
  .fmt-fb .floating-card {{ width: 250px; left: -24px; bottom: 26px; }}
  .fmt-fb .footer {{ padding: 12px 18px; border-radius: 16px; }}
  .fmt-fb .cta-btn {{ font-size: 17px; padding: 10px 18px; }}
  .fmt-fb .site-url {{ font-size: 19px; }}
</style>
</head>
<body class="{body_cls}">
  <div class="orb-1"></div>
  <div class="orb-2"></div>
  <div class="grid-overlay"></div>
  {"" if fmt != "facebook" else f'''
  <div class="wrap">
    <div class="left-col">
      <div class="header">
        <div class="brand">
          <img src="{logo_uri}" class="logo" alt="Logo">
          <div>
            <div class="brand-name">أمان الديون</div>
            <div class="brand-tag">دقة وأمان في متابعة حساباتكم</div>
          </div>
        </div>
        <div class="badge">{brand_icon_html}<span>{badge}</span></div>
      </div>
      <div>
        <h1 class="headline">{headline}</h1>
        <p class="subheadline">{subheadline}</p>
      </div>
      <div class="pills">{pills_html}</div>
      <div class="footer">
        <div class="cta-btn"><i data-lucide="download" style="width:20px;height:20px;"></i><span>{cta}</span></div>
        <div class="site-url"><i data-lucide="globe" style="width:20px;height:20px;color:#38bdf8;"></i>debtaman.com</div>
      </div>
    </div>
    <div class="right-col">
      <div class="phone-stage">
        <div class="phone-frame">
          <img src="{screen_uri}" class="phone-screen" alt="App Screen">
        </div>
        {floating_html}
      </div>
    </div>
  </div>
  '''}
  {"" if fmt == "facebook" else f'''
  <div class="wrap">
    <div class="header">
      <div class="brand">
        <img src="{logo_uri}" class="logo" alt="Logo">
        <div>
          <div class="brand-name">أمان الديون</div>
          <div class="brand-tag">دقة وأمان في متابعة حساباتكم</div>
        </div>
      </div>
      <div class="badge">{brand_icon_html}<span>{badge}</span></div>
    </div>
    <div>
      <h1 class="headline">{headline}</h1>
      <p class="subheadline">{subheadline}</p>
    </div>
    <div class="pills">{pills_html}</div>
    <div class="phone-stage">
      <div class="phone-frame">
        <img src="{screen_uri}" class="phone-screen" alt="App Screen">
      </div>
      {floating_html}
    </div>
    <div class="footer">
      <div class="cta-btn"><i data-lucide="download" style="width:24px;height:24px;"></i><span>{cta}</span></div>
      <div class="site-url"><i data-lucide="globe" style="width:24px;height:24px;color:#38bdf8;"></i>debtaman.com</div>
    </div>
  </div>
  '''}
<script>
  if (window.lucide) {{ lucide.createIcons(); }}
</script>
</body>
</html>"""


def render_all_formats(ad_id, design, logo_uri, screen_uri, element_uri):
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
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
            html_code = build_poster_html(fmt, design, logo_uri, screen_uri, element_uri)
            page.set_content(html_code, wait_until="networkidle")
            page.wait_for_timeout(700)
            out_path = os.path.join(out_dir, f"{fmt}.png")
            page.screenshot(path=out_path, type="png")
            page.close()
            paths[fmt] = f"generated/{ad_id}/{fmt}.png"
        browser.close()
    return paths


def send_telegram_photo(img_bytes, caption, reply_markup=None):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto"
    data = {
        "chat_id": TELEGRAM_CHAT_ID,
        "caption": caption[:1000],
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


def run_image_job(app_profile, images_catalog, keywords, history):
    feature, step_num, total_features = pick_next_feature()
    seen_urls = {item.get("image_url") for item in history}
    random.shuffle(keywords)

    selected = None
    insp_bytes = None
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
                    insp_bytes = data
                    used_kw = kw
                    break
            if selected:
                break
        except Exception as e:
            print(f"Image search error for '{kw}': {e}")

    if not selected or not insp_bytes:
        print("No new valid inspiration image found.")
        return

    prompt = f"""
أنت مدير إبداعي خبير في إعلانات تطبيقات الفنتك والشركات الكبرى.
معلومات التطبيق وشروطه الصارمة:
{app_profile}

ميزة اليوم التي يجب أن يركز عليها الإعلان بالكامل:
- اسم الميزة: {feature['name']}
- وصف الميزة: {feature['desc']}

قائمة صور التطبيق المتوفرة في مجلد assets:
{images_catalog}

انظر إلى الصورة الإلهامية المرفقة واستلهم منها الأجواء والأسلوب فقط (بدون أشخاص أو أرواح نهائياً)، ثم أعد لي JSON صالح 100% بهذه الحقول بالضبط:
{{
  "theme": "اختر واحداً فقط بناءً على مزاج الصورة الإلهامية: dark_luxury_navy أو clean_corporate_light أو emerald_trust_fintech أو crimson_alert_modern",
  "selected_screen": "اختر المسار الأدق لميزة اليوم من قائمة screens/... الموجودة أعلاه",
  "selected_element": "اختر مساراً واحداً من elements/... ليناسب ميزة اليوم أو اتركه فارغاً",
  "brand_icon": "whatsapp إذا الميزة تتعلق بالواتساب أو android لغير ذلك",
  "badge_text": "وسم عربي قصير جداً من 2 إلى 4 كلمات",
  "headline": "عنوان عربي رئيسي قوي جداً وجذاب من 4 إلى 7 كلمات يبرز ميزة اليوم",
  "subheadline": "سطر فرعي عربي واضح من 8 إلى 14 كلمة يشرح الفائدة للتاجر",
  "feature_pills": [
    {{"icon": "اسم أيقونة من lucide مثل shield-check أو file-text أو bell أو message-circle أو cloud أو zap", "text": "ميزة قصيرة جداً (2-4 كلمات)"}},
    {{"icon": "اسم أيقونة lucide ثانية", "text": "ميزة قصيرة ثانية (2-4 كلمات)"}},
    {{"icon": "اسم أيقونة lucide ثالثة", "text": "ميزة قصيرة ثالثة (2-4 كلمات)"}}
  ],
  "cta_text": "جرّبه مجاناً 30 يوماً — debtaman.com",
  "ad_copy": "نص إعلاني عربي جاهز للنشر في تيليجرام وفيسبوك وإنستقرام وواتساب (4 إلى 6 أسطر قصيرة بلمسة يمنية حضرمية قريبة ومهنية، يركز على ميزة اليوم ويختم بالتجربة المجانية 30 يوماً والرابط https://debtaman.com بدون ذكر جوجل بلاي)",
  "flow_prompt": "برومبت عربي كامل وجاهز للنسخ لأداة التصميم بالذكاء الاصطناعي (Flow) يبدأ بـ: صمّم إعلاناً احترافياً لتطبيق (أمان الديون) بالاعتماد على الصورة الأولى كمرجع للستايل العام والتوزيع والإضاءة فقط مع تجاهل نصوصها وإزالة أي أشخاص أو أيدي إن وجدت، واستخدم صور واجهات التطبيق المرفقة وشعار الدرع المرفق، ويحدد الألوان (#062343 والفضي والأخضر والأحمر) والنصوص العربية الواضحة وميزة اليوم ورابط debtaman.com، جرافيك عصري نظيف بدون أي أشخاص أو أرواح نهائياً."
}}
"""

    raw = call_gemini(
        [types.Part.from_bytes(data=insp_bytes, mime_type="image/jpeg"), prompt],
        expect_json=True,
    )
    design = parse_json_safely(raw)

    ad_id = f"ad_{int(datetime.now(timezone.utc).timestamp())}"
    logo_path = resolve_asset_path("logo.png", "logo.png")
    screen_path = resolve_asset_path(design.get("selected_screen"), feature["default_screen"])
    element_path = resolve_asset_path(design.get("selected_element"), feature.get("default_element")) if design.get("selected_element") != "" else None

    logo_uri = image_to_data_uri(logo_path, auto_trim=False)
    screen_uri = image_to_data_uri(screen_path, auto_trim=False)
    element_uri = image_to_data_uri(element_path, auto_trim=True) if element_path else ""

    generated_paths = render_all_formats(ad_id, design, logo_uri, screen_uri, element_uri)

    # حفظ الصورة الإلهامية محلياً في الأرشيف حتى لا تنكسر روابطها مستقبلاً في الداشبورد
    insp_local_rel = f"generated/{ad_id}/inspiration.jpg"
    with open(os.path.join("docs", insp_local_rel), "wb") as f:
        f.write(insp_bytes)

    # === 1. إرسال الصورة الإلهامية (رسالة 1 نظيفة ومختصرة) ===
    insp_caption = (
        f"💡 <b>الصورة الإلهامية</b>\n"
        f"🎯 ميزة اليوم ({step_num}/{total_features}): <b>{html.escape(feature['name'])}</b>"
    )
    send_telegram_photo(insp_bytes, insp_caption)

    # === 2. إرسال صورتنا المصممة + النص الإعلاني + الـ 4 أزرار التفاعلية ===
    main_img_path = os.path.join("docs", generated_paths["instagram"])
    with open(main_img_path, "rb") as f:
        main_img_bytes = f.read()

    ad_copy = design.get("ad_copy", "")
    our_caption = (
        f"✨ <b>تصميم أمان الديون الجاهز</b>\n\n"
        f"{html.escape(ad_copy)}"
    )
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
        "title": design.get("headline", feature["name"]),
        "keyword": used_kw,
        "image_url": selected.get("image"),
        "inspiration_local": insp_local_rel,
        "source_url": selected.get("url") or selected.get("image"),
        "prompt": design.get("flow_prompt", ""),
        "ad_copy": ad_copy,
        "generated": generated_paths,
    }
    history.insert(0, entry)
    save_json(HISTORY_FILE, history)
    print(f"Ad {ad_id} generated and sent successfully!")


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
  "ad_copy": "نص منشور قصير يرافق الفيديو عند نشره"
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
        "ad_copy": data.get("ad_copy", ""),
        "analysis": data.get("storyboard", ""),
        "generated": {},
    }
    history.insert(0, entry)
    save_json(HISTORY_FILE, history)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "image"
    app_profile, images_catalog, img_kw, vid_kw = load_app_profile()
    history = load_json(HISTORY_FILE, [])

    if mode in ("image", "both"):
        run_image_job(app_profile, images_catalog, img_kw, history)
    if mode in ("video", "both"):
        run_video_job(app_profile, vid_kw, history)


if __name__ == "__main__":
    main()

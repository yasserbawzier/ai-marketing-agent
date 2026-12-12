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

# استعلامات احترافية موجّهة لمنصات المصممين العالمية (Dribbble / Behance / Pinterest)
PRO_DESIGN_QUERIES = [
    "site:dribbble.com fintech mobile app UI presentation",
    "site:behance.net fintech mobile app design presentation",
    "site:dribbble.com banking wallet mobile app showcase",
    "site:behance.net invoice accounting mobile app UI design",
    "site:pinterest.com fintech mobile app poster ad design UI",
    "site:dribbble.com saas mobile app feature promo banner",
    "site:behance.net mobile app social media ad poster fintech",
]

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
        "badge_bg": "rgba(16, 185, 129, 0.20)",
        "badge_text": "#6ee7b7",
        "cta_bg": "linear-gradient(135deg, #10b981 0%, #059669 100%)",
        "cta_text": "#ffffff",
        "glow": "rgba(56, 189, 248, 0.24)",
        "accent": "#34d399",
    },
    "clean_corporate_light": {
        "bg": "linear-gradient(145deg, #f8fafc 0%, #eef2f7 60%, #e2e8f0 100%)",
        "text": "#062343",
        "subtext": "#334155",
        "card_bg": "#ffffff",
        "card_border": "rgba(6, 35, 67, 0.14)",
        "badge_bg": "#062343",
        "badge_text": "#ffffff",
        "cta_bg": "linear-gradient(135deg, #062343 0%, #0d3b66 100%)",
        "cta_text": "#ffffff",
        "glow": "rgba(6, 35, 67, 0.10)",
        "accent": "#059669",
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
        "accent": "#34d399",
    },
    "crimson_alert_modern": {
        "bg": "radial-gradient(circle at 15% 85%, #7f1d1d 0%, #062343 58%, #031224 100%)",
        "text": "#ffffff",
        "subtext": "#e2e8f0",
        "card_bg": "rgba(255, 255, 255, 0.08)",
        "card_border": "rgba(248, 113, 113, 0.25)",
        "badge_bg": "rgba(220, 38, 38, 0.28)",
        "badge_text": "#fecaca",
        "cta_bg": "linear-gradient(135deg, #10b981 0%, #047857 100%)",
        "cta_text": "#ffffff",
        "glow": "rgba(239, 68, 68, 0.22)",
        "accent": "#fca5a5",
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

    vid_kw = [
        "mobile app UI motion graphics promo video",
        "fintech app 3d smartphone commercial animation",
        "invoice accounting app explainer motion graphics video",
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
    state = load_json(STATE_FILE, {"used_features": [], "cycle": 1, "layout_idx": 0})
    used = state.get("used_features", [])
    remaining = [f for f in FEATURES if f["id"] not in used]
    if not remaining:
        used = []
        state["cycle"] = state.get("cycle", 1) + 1
        remaining = FEATURES

    chosen = remaining[0]
    used.append(chosen["id"])
    layouts = ["hero_center_3d", "before_after_compare", "metric_power_card", "floating_showcase", "spotlight_split"]
    layout_idx = state.get("layout_idx", 0) % len(layouts)
    chosen_layout = layouts[layout_idx]

    state["used_features"] = used
    state["last_feature_id"] = chosen["id"]
    state["total_features"] = len(FEATURES)
    state["layout_idx"] = (layout_idx + 1) % len(layouts)
    save_json(STATE_FILE, state)
    return chosen, chosen_layout, len(used), len(FEATURES)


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
        if r.status_code != 200 or len(r.content) < 15000:
            return None
        img = Image.open(io.BytesIO(r.content))
        if img.width < 400 or img.height < 300:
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


def is_valid_app_inspiration(img_bytes):
    """فلتر ذكي بـ Gemini لرفض أي صور كرتون أو قطط أو صور أشخاص عشوائية وقبول تصاميم التطبيقات الاحترافية فقط"""
    check_prompt = """
Inspect this image strictly. Return JSON: {"valid": true or false, "reason": "short reason"}.
Return valid=true ONLY IF this image is a professional mobile app UI showcase, SaaS/fintech advertisement poster, smartphone app mockup presentation, or corporate graphic ad design WITHOUT prominent cartoons, animals, memes, or random human portraits.
Return valid=false for cartoons (e.g. cats/characters), food photos, selfies, people photos, or unrelated images.
"""
    try:
        res = parse_json_safely(
            call_gemini([types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"), check_prompt], expect_json=True)
        )
        ok = bool(res.get("valid", False))
        print(f"Inspiration filter -> valid={ok} ({res.get('reason', '')})")
        return ok
    except Exception as e:
        print(f"Filter check error: {e}")
        return True


def find_pro_inspiration(seen_urls):
    queries = PRO_DESIGN_QUERIES.copy()
    random.shuffle(queries)
    ddgs = DDGS(timeout=15)
    checked = 0

    for kw in queries:
        try:
            print(f"Searching pro designs: {kw}")
            results = ddgs.images(query=kw, max_results=20)
            random.shuffle(results)
            for item in results:
                img_url = item.get("image")
                if not img_url or img_url in seen_urls:
                    continue
                data = download_valid_image(img_url)
                if not data:
                    continue
                checked += 1
                if is_valid_app_inspiration(data):
                    return item, data, kw
                if checked >= 8:
                    return item, data, kw
        except Exception as e:
            print(f"Search error for '{kw}': {e}")
    return None, None, ""


def build_poster_html(fmt, layout_variant, design, logo_uri, screen_uri, element_uri):
    theme_key = design.get("theme", "dark_luxury_navy")
    t = THEMES.get(theme_key, THEMES["dark_luxury_navy"])

    badge = html.escape(design.get("badge_text", "أمان الديون"))
    headline = html.escape(design.get("headline", "أدر دفتر ديونك باحترافية"))
    subheadline = html.escape(design.get("subheadline", "دقة وأمان في متابعة حسابات عملائك بضغطة زر"))
    cta = html.escape(design.get("cta_text", "جرّبه مجاناً 30 يوماً — debtaman.com"))
    metric_num = html.escape(design.get("metric_number", "30 يوماً"))
    metric_lbl = html.escape(design.get("metric_label", "تجربة مجانية كاملة"))
    before_txt = html.escape(design.get("before_text", "دفتر ورقي وأخطاء حسابية وخلافات مع العملاء"))
    after_txt = html.escape(design.get("after_text", "حساب تلقائي دقيق وإشعارات فورية عبر الواتساب"))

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
        pills_html += f'<div class="pill"><i data-lucide="{ic}" class="pill-icon"></i><span>{tx}</span></div>'

    floating_html = f'<img src="{element_uri}" class="floating-card" alt="UI Card">' if element_uri else ""

    # عنصر إضافي حسب التخطيط المختار من بين الـ 5 قوالب الإبداعية
    extra_block = f'<div class="pills">{pills_html}</div>'
    phone_cls = "phone-frame"
    if layout_variant == "hero_center_3d":
        phone_cls = "phone-frame phone-3d"
    elif layout_variant == "before_after_compare":
        extra_block = f"""
        <div class="compare-grid">
          <div class="cmp-box cmp-bad"><i data-lucide="x-circle" class="cmp-ic-bad"></i><div><div class="cmp-lbl">الطريقة القديمة</div><div class="cmp-txt">{before_txt}</div></div></div>
          <div class="cmp-box cmp-good"><i data-lucide="check-circle-2" class="cmp-ic-good"></i><div><div class="cmp-lbl">مع أمان الديون</div><div class="cmp-txt">{after_txt}</div></div></div>
        </div>"""
    elif layout_variant == "metric_power_card":
        extra_block = f"""
        <div class="metric-row">
          <div class="metric-box"><div class="metric-num">{metric_num}</div><div class="metric-lbl">{metric_lbl}</div></div>
          <div class="pills" style="flex:1;">{pills_html}</div>
        </div>"""
    elif layout_variant == "floating_showcase":
        phone_cls = "phone-frame phone-tilt"
        floating_html += f'<div class="trust-chip"><i data-lucide="shield-check" style="width:22px;height:22px;color:#34d399;"></i><span>{metric_num} • {metric_lbl}</span></div>'
    elif layout_variant == "spotlight_split":
        phone_cls = "phone-frame phone-spotlight"

    if fmt == "facebook":
        w, h, body_cls = 1200, 630, "fmt-fb"
    elif fmt == "whatsapp":
        w, h, body_cls = 1080, 1920, "fmt-wa"
    else:
        w, h, body_cls = 1080, 1350, "fmt-ig"

    template = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@600;700;800;900&display=swap" rel="stylesheet">
<script src="https://unpkg.com/lucide@latest"></script>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: __W__px;
    height: __H__px;
    margin: 0;
    padding: 0;
    overflow: hidden;
    position: relative;
    font-family: 'Cairo', sans-serif;
    background: __BG__;
    color: __TEXT__;
  }
  .bg-canvas {
    position: absolute; inset: 0; width: 100%; height: 100%;
    overflow: hidden; pointer-events: none; z-index: 0;
  }
  .orb-1 {
    position: absolute; width: 520px; height: 520px; border-radius: 50%;
    background: __GLOW__; filter: blur(95px); top: -120px; left: -80px;
  }
  .orb-2 {
    position: absolute; width: 480px; height: 480px; border-radius: 50%;
    background: __GLOW__; filter: blur(95px); bottom: -120px; right: -80px;
  }
  .grid-overlay {
    position: absolute; inset: 0; opacity: 0.05;
    background-image: linear-gradient(__TEXT__ 1px, transparent 1px), linear-gradient(90deg, __TEXT__ 1px, transparent 1px);
    background-size: 46px 46px;
  }

  .wrap {
    position: relative; z-index: 2; width: 100%; height: 100%;
    display: flex; flex-direction: column; justify-content: space-between;
  }
  .header { display: flex; align-items: center; justify-content: space-between; gap: 16px; }
  .brand { display: flex; align-items: center; gap: 16px; }
  .logo {
    width: 72px; height: 72px; border-radius: 18px; flex-shrink: 0;
    box-shadow: 0 12px 30px rgba(0,0,0,0.35);
    border: 2px solid rgba(255,255,255,0.22);
  }
  .brand-name { font-size: 32px; font-weight: 900; line-height: 1.1; }
  .brand-tag { font-size: 16px; color: __SUBTEXT__; font-weight: 600; }

  .badge {
    display: inline-flex; align-items: center; gap: 10px; flex-shrink: 0;
    background: __BADGE_BG__; color: __BADGE_TEXT__;
    padding: 10px 22px; border-radius: 999px;
    font-size: 19px; font-weight: 800; border: 1px solid __CARD_BORDER__;
  }
  .brand-svg { width: 24px; height: 24px; }

  .headline { font-weight: 900; line-height: 1.24; }
  .subheadline { color: __SUBTEXT__; font-weight: 600; line-height: 1.48; }

  .pills { display: flex; flex-wrap: wrap; gap: 10px; }
  .pill {
    display: inline-flex; align-items: center; gap: 9px;
    background: __CARD_BG__; border: 1px solid __CARD_BORDER__;
    padding: 9px 16px; border-radius: 14px; font-size: 18px; font-weight: 700;
  }
  .pill-icon { width: 20px; height: 20px; color: __ACCENT__; flex-shrink: 0; }

  .compare-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
  .cmp-box {
    display: flex; align-items: flex-start; gap: 10px;
    padding: 12px 16px; border-radius: 16px; border: 1px solid __CARD_BORDER__;
  }
  .cmp-bad { background: rgba(220, 38, 38, 0.16); border-color: rgba(248, 113, 113, 0.35); }
  .cmp-good { background: rgba(16, 185, 129, 0.16); border-color: rgba(52, 211, 153, 0.40); }
  .cmp-ic-bad { width: 24px; height: 24px; color: #f87171; flex-shrink: 0; margin-top: 2px; }
  .cmp-ic-good { width: 24px; height: 24px; color: #34d399; flex-shrink: 0; margin-top: 2px; }
  .cmp-lbl { font-size: 14px; font-weight: 800; opacity: 0.85; }
  .cmp-txt { font-size: 16px; font-weight: 700; line-height: 1.35; }

  .metric-row { display: flex; align-items: center; gap: 16px; }
  .metric-box {
    background: __CTA_BG__; color: #fff; padding: 12px 22px; border-radius: 18px;
    text-align: center; min-width: 170px; box-shadow: 0 12px 28px rgba(0,0,0,0.28);
  }
  .metric-num { font-size: 30px; font-weight: 900; line-height: 1.1; }
  .metric-lbl { font-size: 14px; font-weight: 700; opacity: 0.95; }

  .phone-stage {
    position: relative; display: flex; align-items: center; justify-content: center;
    perspective: 1200px;
  }
  .phone-frame {
    background: #0b1220; border-radius: 40px; padding: 11px;
    box-shadow: 0 32px 70px rgba(0, 0, 0, 0.52), 0 0 0 2px rgba(255,255,255,0.20);
    position: relative;
  }
  .phone-3d { transform: rotateY(-8deg) rotateX(3deg); }
  .phone-tilt { transform: rotate(2.5deg); }
  .phone-spotlight { box-shadow: 0 0 0 12px rgba(255,255,255,0.06), 0 32px 70px rgba(0,0,0,0.55); }
  .phone-screen {
    display: block; border-radius: 30px; object-fit: cover; object-position: top; background: #ffffff;
  }
  .floating-card {
    position: absolute; border-radius: 18px;
    box-shadow: 0 22px 50px rgba(0, 0, 0, 0.48), 0 0 0 2px rgba(255,255,255,0.25);
    transform: rotate(-3deg); z-index: 5;
  }
  .trust-chip {
    position: absolute; right: 24px; top: 36px; z-index: 6;
    display: inline-flex; align-items: center; gap: 10px;
    background: rgba(6, 35, 67, 0.92); color: #ffffff;
    border: 1px solid rgba(52, 211, 153, 0.45);
    padding: 10px 18px; border-radius: 16px; font-size: 18px; font-weight: 800;
    box-shadow: 0 14px 32px rgba(0,0,0,0.4);
  }

  .footer {
    display: flex; align-items: center; justify-content: space-between; gap: 16px;
    background: __CARD_BG__; border: 1px solid __CARD_BORDER__;
    border-radius: 22px; padding: 16px 24px;
  }
  .cta-btn {
    background: __CTA_BG__; color: __CTA_TEXT__;
    padding: 13px 26px; border-radius: 15px;
    font-size: 21px; font-weight: 800;
    display: inline-flex; align-items: center; gap: 10px;
    box-shadow: 0 10px 24px rgba(0,0,0,0.25);
  }
  .site-url {
    font-size: 23px; font-weight: 900; letter-spacing: 0.4px; direction: ltr;
    display: flex; align-items: center; gap: 10px;
  }

  /* === إنستقرام 1080x1350 === */
  .fmt-ig .wrap { padding: 46px 52px; gap: 20px; }
  .fmt-ig .headline { font-size: 46px; margin-bottom: 8px; }
  .fmt-ig .subheadline { font-size: 22px; }
  .fmt-ig .phone-stage { flex: 1; }
  .fmt-ig .phone-screen { width: 375px; height: 590px; }
  .fmt-ig .floating-card { width: 325px; left: 24px; bottom: 32px; }

  /* === حالة واتساب 1080x1920 === */
  .fmt-wa .wrap { padding: 74px 56px; gap: 26px; }
  .fmt-wa .logo { width: 84px; height: 84px; }
  .fmt-wa .brand-name { font-size: 36px; }
  .fmt-wa .headline { font-size: 56px; margin-bottom: 12px; text-align: center; }
  .fmt-wa .subheadline { font-size: 26px; text-align: center; }
  .fmt-wa .pills { justify-content: center; gap: 12px; }
  .fmt-wa .pill { font-size: 21px; padding: 11px 20px; }
  .fmt-wa .phone-stage { flex: 1; }
  .fmt-wa .phone-screen { width: 455px; height: 810px; }
  .fmt-wa .floating-card { width: 380px; left: 20px; bottom: 60px; }
  .fmt-wa .footer { flex-direction: column; gap: 12px; padding: 22px; text-align: center; }
  .fmt-wa .cta-btn { font-size: 25px; padding: 16px 34px; }

  /* === منشور فيسبوك 1200x630 === */
  .fmt-fb .wrap { flex-direction: row; padding: 36px 44px; gap: 32px; align-items: center; }
  .fmt-fb .left-col { flex: 1.25; display: flex; flex-direction: column; justify-content: space-between; height: 100%; }
  .fmt-fb .right-col { flex: 0.85; height: 100%; display: flex; align-items: center; justify-content: center; }
  .fmt-fb .logo { width: 56px; height: 56px; border-radius: 14px; }
  .fmt-fb .brand-name { font-size: 25px; }
  .fmt-fb .badge { font-size: 15px; padding: 7px 14px; }
  .fmt-fb .headline { font-size: 35px; margin: 6px 0; }
  .fmt-fb .subheadline { font-size: 18px; }
  .fmt-fb .pill { font-size: 15px; padding: 7px 12px; }
  .fmt-fb .cmp-txt { font-size: 14px; }
  .fmt-fb .metric-num { font-size: 24px; }
  .fmt-fb .phone-screen { width: 285px; height: 495px; }
  .fmt-fb .floating-card { width: 225px; left: 0px; bottom: 20px; }
  .fmt-fb .trust-chip { display: none; }
  .fmt-fb .footer { padding: 12px 16px; border-radius: 16px; }
  .fmt-fb .cta-btn { font-size: 16px; padding: 10px 16px; }
  .fmt-fb .site-url { font-size: 18px; }
</style>
</head>
<body class="__BODY_CLS__">
  <div class="bg-canvas">
    <div class="orb-1"></div>
    <div class="orb-2"></div>
    <div class="grid-overlay"></div>
  </div>
  __CONTENT__
<script>
  if (window.lucide) { lucide.createIcons(); }
</script>
</body>
</html>"""

    header_block = f"""
    <div class="header">
      <div class="brand">
        <img src="{logo_uri}" class="logo" alt="Logo">
        <div>
          <div class="brand-name">أمان الديون</div>
          <div class="brand-tag">دقة وأمان في متابعة حساباتكم</div>
        </div>
      </div>
      <div class="badge">{brand_icon_html}<span>{badge}</span></div>
    </div>"""

    text_block = f"""
    <div>
      <h1 class="headline">{headline}</h1>
      <p class="subheadline">{subheadline}</p>
    </div>"""

    phone_block = f"""
    <div class="phone-stage">
      <div class="{phone_cls}">
        <img src="{screen_uri}" class="phone-screen" alt="App Screen">
      </div>
      {floating_html}
    </div>"""

    footer_block = f"""
    <div class="footer">
      <div class="cta-btn"><i data-lucide="download" style="width:22px;height:22px;"></i><span>{cta}</span></div>
      <div class="site-url"><i data-lucide="globe" style="width:22px;height:22px;color:#38bdf8;"></i>debtaman.com</div>
    </div>"""

    if fmt == "facebook":
        content = f"""
        <div class="wrap">
          <div class="left-col">
            {header_block}
            {text_block}
            {extra_block}
            {footer_block}
          </div>
          <div class="right-col">{phone_block}</div>
        </div>"""
    else:
        content = f"""
        <div class="wrap">
          {header_block}
          {text_block}
          {extra_block}
          {phone_block}
          {footer_block}
        </div>"""

    replacements = {
        "__W__": str(w),
        "__H__": str(h),
        "__BG__": t["bg"],
        "__TEXT__": t["text"],
        "__SUBTEXT__": t["subtext"],
        "__CARD_BG__": t["card_bg"],
        "__CARD_BORDER__": t["card_border"],
        "__BADGE_BG__": t["badge_bg"],
        "__BADGE_TEXT__": t["badge_text"],
        "__CTA_BG__": t["cta_bg"],
        "__CTA_TEXT__": t["cta_text"],
        "__GLOW__": t["glow"],
        "__ACCENT__": t["accent"],
        "__BODY_CLS__": body_cls,
        "__CONTENT__": content,
    }
    for k, v in replacements.items():
        template = template.replace(k, v)
    return template


def render_all_formats(ad_id, layout_variant, design, logo_uri, screen_uri, element_uri):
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
            html_code = build_poster_html(fmt, layout_variant, design, logo_uri, screen_uri, element_uri)
            page.set_content(html_code, wait_until="networkidle")
            page.wait_for_timeout(700)
            out_path = os.path.join(out_dir, f"{fmt}.png")
            page.screenshot(path=out_path, type="png", clip={"x": 0, "y": 0, "width": w, "height": h})
            page.close()
            paths[fmt] = f"generated/{ad_id}/{fmt}.png"
        browser.close()
    return paths


def build_telegram_caption(short_copy):
    header = "✨ <b>تصميم أمان الديون الجاهز</b>\n\n"
    footer_escaped = "\n\n" + html.escape(AD_FOOTER)
    # نضمن بقاء كل الروابط ورقم الواتساب كاملة داخل حد تيليجرام (1024 حرف)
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
    feature, layout_variant, step_num, total_features = pick_next_feature()
    seen_urls = {item.get("image_url") for item in history}

    selected, insp_bytes, used_kw = find_pro_inspiration(seen_urls)
    if not selected or not insp_bytes:
        print("No valid inspiration image found.")
        return

    prompt = f"""
أنت مدير إبداعي خبير في إعلانات تطبيقات الفنتك والشركات الكبرى، وتتقن الإملاء العربي الصحيح 100%.
معلومات التطبيق وشروطه الصارمة:
{app_profile}

ميزة اليوم التي يجب أن يركز عليها الإعلان بالكامل:
- اسم الميزة: {feature['name']}
- وصف الميزة: {feature['desc']}

قائمة صور التطبيق المتوفرة في مجلد assets:
{images_catalog}

انظر إلى الصورة الإلهامية المرفقة واستلهم منها الأجواء اللونية فقط (بدون أشخاص أو أرواح نهائياً)، ثم أعد لي JSON صالح 100% بهذه الحقول بالضبط:
{{
  "theme": "اختر واحداً فقط بناءً على مزاج الصورة الإلهامية: dark_luxury_navy أو clean_corporate_light أو emerald_trust_fintech أو crimson_alert_modern",
  "selected_screen": "اختر المسار الأدق لميزة اليوم من قائمة screens/... الموجودة أعلاه",
  "selected_element": "اختر مساراً واحداً من elements/... ليناسب ميزة اليوم أو اتركه فارغاً",
  "brand_icon": "whatsapp إذا الميزة تتعلق بالواتساب أو android لغير ذلك",
  "badge_text": "وسم عربي قصير جداً من 2 إلى 4 كلمات",
  "headline": "عنوان عربي رئيسي قوي جداً وجذاب من 4 إلى 7 كلمات يبرز ميزة اليوم بدون أخطاء إملائية",
  "subheadline": "سطر فرعي عربي واضح من 8 إلى 14 كلمة يشرح الفائدة للتاجر",
  "metric_number": "رقم أو قيمة قوية قصيرة مثل (30 يوماً) أو (ثانيتين) أو (0 أخطاء)",
  "metric_label": "وصف قصير جداً للقيمة من 2-3 كلمات",
  "before_text": "معاناة التاجر بالدفتر الورقي في 6 كلمات كحد أقصى",
  "after_text": "الحل مع أمان الديون في 6 كلمات كحد أقصى",
  "feature_pills": [
    {{"icon": "shield-check أو file-text أو bell أو message-circle أو cloud أو zap", "text": "ميزة قصيرة (2-4 كلمات)"}},
    {{"icon": "أيقونة lucide ثانية", "text": "ميزة قصيرة ثانية (2-4 كلمات)"}},
    {{"icon": "أيقونة lucide ثالثة", "text": "ميزة قصيرة ثالثة (2-4 كلمات)"}}
  ],
  "cta_text": "جرّبه مجاناً 30 يوماً — debtaman.com",
  "ad_copy": "نص إعلاني عربي قصير وقوي جداً (3 أسطر فقط، بحد أقصى 320 حرفاً لأن الروابط الرسمية ستُضاف تلقائياً أسفله!) بلمسة يمنية حضرمية قريبة ومهنية وإملاء عربي سليم 100% يركز على ميزة اليوم ويذكر التجربة المجانية 30 يوماً بدون تكرار الروابط",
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

    generated_paths = render_all_formats(ad_id, layout_variant, design, logo_uri, screen_uri, element_uri)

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

    short_copy = design.get("ad_copy", "").strip()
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
        "layout": layout_variant,
        "title": design.get("headline", feature["name"]),
        "keyword": used_kw,
        "image_url": selected.get("image"),
        "inspiration_local": insp_local_rel,
        "source_url": selected.get("url") or selected.get("image"),
        "prompt": design.get("flow_prompt", ""),
        "ad_copy": full_ad_copy,
        "generated": generated_paths,
    }
    history.insert(0, entry)
    save_json(HISTORY_FILE, history)
    print(f"Ad {ad_id} ({layout_variant}) generated and sent successfully!")


def run_video_job(app_profile, keywords, history):
    feature, _, step_num, total_features = pick_next_feature()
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

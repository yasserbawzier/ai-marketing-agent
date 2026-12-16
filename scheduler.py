import os
import json
import html
from datetime import datetime, timezone, timedelta
import requests

TELEGRAM_TOKEN = (
    os.environ.get("PUBLISH_TELEGRAM_BOT_TOKEN", "").strip()
    or os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
)
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
QUEUE_FILE = "docs/publish_queue.json"
YEMEN_TZ = timezone(timedelta(hours=3))


def load_queue():
    if not os.path.exists(QUEUE_FILE):
        return []
    try:
        with open(QUEUE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def save_queue(items):
    with open(QUEUE_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


def send_telegram_photo(img_path, caption):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print("Missing Telegram credentials")
        return False
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto"
    with open(img_path, "rb") as f:
        resp = requests.post(
            url,
            data={"chat_id": TELEGRAM_CHAT_ID, "caption": caption[:1020], "parse_mode": "HTML"},
            files={"photo": f},
            timeout=35,
        )
    if not resp.ok:
        print("Telegram sendPhoto error:", resp.text)
    return resp.ok


def send_telegram_message(text):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        return False
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    ok = True
    for chunk in [text[i : i + 3900] for i in range(0, len(text), 3900)]:
        r = requests.post(
            url,
            data={"chat_id": TELEGRAM_CHAT_ID, "text": chunk, "parse_mode": "HTML"},
            timeout=20,
        )
        ok = ok and r.ok
    return ok


def main():
    queue = load_queue()
    if not queue:
        print("Publish queue is empty.")
        return

    now_ye = datetime.now(YEMEN_TZ)
    changed = False

    for item in queue:
        if item.get("status") == "sent":
            continue

        sched_str = item.get("scheduled_at", "").strip()
        if not sched_str:
            continue

        try:
            sched_dt = datetime.strptime(sched_str, "%Y-%m-%dT%H:%M").replace(tzinfo=YEMEN_TZ)
        except ValueError:
            print(f"Invalid scheduled_at format for {item.get('id')}: {sched_str}")
            continue

        if sched_dt <= now_ye:
            platforms = ", ".join(item.get("platforms", [])) or "غير محددة"
            title = item.get("title", "منشور مجدول")
            ad_copy = item.get("ad_copy", "").strip()
            img_rel = item.get("image_path", "").strip()
            img_full = os.path.join("docs", img_rel) if img_rel else ""

            header = (
                f"🚀 <b>حان موعد النشر المجدول!</b>\n"
                f"📌 <b>العنوان:</b> {html.escape(title)}\n"
                f"📱 <b>المنصات:</b> {html.escape(platforms)}\n"
                f"⏰ <b>الموعد:</b> {html.escape(sched_str.replace('T', ' '))} (توقيت اليمن)"
            )

            sent_ok = False
            if img_full and os.path.exists(img_full):
                sent_ok = send_telegram_photo(img_full, header)
            else:
                sent_ok = send_telegram_message(header)

            if ad_copy:
                copy_msg = f"📢 <b>النص الإعلاني الجاهز للنسخ:</b>\n<pre>{html.escape(ad_copy)}</pre>"
                send_telegram_message(copy_msg)

            if sent_ok:
                item["status"] = "sent"
                item["sent_at"] = now_ye.strftime("%Y-%m-%d %H:%M")
                changed = True
                print(f"Sent scheduled post: {item.get('id')}")

    if changed:
        save_queue(queue)
        print("Updated publish_queue.json")
    else:
        print("No posts due at this time.")


if __name__ == "__main__":
    main()

import os
from datetime import datetime, time
from zoneinfo import ZoneInfo
import requests

RAW_URLS = os.environ["WOLT_URL"]
BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

BAKU_TZ = ZoneInfo("Asia/Baku")
WORK_START = time(8, 30)
WORK_END = time(23, 59)

CLOSED_KEYWORDS = [
    "Temporarily offline",
    "Closed",
    "Закрыто",
    "Временно недоступно",
    "Bağlıdır",
    "Müvəqqəti bağlıdır",
]

def parse_urls(raw: str) -> list[str]:
    parts = raw.replace(",", "\n").splitlines()
    return [u.strip() for u in parts if u.strip()]

def get_store_name(url: str) -> str:
    lower = url.lower()
    if "medinacharms" in lower:
        return "Medina Charms"
    if "100" in lower or "xirdavat" in lower or "meloch" in lower:
        return "100 мелочей"
    return url.rstrip("/").split("/")[-1]

def is_working_hours_baku() -> bool:
    now_time = datetime.now(BAKU_TZ).time()
    return WORK_START <= now_time <= WORK_END

def send_telegram(text: str):
    api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    requests.post(
        api_url,
        data={"chat_id": CHAT_ID, "text": text},
        timeout=15,
    )

def main():
    if not is_working_hours_baku():
        print("Вне рабочих часов по Баку (08:30-24:00), проверка пропущена.")
        return

    urls = parse_urls(RAW_URLS)
    headers = {"User-Agent": "Mozilla/5.0"}

    for url in urls:
        try:
            r = requests.get(url, headers=headers, timeout=20)
            r.raise_for_status()
            page_text = r.text

            if any(word.lower() in page_text.lower() for word in CLOSED_KEYWORDS):
                name = get_store_name(url)
                send_telegram(
                    f"⚠️ Wolt: магазин «{name}» отображается как закрытый или не в сети.\n{url}"
                )
            else:
                print(f"OK: {url}")
        except Exception as e:
            print(f"Ошибка при проверке {url}: {e}")

if __name__ == "__main__":
    main()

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

def parse_urls(raw: str) -> list[str]:
    parts = raw.replace(",", "\n").splitlines()
    return [u.strip() for u in parts if u.strip()]

def get_store_name(url: str) -> str:
    lower = url.lower()
    if "medinacharms" in lower:
        return "Medina Charms"
    if "aura-1001-xrdavat" in lower or "aura" in lower:
        return "Aura Home"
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

def check_venue_online(slug: str) -> bool | None:
    """Проверяет реальный статус online через API Wolt."""
    api_url = f"https://restaurant-api.wolt.com/v3/venues/slug/{slug}"
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(api_url, headers=headers, timeout=20)
    r.raise_for_status()
    data = r.json()

    results = data.get("results")
    if isinstance(results, list) and results:
        return results[0].get("online")
    if isinstance(data, dict) and "online" in data:
        return data.get("online")
    return None

def main():
    if not is_working_hours_baku():
        print("Вне рабочих часов по Баку (08:30-24:00), проверка пропущена.")
        return

    urls = parse_urls(RAW_URLS)

    for url in urls:
        slug = url.rstrip("/").split("/")[-1]
        name = get_store_name(url)
        try:
            is_online = check_venue_online(slug)
            print(f"{name} ({slug}): online = {is_online}")

            if is_online is False:
                send_telegram(
                    f"⚠️ Wolt: магазин «{name}» сейчас НЕ В СЕТИ."
                )
            elif is_online is None:
                print(f"Не удалось определить поле online для {slug}")
        except Exception as e:
            print(f"Ошибка при проверке {url}: {e}")

if __name__ == "__main__":
    main()

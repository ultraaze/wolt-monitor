import os
from datetime import datetime, time
from zoneinfo import ZoneInfo
import requests
from playwright.sync_api import sync_playwright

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

def check_page_status(page, url: str) -> str:
    page.goto(url, wait_until="domcontentloaded", timeout=30000)
    # Ждём 4 секунды, чтобы интерфейс Wolt точно прогрузился
    page.wait_for_timeout(4000)
    # Читаем только ВИДИМЫЙ пользователю текст страницы
    visible_text = page.locator("body").inner_text().lower()

    if "оффлайн" in visible_text or "offline" in visible_text:
        return "offline"
    if "открыто до" in visible_text or "open until" in visible_text:
        return "online"
    return "unknown"

def main():
    if not is_working_hours_baku():
        print("Вне рабочих часов по Баку (08:30-24:00), проверка пропущена.")
        return

    urls = parse_urls(RAW_URLS)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(locale="ru-RU")
        page = context.new_page()

        for url in urls:
            name = get_store_name(url)
            try:
                status = check_page_status(page, url)
                print(f"{name}: status = {status}")

                if status == "offline":
                    send_telegram(f"⚠️ Wolt: магазин «{name}» сейчас НЕ В СЕТИ.")
            except Exception as e:
                print(f"Ошибка при проверке {name}: {e}")

        browser.close()

if __name__ == "__main__":
    main()

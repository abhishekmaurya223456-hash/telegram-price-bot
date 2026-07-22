"""
bot.py
------
Main bot loop:
1. Sab products ki price parallel (fast) check karta hai
2. Agar price drop ho (threshold se zyada) -> group mein alert bhejta hai
   aur us message ka ID save kar leta hai
3. Agar price wapas badh kar us level pe (ya usse upar) pahunch jaaye jispe
   alert bheja tha -> wo purana alert message group se DELETE kar deta hai
"""

import asyncio
import json
import os
import logging
from datetime import datetime

import aiohttp

from config import (
    TELEGRAM_BOT_TOKEN,
    TELEGRAM_CHAT_ID,
    CHECK_INTERVAL_SECONDS,
    MAX_CONCURRENT_REQUESTS,
    MIN_DROP_PERCENT,
    PRODUCTS,
    DB_FILE,
)
from scraper import get_all_prices

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("price-bot")

TELEGRAM_API = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"


# ---------------- STORAGE ----------------
def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r") as f:
            return json.load(f)
    return {}


def save_db(db):
    with open(DB_FILE, "w") as f:
        json.dump(db, f, indent=2)


# ---------------- TELEGRAM ----------------
async def send_message(session: aiohttp.ClientSession, text: str):
    """Message bhejta hai aur uska message_id return karta hai (delete ke liye zaroori)."""
    url = f"{TELEGRAM_API}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }
    try:
        async with session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=10)) as resp:
            data = await resp.json()
            if data.get("ok"):
                return data["result"]["message_id"]
            log.error(f"Telegram send failed: {data}")
    except Exception as e:
        log.error(f"Telegram send error: {e}")
    return None


async def delete_message(session: aiohttp.ClientSession, message_id: int):
    url = f"{TELEGRAM_API}/deleteMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "message_id": message_id}
    try:
        async with session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=10)) as resp:
            data = await resp.json()
            if not data.get("ok"):
                # message pehle se delete ho chuka ho sakta hai, ya 48hr se purana -> Telegram delete nahi karne dega
                log.warning(f"Delete failed (msg_id={message_id}): {data.get('description')}")
            return data.get("ok", False)
    except Exception as e:
        log.error(f"Telegram delete error: {e}")
        return False


def format_alert(product_name: str, old_price: int, new_price: int, url: str) -> str:
    drop_pct = round((old_price - new_price) / old_price * 100, 1)
    return (
        f"🔻 <b>Price Drop Alert!</b>\n\n"
        f"🛒 <b>{product_name}</b>\n"
        f"~₹{old_price:,}~ ➜ <b>₹{new_price:,}</b> ({drop_pct}% off)\n\n"
        f"🔗 <a href=\"{url}\">Buy Now</a>\n"
        f"🕒 {datetime.now().strftime('%d %b %Y, %I:%M %p')}"
    )


# ---------------- CORE LOGIC ----------------
async def check_cycle(session: aiohttp.ClientSession, db: dict):
    log.info("Checking prices for all products...")
    current_prices = await get_all_prices(PRODUCTS, MAX_CONCURRENT_REQUESTS)

    for product in PRODUCTS:
        name = product["name"]
        new_price = current_prices.get(name)

        if new_price is None:
            log.warning(f"[{name}] price fetch fail - skip")
            continue

        record = db.get(name)

        # Pehli baar track ho raha hai
        if record is None:
            db[name] = {"last_price": new_price, "alert_msg_id": None, "alert_price": None}
            log.info(f"[{name}] first check, price = ₹{new_price}")
            continue

        last_price = record["last_price"]

        # ---- CASE 1: Price drop hua ----
        if new_price < last_price:
            drop_pct = (last_price - new_price) / last_price * 100
            if drop_pct >= MIN_DROP_PERCENT:
                text = format_alert(name, last_price, new_price, product["url"])
                msg_id = await send_message(session, text)
                record["alert_msg_id"] = msg_id
                record["alert_price"] = new_price   # jis price pe alert bheja
                log.info(f"[{name}] price dropped ₹{last_price} -> ₹{new_price}, alert sent")

        # ---- CASE 2: Price wapas badh gaya (ya original/alert-price se upar aa gaya) ----
        elif record.get("alert_msg_id") and new_price >= last_price:
            # matlab jis drop pe alert bheja tha, wo ab valid nahi raha
            deleted = await delete_message(session, record["alert_msg_id"])
            if deleted:
                log.info(f"[{name}] price back up ₹{new_price}, old alert deleted")
            record["alert_msg_id"] = None
            record["alert_price"] = None

        record["last_price"] = new_price

    save_db(db)


async def main_loop():
    db = load_db()
    async with aiohttp.ClientSession() as session:
        while True:
            try:
                await check_cycle(session, db)
            except Exception as e:
                log.error(f"Cycle error: {e}")
            log.info(f"Sleeping for {CHECK_INTERVAL_SECONDS}s...\n")
            await asyncio.sleep(CHECK_INTERVAL_SECONDS)


if __name__ == "__main__":
    try:
        asyncio.run(main_loop())
    except KeyboardInterrupt:
        log.info("Bot stopped manually.")

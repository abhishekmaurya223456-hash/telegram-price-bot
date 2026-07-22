"""
Configuration file
-------------------
TOKEN aur CHAT_ID ab Environment Variables se aate hain (Railway ke "Variables"
tab mein set karna hai) - isliye ye sensitive values GitHub par public nahi dikhtein.

Products list yahin file mein rakhi hai (ye sensitive nahi hai, isliye seedha
edit karke GitHub par commit kar sakte ho).
"""

import os
import json

# ---- TELEGRAM SETTINGS (Environment Variables se) ----
# Railway dashboard -> apna project -> "Variables" tab -> yahan ye 2 add karo:
#   TELEGRAM_BOT_TOKEN = <BotFather se mila token>
#   TELEGRAM_CHAT_ID   = <group ka chat id, jaise -1001234567890>
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
    raise RuntimeError(
        "TELEGRAM_BOT_TOKEN ya TELEGRAM_CHAT_ID set nahi hai! "
        "Railway ke 'Variables' tab mein ye dono add karo."
    )

# ---- CHECK INTERVAL ----
# Chaho to isse bhi Variables se override kar sakte ho (optional), default 300s
CHECK_INTERVAL_SECONDS = int(os.environ.get("CHECK_INTERVAL_SECONDS", "300"))

# ---- CONCURRENCY ----
MAX_CONCURRENT_REQUESTS = 10   # ek saath kitne products check honge (speed ke liye)

# ---- PRICE DROP THRESHOLD ----
MIN_DROP_PERCENT = 1   # sirf itna % ya usse zyada drop hone par hi alert bhejega (0 = koi bhi drop)

# ---- PRODUCTS TO TRACK ----
# Option A: yahin list edit karo aur GitHub par commit karo (aasan)
# Option B: agar chaho to Railway Variables mein PRODUCTS_JSON naam se ek JSON
#           string bhi de sakte ho - wo hoga to usko use kar lega, warna neeche
#           wali default list chalegi.
_default_products = [
    {
        "name": "Example Product 1",
        "url": "https://www.amazon.in/dp/XXXXXXXXXX",
        "site": "amazon",
    },
    {
        "name": "Example Product 2",
        "url": "https://www.flipkart.com/product-name/p/itmXXXXXXXX",
        "site": "flipkart",
    },
    # neeche aur products add karte raho...
]

_products_json = os.environ.get("PRODUCTS_JSON")
if _products_json:
    try:
        PRODUCTS = json.loads(_products_json)
    except json.JSONDecodeError:
        raise RuntimeError("PRODUCTS_JSON environment variable mein invalid JSON hai!")
else:
    PRODUCTS = _default_products

# ---- STORAGE ----
DB_FILE = "price_history.json"

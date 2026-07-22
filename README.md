# Telegram Price Drop Bot

Fast, async price tracker jo Amazon/Flipkart products ka price check karta hai
aur group mein automatic alert bhejta hai — aur price wapas badhne par wo alert
message khud delete kar deta hai.

## Setup

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Telegram Bot banao**
   - Telegram mein `@BotFather` ko message karo -> `/newbot` -> naam do -> token milega
   - Us bot ko apne group mein add karo (member ke roop mein, admin zaroori nahi
     jab tak group "privacy mode" restrict na kare)

3. **Group Chat ID nikalo**
   - Bot ko group mein add karne ke baad group mein koi bhi message bhejo
   - Browser mein kholo: `https://api.telegram.org/bot<TOKEN>/getUpdates`
   - Response mein `"chat":{"id": -1001234567890...}` jaisa milega — yahi chat_id hai

4. **`config.py` edit karo**
   - `TELEGRAM_BOT_TOKEN` aur `TELEGRAM_CHAT_ID` daalo
   - `PRODUCTS` list mein apne product URLs add karo (`site` field "amazon" ya "flipkart")
   - Chaho to `CHECK_INTERVAL_SECONDS` aur `MIN_DROP_PERCENT` adjust karo

5. **Run karo**
   ```bash
   python bot.py
   ```
   Bot background mein chalte rehna chahiye — server (VPS), Raspberry Pi, ya
   `screen`/`tmux`/systemd service ke through 24x7 chalao.

## Kaise kaam karta hai

- Har `CHECK_INTERVAL_SECONDS` (default 5 min) pe saare products **parallel**
  check hote hain (`aiohttp` + `asyncio` — isliye fast, sequential nahi)
- Price history `price_history.json` mein save hoti hai
- Price drop hone par: group mein message bhejta hai, uska `message_id` save karta hai
- Price wapas us level pe (ya upar) aane par: wahi purana message **delete** kar deta hai
  - ⚠️ Telegram sirf 48 ghante purane messages hi delete karne deta hai — usse
    purana message delete fail ho sakta hai (log mein warning aayegi, crash nahi hoga)

## Important Notes / Limitations

- **Scraping selectors break ho sakte hain**: Amazon/Flipkart apna HTML structure
  change karte rehte hain. Agar price `None` aane lage, `scraper.py` mein CSS
  selectors update karne padenge.
- **Rate limiting / blocking ka risk**: Bahut chhota interval (jaise 1 min) rakhne
  se IP block ho sakta hai. 5-15 min interval safe hai.
- **ToS**: Amazon/Flipkart jaise sites ka scraping unke Terms of Service ke
  against ho sakta hai. Personal/limited use tak hi rakhein. Bade scale (jaise
  BuyHatke) ke liye unke official affiliate/partner APIs use karna better hai.
- Production ke liye isko VPS (e.g., cheap cloud server) pe deploy karna hoga
  taaki 24x7 chal sake — apne laptop pe band hone par bot bhi ruk jayega.

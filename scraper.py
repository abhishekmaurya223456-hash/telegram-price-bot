"""
scraper.py
----------
Amazon aur Flipkart product pages se current price extract karta hai.
NOTE: E-commerce sites apna HTML structure badalte rehte hain, isliye
agar kabhi price 'None' aaye to selectors (CSS class names) update karne padenge.
Bhi dhyan rahe: scraping in sites ke Terms of Service ke against ho sakti hai,
isliye personal/limited use tak hi rakhein aur bahut zyada frequency avoid karein.
"""

import re
import asyncio
import aiohttp
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-IN,en;q=0.9",
}


def _clean_price(text: str):
    """'₹1,23,456.00' jaise text se sirf number nikalta hai."""
    if not text:
        return None
    digits = re.sub(r"[^\d]", "", text)
    return int(digits) if digits else None


async def fetch_html(session: aiohttp.ClientSession, url: str) -> str | None:
    try:
        async with session.get(url, headers=HEADERS, timeout=aiohttp.ClientTimeout(total=15)) as resp:
            if resp.status == 200:
                return await resp.text()
            return None
    except Exception:
        return None


def parse_amazon_price(html: str):
    soup = BeautifulSoup(html, "html.parser")
    # Amazon multiple possible selectors (site A/B testing karta rehta hai)
    selectors = [
        ("span", {"class": "a-price-whole"}),
        ("span", {"id": "priceblock_ourprice"}),
        ("span", {"id": "priceblock_dealprice"}),
        ("span", {"class": "a-offscreen"}),
    ]
    for tag, attrs in selectors:
        el = soup.find(tag, attrs)
        if el:
            price = _clean_price(el.get_text())
            if price:
                return price
    return None


def parse_flipkart_price(html: str):
    soup = BeautifulSoup(html, "html.parser")
    # Flipkart ke price ka class naam frequently change hota hai,
    # isliye ek generic fallback bhi rakha hai (₹ symbol wale text dhundo)
    selectors = [
        ("div", {"class": "Nx9bqj"}),
        ("div", {"class": "_30jeq3"}),
    ]
    for tag, attrs in selectors:
        el = soup.find(tag, attrs)
        if el:
            price = _clean_price(el.get_text())
            if price:
                return price

    # fallback: page ke text mein ₹ dhundo
    match = re.search(r"₹\s?[\d,]+", soup.get_text())
    if match:
        return _clean_price(match.group())
    return None


async def get_price(session: aiohttp.ClientSession, product: dict):
    html = await fetch_html(session, product["url"])
    if not html:
        return None

    if product["site"] == "amazon":
        return parse_amazon_price(html)
    elif product["site"] == "flipkart":
        return parse_flipkart_price(html)
    return None


async def get_all_prices(products: list, max_concurrent: int):
    """Sab products ki price ek saath (concurrently) nikalta hai - isliye fast."""
    connector = aiohttp.TCPConnector(limit=max_concurrent)
    async with aiohttp.ClientSession(connector=connector) as session:
        tasks = [get_price(session, p) for p in products]
        results = await asyncio.gather(*tasks, return_exceptions=False)
    return dict(zip((p["name"] for p in products), results))

"""Price fetcher: tries Amazon PA-API/Creators API first, falls back to scraping."""
import re
import logging
from dataclasses import dataclass
from typing import Optional

import requests
from bs4 import BeautifulSoup

from .config import Config

log = logging.getLogger(__name__)


@dataclass
class PriceInfo:
    asin: str
    title: Optional[str]
    price: Optional[float]
    currency: Optional[str]
    url: str
    source: str  # "api" or "scraper"


ASIN_RE = re.compile(r"/(?:dp|gp/product|product)/([A-Z0-9]{10})")


def extract_asin(url: str) -> Optional[str]:
    """Extract the 10-char ASIN from any Amazon product URL."""
    m = ASIN_RE.search(url)
    return m.group(1) if m else None


# ---------- API path ----------

def _fetch_via_api(asin: str) -> Optional[PriceInfo]:
    """Fetch price using python-amazon-paapi (PA-API 5 / Creators API)."""
    try:
        from amazon_paapi import AmazonApi  # type: ignore
    except ImportError:
        log.warning("python-amazon-paapi not installed; skipping API fetch")
        return None

    try:
        api = AmazonApi(
            Config.AMAZON_ACCESS_KEY,
            Config.AMAZON_SECRET_KEY,
            Config.AMAZON_ASSOCIATE_TAG,
            Config.AMAZON_COUNTRY,
        )
        items = api.get_items(asin)
        if not items:
            return None
        item = items[0]

        title = getattr(getattr(item, "item_info", None), "title", None)
        title_text = getattr(title, "display_value", None) if title else None

        listing = getattr(item, "offers", None)
        price = None
        currency = None
        if listing and getattr(listing, "listings", None):
            first = listing.listings[0]
            amt = getattr(getattr(first, "price", None), "amount", None)
            cur = getattr(getattr(first, "price", None), "currency", None)
            price = float(amt) if amt is not None else None
            currency = cur

        return PriceInfo(
            asin=asin,
            title=title_text,
            price=price,
            currency=currency,
            url=getattr(item, "detail_page_url", "") or "",
            source="api",
        )
    except Exception as e:
        log.warning("API fetch failed for %s: %s", asin, e)
        return None


# ---------- Scraper fallback ----------

_SCRAPER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-IN,en;q=0.9",
}


def _parse_price(text: str) -> Optional[float]:
    if not text:
        return None
    cleaned = re.sub(r"[^\d.]", "", text.replace(",", ""))
    try:
        return float(cleaned) if cleaned else None
    except ValueError:
        return None


def _fetch_via_scraper(asin: str, url: str) -> Optional[PriceInfo]:
    """Lightweight HTML scraper fallback. Best-effort only."""
    try:
        session = requests.Session()
        # Set pincode cookie for amazon.in (best effort)
        session.cookies.set(
            "lc-acbin", "en_IN", domain=".amazon.in"
        )
        resp = session.get(url, headers=_SCRAPER_HEADERS, timeout=20)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "lxml")

        # Title
        title_el = soup.select_one("#productTitle")
        title = title_el.get_text(strip=True) if title_el else None

        # Price selectors (Amazon changes these often)
        price = None
        for sel in [
            ".a-price .a-offscreen",
            "#priceblock_ourprice",
            "#priceblock_dealprice",
            "#priceblock_saleprice",
            "span.a-price-whole",
        ]:
            el = soup.select_one(sel)
            if el:
                price = _parse_price(el.get_text())
                if price:
                    break

        return PriceInfo(
            asin=asin,
            title=title,
            price=price,
            currency="INR" if Config.AMAZON_COUNTRY == "IN" else None,
            url=url,
            source="scraper",
        )
    except Exception as e:
        log.warning("Scraper fetch failed for %s: %s", asin, e)
        return None


# ---------- Public API ----------

def fetch_price(url: str) -> Optional[PriceInfo]:
    """Fetch current price for an Amazon product URL."""
    asin = extract_asin(url)
    if not asin:
        return None

    info = _fetch_via_api(asin)
    if info and info.price is not None:
        return info

    if Config.ENABLE_SCRAPER_FALLBACK:
        scraped = _fetch_via_scraper(asin, url)
        if scraped:
            # If API gave us a title but no price, merge
            if info and info.title and not scraped.title:
                scraped.title = info.title
            return scraped

    return info  # may be None or have title-only

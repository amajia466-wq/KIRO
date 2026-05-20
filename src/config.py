"""Loads configuration from .env file."""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # Telegram
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID: str = os.getenv("TELEGRAM_CHAT_ID", "")

    # Amazon
    AMAZON_ACCESS_KEY: str = os.getenv("AMAZON_ACCESS_KEY", "")
    AMAZON_SECRET_KEY: str = os.getenv("AMAZON_SECRET_KEY", "")
    AMAZON_ASSOCIATE_TAG: str = os.getenv("AMAZON_ASSOCIATE_TAG", "")
    AMAZON_COUNTRY: str = os.getenv("AMAZON_COUNTRY", "IN")

    # Optional
    ENABLE_SCRAPER_FALLBACK: bool = (
        os.getenv("ENABLE_SCRAPER_FALLBACK", "true").lower() == "true"
    )
    AMAZON_FRESH_PINCODE: str = os.getenv("AMAZON_FRESH_PINCODE", "560001")
    DB_PATH: str = os.getenv("DB_PATH", "tracker.db")

    # Schedule: every 3 hours from 9:00 to 00:00
    CHECK_HOURS = [0, 9, 12, 15, 18, 21]

    @classmethod
    def validate(cls) -> list[str]:
        """Return list of missing required config keys."""
        missing = []
        if not cls.TELEGRAM_BOT_TOKEN:
            missing.append("TELEGRAM_BOT_TOKEN")
        if not cls.AMAZON_ACCESS_KEY:
            missing.append("AMAZON_ACCESS_KEY")
        if not cls.AMAZON_SECRET_KEY:
            missing.append("AMAZON_SECRET_KEY")
        if not cls.AMAZON_ASSOCIATE_TAG:
            missing.append("AMAZON_ASSOCIATE_TAG")
        return missing

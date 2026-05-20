"""Scheduled price checks. Runs at 0,9,12,15,18,21 (IST)."""
import logging
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from telegram import Bot
from telegram.constants import ParseMode

from . import db
from .config import Config
from .price_fetcher import fetch_price

log = logging.getLogger(__name__)

_bot: Optional[Bot] = None


def set_bot(bot: Bot) -> None:
    global _bot
    _bot = bot


async def _notify(chat_id: str, text: str) -> None:
    if not _bot:
        log.error("Bot not initialised; cannot send notification")
        return
    try:
        await _bot.send_message(
            chat_id=chat_id, text=text, parse_mode=ParseMode.MARKDOWN,
            disable_web_page_preview=False,
        )
    except Exception as e:
        log.error("Telegram send failed: %s", e)


async def run_check_for_chat(chat_id: Optional[str] = None, force: bool = False) -> int:
    """Run a price check. If chat_id is None, check for all users.
    Returns number of notifications sent.
    """
    products = db.all_products() if chat_id is None else db.list_products(chat_id)
    sent = 0

    for p in products:
        info = fetch_price(p["url"])
        if not info or info.price is None:
            log.info("No price for %s", p["asin"])
            continue

        # Update DB title if newly known
        if info.title and not p["title"]:
            db.update_title(p["id"], info.title)

        old_price = p["last_price"]
        db.update_price(p["id"], info.price)

        below_threshold = info.price <= float(p["threshold"])
        already_notified_at_or_below = (
            p["last_notified"] is not None and float(p["last_notified"]) <= float(p["threshold"])
        )

        should_notify = below_threshold and (force or not already_notified_at_or_below)

        if should_notify:
            title = info.title or p["title"] or p["asin"]
            arrow = ""
            if old_price is not None:
                if info.price < old_price:
                    arrow = f" (↓ from ₹{old_price:.2f})"
                elif info.price > old_price:
                    arrow = f" (↑ from ₹{old_price:.2f})"
            text = (
                f"🔔 *Price drop alert!*\n"
                f"*{title}*\n"
                f"Now: *₹{info.price:.2f}*{arrow}\n"
                f"Threshold: ₹{float(p['threshold']):.2f}\n"
                f"[View on Amazon]({p['url']})"
            )
            await _notify(p["chat_id"], text)
            db.update_price(p["id"], info.price, notified=True)
            sent += 1

        # If price went back above threshold, clear last_notified so a future drop alerts again
        elif not below_threshold and p["last_notified"] is not None:
            db.update_price(p["id"], info.price, notified=False)

    log.info("Price check complete. Sent %d notifications.", sent)
    return sent


def start_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone="Asia/Kolkata")
    hours_csv = ",".join(str(h) for h in Config.CHECK_HOURS)
    scheduler.add_job(
        run_check_for_chat,
        CronTrigger.from_crontab(f"0 {hours_csv} * * *", timezone="Asia/Kolkata"),
        id="price_check",
        replace_existing=True,
    )
    scheduler.start()
    log.info("Scheduler started — runs at hours %s IST", hours_csv)
    return scheduler

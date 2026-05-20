"""Telegram bot command handlers."""
import logging
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
)

from . import db
from .config import Config
from .price_fetcher import extract_asin, fetch_price

log = logging.getLogger(__name__)


HELP_TEXT = (
    "🛒 *Amazon Fresh Price Tracker*\n\n"
    "Commands:\n"
    "• `/track <amazon_url> <threshold_price>` — start tracking\n"
    "• `/list` — show your tracked products\n"
    "• `/untrack <id>` — stop tracking by id\n"
    "• `/check` — force a price check now\n"
    "• `/help` — show this message\n\n"
    "_Prices are auto-checked every 3 hours from 09:00 to 00:00 (IST)._"
)


async def cmd_start(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message:
        await update.message.reply_markdown(HELP_TEXT)


async def cmd_help(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message:
        await update.message.reply_markdown(HELP_TEXT)


async def cmd_track(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    chat_id = str(update.message.chat_id)

    if not ctx.args or len(ctx.args) < 2:
        await update.message.reply_text(
            "Usage: /track <amazon_url> <threshold_price>\n"
            "Example: /track https://www.amazon.in/dp/B0XXXXXXXX 250"
        )
        return

    url = ctx.args[0]
    try:
        threshold = float(ctx.args[1])
    except ValueError:
        await update.message.reply_text("Threshold must be a number, e.g. 250")
        return

    asin = extract_asin(url)
    if not asin:
        await update.message.reply_text(
            "Couldn't find an ASIN in that URL. Use a link like:\n"
            "https://www.amazon.in/dp/B0XXXXXXXX"
        )
        return

    await update.message.reply_text("🔍 Fetching product info...")
    info = fetch_price(url)
    title = info.title if info else None

    pid = db.add_product(chat_id, asin, url, threshold, title)

    price_str = (
        f"\nCurrent price: ₹{info.price:.2f} ({info.source})"
        if info and info.price is not None
        else "\nCurrent price: unavailable right now."
    )
    title_str = f"\n*{title}*" if title else ""

    await update.message.reply_markdown(
        f"✅ Tracking #{pid}{title_str}\n"
        f"ASIN: `{asin}`\n"
        f"Threshold: ₹{threshold:.2f}{price_str}"
    )


async def cmd_list(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    chat_id = str(update.message.chat_id)
    rows = db.list_products(chat_id)
    if not rows:
        await update.message.reply_text("You're not tracking any products yet. Use /track")
        return

    lines = ["📋 *Tracked products:*"]
    for r in rows:
        title = (r["title"] or r["asin"])[:60]
        last = f"₹{r['last_price']:.2f}" if r["last_price"] else "—"
        lines.append(
            f"#{r['id']} · {title}\n   threshold ₹{r['threshold']:.2f} · last {last}"
        )
    await update.message.reply_markdown("\n".join(lines))


async def cmd_untrack(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    chat_id = str(update.message.chat_id)
    if not ctx.args:
        await update.message.reply_text("Usage: /untrack <id>")
        return
    try:
        pid = int(ctx.args[0])
    except ValueError:
        await update.message.reply_text("Id must be a number.")
        return
    ok = db.remove_product(chat_id, pid)
    await update.message.reply_text(
        f"🗑 Removed #{pid}" if ok else "Not found."
    )


async def cmd_check(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """Manually trigger a price check for the user's products."""
    from .scheduler import run_check_for_chat
    if not update.message:
        return
    chat_id = str(update.message.chat_id)
    await update.message.reply_text("⏳ Checking prices now...")
    sent = await run_check_for_chat(chat_id, force=True)
    await update.message.reply_text(f"Done. {sent} update(s) sent.")


def build_application() -> Application:
    app = Application.builder().token(Config.TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("track", cmd_track))
    app.add_handler(CommandHandler("list", cmd_list))
    app.add_handler(CommandHandler("untrack", cmd_untrack))
    app.add_handler(CommandHandler("check", cmd_check))
    return app

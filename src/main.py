"""Entry point: starts the Telegram bot and the price-check scheduler."""
import asyncio
import logging
import sys

from . import db
from .bot import build_application
from .config import Config
from .scheduler import set_bot, start_scheduler


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("main")


async def _post_init(app) -> None:
    set_bot(app.bot)
    start_scheduler()
    log.info("Bot ready. Send /start in Telegram.")


def main() -> None:
    missing = Config.validate()
    if missing:
        log.error(
            "Missing required config: %s. Copy .env.example to .env and fill it in.",
            ", ".join(missing),
        )
        sys.exit(1)

    db.init_db()

    app = build_application()
    app.post_init = _post_init
    app.run_polling(allowed_updates=None)


if __name__ == "__main__":
    main()

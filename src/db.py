"""SQLite store for tracked products."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import Optional

from .config import Config


SCHEMA = """
CREATE TABLE IF NOT EXISTS tracked_products (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id       TEXT    NOT NULL,
    asin          TEXT    NOT NULL,
    url           TEXT    NOT NULL,
    title         TEXT,
    threshold     REAL    NOT NULL,
    last_price    REAL,
    last_notified REAL,
    created_at    TEXT    NOT NULL,
    UNIQUE(chat_id, asin)
);
"""


@contextmanager
def _conn():
    con = sqlite3.connect(Config.DB_PATH)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()


def init_db() -> None:
    with _conn() as con:
        con.executescript(SCHEMA)


def add_product(
    chat_id: str, asin: str, url: str, threshold: float, title: Optional[str] = None
) -> int:
    with _conn() as con:
        cur = con.execute(
            """
            INSERT INTO tracked_products (chat_id, asin, url, title, threshold, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(chat_id, asin) DO UPDATE SET
                url=excluded.url,
                threshold=excluded.threshold,
                title=COALESCE(excluded.title, tracked_products.title)
            """,
            (chat_id, asin, url, title, threshold, datetime.utcnow().isoformat()),
        )
        return cur.lastrowid or 0


def list_products(chat_id: str) -> list[sqlite3.Row]:
    with _conn() as con:
        return con.execute(
            "SELECT * FROM tracked_products WHERE chat_id = ? ORDER BY id",
            (chat_id,),
        ).fetchall()


def all_products() -> list[sqlite3.Row]:
    with _conn() as con:
        return con.execute("SELECT * FROM tracked_products").fetchall()


def remove_product(chat_id: str, product_id: int) -> bool:
    with _conn() as con:
        cur = con.execute(
            "DELETE FROM tracked_products WHERE chat_id = ? AND id = ?",
            (chat_id, product_id),
        )
        return cur.rowcount > 0


def update_price(product_id: int, price: float, notified: bool = False) -> None:
    with _conn() as con:
        if notified:
            con.execute(
                "UPDATE tracked_products SET last_price = ?, last_notified = ? WHERE id = ?",
                (price, price, product_id),
            )
        else:
            con.execute(
                "UPDATE tracked_products SET last_price = ? WHERE id = ?",
                (price, product_id),
            )


def update_title(product_id: int, title: str) -> None:
    with _conn() as con:
        con.execute(
            "UPDATE tracked_products SET title = ? WHERE id = ?", (title, product_id)
        )

import sqlite3
from contextlib import closing
from datetime import date
from decimal import Decimal
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "expenses.db"


def initialize_database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY,
                spent_on TEXT NOT NULL,
                amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
                category TEXT NOT NULL
            )
        """)
        connection.commit()


def save_expense(spent_on: date, amount: Decimal, category: str) -> int:
    # Store ₹149.50 as 14950 paise.
    amount_paise = int(amount * 100)

    with closing(sqlite3.connect(DB_PATH)) as connection:
        cursor = connection.execute(
            """
            INSERT INTO expenses (spent_on, amount_paise, category)
            VALUES (?, ?, ?)
            """,
            (spent_on.isoformat(), amount_paise, category),
        )
        connection.commit()
        return cursor.lastrowid


def list_expenses():
    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.row_factory = sqlite3.Row

        rows = connection.execute("""
            SELECT id, spent_on, amount_paise, category
            FROM expenses
            ORDER BY spent_on DESC, id DESC
        """).fetchall()

    return [dict(row) for row in rows]
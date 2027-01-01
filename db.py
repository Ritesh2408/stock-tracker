import sqlite3
from pathlib import Path


DB_PATH = Path(__file__).with_name("portfolio.db")


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize():
    with connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS holdings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                name TEXT NOT NULL,
                invested_amount REAL NOT NULL,
                current_value REAL NOT NULL,
                currency TEXT NOT NULL DEFAULT 'INR',
                fx_to_inr REAL NOT NULL DEFAULT 1,
                units REAL,
                purchase_date TEXT,
                maturity_date TEXT,
                annual_rate REAL,
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def fetch_holdings():
    with connect() as conn:
        return [dict(row) for row in conn.execute("SELECT * FROM holdings ORDER BY category, name")]


def add_holding(data):
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO holdings (
                category, name, invested_amount, current_value, currency, fx_to_inr,
                units, purchase_date, maturity_date, annual_rate, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["category"], data["name"], data["invested_amount"],
                data["current_value"], data["currency"], data["fx_to_inr"],
                data["units"], data["purchase_date"], data["maturity_date"],
                data["annual_rate"], data["notes"],
            ),
        )


def update_holding(holding_id, data):
    with connect() as conn:
        conn.execute(
            """
            UPDATE holdings SET
                category=?, name=?, invested_amount=?, current_value=?, currency=?,
                fx_to_inr=?, units=?, purchase_date=?, maturity_date=?,
                annual_rate=?, notes=?, updated_at=CURRENT_TIMESTAMP
            WHERE id=?
            """,
            (
                data["category"], data["name"], data["invested_amount"],
                data["current_value"], data["currency"], data["fx_to_inr"],
                data["units"], data["purchase_date"], data["maturity_date"],
                data["annual_rate"], data["notes"], holding_id,
            ),
        )


def delete_holding(holding_id):
    with connect() as conn:
        conn.execute("DELETE FROM holdings WHERE id=?", (holding_id,))

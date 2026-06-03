import sqlite3
import pandas as pd
from pathlib import Path

DB_PATH = Path("data/vendor_payments.db")


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            vendor_name TEXT,
            invoice_number TEXT,
            amount REAL,
            department TEXT,
            approver TEXT,
            payment_method TEXT,
            upload_batch TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS scores (
            payment_id INTEGER PRIMARY KEY,
            rule_score REAL,
            ml_score REAL,
            final_score REAL,
            risk_tier TEXT,
            scored_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS review_decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            payment_id INTEGER,
            decision TEXT,
            notes TEXT,
            decided_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (payment_id) REFERENCES payments(id)
        )
    """)
    conn.commit()
    conn.close()


def save_payments(df: pd.DataFrame, batch_id: str):
    conn = sqlite3.connect(DB_PATH)
    df_copy = df.copy()
    df_copy["upload_batch"] = batch_id
    df_copy.to_sql("payments", conn, if_exists="append", index=False)
    conn.close()


def get_payments() -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM payments", conn)
    conn.close()
    return df


def clear_payments():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM payments")
    conn.execute("DELETE FROM scores")
    conn.execute("DELETE FROM review_decisions")
    conn.commit()
    conn.close()


def save_scores(df: pd.DataFrame):
    conn = sqlite3.connect(DB_PATH)
    df.to_sql("scores", conn, if_exists="replace", index=False)
    conn.commit()
    conn.close()


def get_scored_cases() -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("""
        SELECT p.*, s.rule_score, s.ml_score, s.final_score, s.risk_tier
        FROM payments p
        JOIN scores s ON p.id = s.payment_id
    """, conn)
    conn.close()
    return df


def save_review_decision(payment_id: int, decision: str, notes: str):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO review_decisions (payment_id, decision, notes) VALUES (?, ?, ?)",
        (payment_id, decision, notes)
    )
    conn.commit()
    conn.close()


def get_latest_decision_per_payment() -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("""
        SELECT payment_id, decision, notes, decided_at
        FROM review_decisions
        WHERE id IN (
            SELECT MAX(id) FROM review_decisions GROUP BY payment_id
        )
    """, conn)
    conn.close()
    return df

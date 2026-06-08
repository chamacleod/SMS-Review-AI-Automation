import sqlite3
from contextlib import contextmanager

DB_PATH = "demo.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


@contextmanager
def db():
    conn = get_conn()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS businesses (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL,
                industry    TEXT NOT NULL,
                review_link TEXT NOT NULL,
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS customers (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                business_id     INTEGER NOT NULL,
                name            TEXT NOT NULL,
                phone           TEXT NOT NULL,
                service         TEXT NOT NULL,
                appointment_at  TIMESTAMP NOT NULL,
                FOREIGN KEY (business_id) REFERENCES businesses(id)
            );

            CREATE TABLE IF NOT EXISTS messages (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                business_id  INTEGER NOT NULL,
                customer_id  INTEGER NOT NULL,
                customer_name TEXT NOT NULL,
                phone        TEXT NOT NULL,
                body         TEXT NOT NULL,
                status       TEXT DEFAULT 'pending',
                scheduled_at TIMESTAMP NOT NULL,
                sent_at      TIMESTAMP,
                created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (business_id) REFERENCES businesses(id),
                FOREIGN KEY (customer_id) REFERENCES customers(id)
            );
        """)

import sqlite3
import logging
from pathlib import Path
from datetime import datetime
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)


logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent.parent / "storage" / "krato.db"

def get_connection():
    """Get a database connection."""
    return sqlite3.connect(DB_PATH)

def init_db():
    """Create tables if they don't exist."""
    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                pair TEXT NOT NULL,
                rsi REAL NOT NULL,
                decision TEXT NOT NULL,
                reason TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                pair TEXT NOT NULL,
                side TEXT NOT NULL,
                volume REAL NOT NULL,
                price REAL NOT NULL,
                cost REAL NOT NULL,
                fee REAL NOT NULL,
                order_id TEXT NOT NULL
            )
        """)

        conn.commit()
        conn.close()
        logger.info("Database initialized successfully")

    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")


def save_decision(decision: dict):
    """Save a decision to the database."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO decisions (timestamp, pair, rsi, decision, reason)
            VALUES (?, ?, ?, ?, ?)
        """, (
            datetime.utcnow().isoformat(),
            decision["pair"],
            decision["rsi"],
            decision["decision"],
            decision["reason"]
        ))
        conn.commit()
        conn.close()
    except Exception as e:
        logger.error(f"Failed to save decision: {e}")


def save_trade(pair: str, trade_result: dict):
    """Save an executed trade to the database."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO trades (timestamp, pair, side, volume, price, cost, fee, order_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.utcnow().isoformat(),
            pair,
            trade_result.get("side", ""),
            trade_result.get("volume", 0),
            trade_result.get("price", 0),
            trade_result.get("cost", 0),
            trade_result.get("fee", 0),
            trade_result.get("order_id", "")
        ))
        conn.commit()
        conn.close()
    except Exception as e:
        logger.error(f"Failed to save trade: {e}")


def get_recent_decisions(limit: int = 20) -> list:
    """Get the most recent decisions."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT timestamp, pair, rsi, decision, reason
            FROM decisions
            ORDER BY timestamp DESC
            LIMIT ?
        """, (limit,))
        rows = cursor.fetchall()
        conn.close()
        return rows
    except Exception as e:
        logger.error(f"Failed to get decisions: {e}")
        return []


def get_all_trades() -> list:
    """Get all trades."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT timestamp, pair, side, volume, price, cost, fee, order_id
            FROM trades
            ORDER BY timestamp DESC
        """)
        rows = cursor.fetchall()
        conn.close()
        return rows
    except Exception as e:
        logger.error(f"Failed to get trades: {e}")
        return []


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    init_db()

    test_decision = {
        "pair": "BTC/USD",
        "rsi": 28.5,
        "decision": "BUY",
        "reason": "RSI 28.5 is below 30 — oversold"
    }
    save_decision(test_decision)

    rows = get_recent_decisions()
    print("\nRecent decisions:")
    for row in rows:
        print(row)
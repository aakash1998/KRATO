import sqlite3
import logging
from pathlib import Path
from datetime import datetime
import json
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)


logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent.parent / "storage" / "krato.db"

def get_connection():
    """Get a database connection."""
    return sqlite3.connect(DB_PATH, timeout=10)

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
                confidence REAL DEFAULT 0.0,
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

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sentiment (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                pair TEXT NOT NULL,
                symbol TEXT NOT NULL,
                overall_sentiment TEXT NOT NULL,
                average_score REAL NOT NULL,
                article_count INTEGER NOT NULL,
                top_headline TEXT,
                source TEXT NOT NULL
            )
        """)

        conn.commit()
        conn.close()
        logger.info("Database initialized successfully")
        init_users_table()

    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")

def init_users_table():
    """Create users table if it doesn't exist."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                selected_pairs TEXT DEFAULT 'BTC/USD,ETH/USD,SOL/USD',
                max_position_pct REAL DEFAULT 10.0,
                max_daily_loss_pct REAL DEFAULT 5.0,
                stop_loss_pct REAL DEFAULT 2.0,
                agent_status TEXT DEFAULT 'stopped',
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()
        conn.close()
        logger.info("Users table initialized")
    except Exception as e:
        logger.error(f"Failed to initialize users table: {e}")

def create_user(username: str, password: str) -> bool:
    """Create a new user. Returns True if successful."""
    try:
        import hashlib
        hashed = hashlib.sha256(password.encode()).hexdigest()
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO users (username, password, created_at)
            VALUES (?, ?, ?)
        """, (username, hashed, datetime.utcnow().isoformat()))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Failed to create user: {e}")
        return False


def verify_user(username: str, password: str) -> bool:
    """Verify username and password. Returns True if valid."""
    try:
        import hashlib
        hashed = hashlib.sha256(password.encode()).hexdigest()
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE username=? AND password=?", (username, hashed))
        row = cursor.fetchone()
        conn.close()
        return row is not None
    except Exception as e:
        logger.error(f"Failed to verify user: {e}")
        return False


def get_user(username: str) -> dict:
    """Get user settings."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT username, selected_pairs, max_position_pct,
                   max_daily_loss_pct, stop_loss_pct, agent_status
            FROM users WHERE username=?
        """, (username,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return {
                "username": row[0],
                "selected_pairs": row[1].split(","),
                "max_position_pct": row[2],
                "max_daily_loss_pct": row[3],
                "stop_loss_pct": row[4],
                "agent_status": row[5]
            }
        return {}
    except Exception as e:
        logger.error(f"Failed to get user: {e}")
        return {}


def update_user_pairs(username: str, pairs: list) -> bool:
    """Update user's selected pairs."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE users SET selected_pairs=? WHERE username=?
        """, (",".join(pairs), username))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Failed to update pairs: {e}")
        return False


def update_user_risk(username: str, max_position: float, max_loss: float, stop_loss: float) -> bool:
    """Update user's risk profile."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE users SET max_position_pct=?, max_daily_loss_pct=?, stop_loss_pct=?
            WHERE username=?
        """, (max_position, max_loss, stop_loss, username))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Failed to update risk profile: {e}")
        return False


def update_agent_status(username: str, status: str) -> bool:
    """Update agent status — running or stopped."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE users SET agent_status=? WHERE username=?
        """, (status, username))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Failed to update agent status: {e}")
        return False
    

def save_decision(decision: dict):
    """Save a decision to the database."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        confidence = float(decision.get("confidence", 0.0))
        cursor.execute("""
            INSERT INTO decisions (timestamp, pair, rsi, decision, confidence, reason)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            datetime.utcnow().isoformat(),
            decision["pair"],
            decision["rsi"],
            decision["decision"],
            confidence,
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


def save_sentiment(sentiment_data: dict):
    """Save sentiment data to database."""
    try:
        top_headline = sentiment_data["articles"][0]["title"] if sentiment_data["articles"] else ""
        pair = sentiment_data["pair"]
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO sentiment (timestamp, pair, symbol, overall_sentiment,
                                   average_score, article_count, top_headline, source)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.utcnow().isoformat(),
            pair,
            sentiment_data["symbol"],
            sentiment_data["overall_sentiment"],
            sentiment_data["average_score"],
            sentiment_data["article_count"],
            top_headline,
            sentiment_data["source"]
        ))
        conn.commit()
        conn.close()
        logger.info(f"Sentiment saved for {pair}")
    except Exception as e:
        logger.error(f"Failed to save sentiment: {e}")


def get_recent_sentiment(pair: str = None, limit: int = 20) -> list:
    """Get recent sentiment records from database.
    If pair is provided, filter by that pair.
    If pair is None, return all pairs.
    Always return most recent first.
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        if pair is not None:
            cursor.execute("""
                SELECT * FROM sentiment WHERE pair=?
                ORDER BY timestamp DESC LIMIT ?
            """, (pair, limit))
        else:
            cursor.execute("""
                SELECT * FROM sentiment
                ORDER BY timestamp DESC LIMIT ?
            """, (limit,))
        rows = cursor.fetchall()
        conn.close()
        return rows
    except Exception as e:
        logger.error(f"Failed to get sentiment: {e}")
        return []


def get_recent_decisions(limit: int = 20) -> list:
    """Get the most recent decisions."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT timestamp, pair, rsi, decision, confidence, reason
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



def get_all_kraken_pairs() -> list:
    """Fetch all available Kraken pairs using CLI."""
    try:
        import subprocess
        result = subprocess.run(
            ["kraken", "pairs", "-o", "json"],
            capture_output=True, text=True, timeout=15
        )
        data = json.loads(result.stdout)
        pairs = [v["wsname"] for v in data.values() if "wsname" in v]
        pairs = sorted([p for p in pairs if "/USD" in p])
        return pairs
    except Exception as e:
        logger.error(f"Failed to fetch Kraken pairs: {e}")
        return []

if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    init_db()

    created = create_user("testuser", "password123")
    print(f"\nUser created: {created}")

    verified = verify_user("testuser", "password123")
    print(f"User verified: {verified}")

    user = get_user("testuser")
    print(f"User data: {user}")

    test_decision = {
        "pair": "BTC/USD",
        "rsi": 28.5,
        "decision": "BUY",
        "confidence": 78.0,
        "reason": "RSI 28.5 is below 30 — oversold"
    }
    save_decision(test_decision)

    test_sentiment = {
        "pair": "BTC/USD",
        "symbol": "BTC",
        "overall_sentiment": "BULLISH",
        "average_score": 0.1546,
        "article_count": 50,
        "articles": [{"title": "Bitcoin reaches new milestone today"}],
        "source": "alpha_vantage"
    }
    save_sentiment(test_sentiment)
    rows = get_recent_sentiment(pair="BTC/USD", limit=5)
    print("\nRecent sentiment:")
    for row in rows:
        print(row)
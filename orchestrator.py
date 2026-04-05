import time
import logging
import yaml
from pathlib import Path

from data.fetcher import get_market_data
from signals.indicators import calculate_all
from strategy.position_sizing import calculate_volume
from strategy.groq_brain import make_ai_decision, build_indicators_dict
from data.alpha_vantage import get_all_sentiment
from risk.pre_trade import check_pre_trade
from execution.paper_trading import paper_buy, paper_sell, get_paper_status
from log_manager.decision_logger import log_decision
from storage.database import init_db, save_decision, save_trade
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

_last_sentiment_fetch = 0.0
_sentiment_cache = {}

def load_config():
    config_path = Path(__file__).parent / "config" / "settings.yaml"
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

def run_cycle():
    """One full cycle — fetch, AI decision, risk check, execute, log, save."""
    global _last_sentiment_fetch, _sentiment_cache

    from storage.database import get_user

    config = load_config()
    username = config.get("active_user", "testuser1")

    user = get_user(username)
    if not user:
        logger.warning(f"User {username} not found in database")
        return

    if user.get("agent_status") == "stopped":
        logger.info(f"Agent is stopped for {username}. Skipping cycle.")
        return

    pairs = user.get("selected_pairs", ["BTC/USD", "ETH/USD", "SOL/USD"])
    logger.info(f"--- Starting new cycle for {username} | Pairs: {pairs} ---")

    # Fetch sentiment every 30 minutes only — respects Alpha Vantage rate limits
    current_time = time.time()
    if current_time - _last_sentiment_fetch > 1800:
        logger.info("Fetching fresh sentiment from Alpha Vantage...")
        try:
            _sentiment_cache = get_all_sentiment(pairs)
            _last_sentiment_fetch = current_time
            logger.info("Sentiment fetch complete.")
        except Exception as e:
            logger.error(f"Sentiment fetch failed: {e}")
    else:
        logger.info("Using cached sentiment — less than 30 mins old.")

    for pair in pairs:
        # Fetch market data
        df = get_market_data(pair)
        if df.empty:
            logger.warning(f"No data for {pair}, skipping.")
            continue

        # Calculate all indicators
        df = calculate_all(df)

        # Build indicators dict for Groq
        indicators = build_indicators_dict(df, pair)
        latest_price = indicators["current_price"]

        # Get sentiment for this pair — fallback to neutral if missing
        sentiment = _sentiment_cache.get(pair, {
            "pair": pair,
            "overall_sentiment": "NEUTRAL",
            "average_score": 0.0,
            "article_count": 0,
            "articles": [],
            "source": "fallback"
        })

        # Get AI decision from Groq
        try:
            ai_result = make_ai_decision(pair, indicators, sentiment)
        except Exception as e:
            logger.error(f"Groq decision failed for {pair}: {e}")
            continue

        # Build decision dict for logging and saving
        decision = {
            "pair": pair,
            "rsi": indicators["rsi"],
            "decision": ai_result["decision"],
            "confidence": ai_result["confidence"],
            "reason": f"[{ai_result['source']}] Confidence: {ai_result['confidence']}% | {ai_result['reasoning']}"
        }

        log_decision(decision)
        save_decision(decision)

        if ai_result["decision"] == "HOLD":
            continue

        # Position sizing
        volume = calculate_volume(pair, latest_price)
        if volume <= 0:
            logger.warning(f"{pair} — Volume is 0, skipping.")
            continue

        # Pre-trade risk check
        risk = check_pre_trade(ai_result["decision"], volume, latest_price)
        if not risk["approved"]:
            logger.warning(f"{pair} — Trade blocked: {risk['reason']}")
            continue

        # Execute paper trade
        if ai_result["decision"] == "BUY":
            result = paper_buy(pair, volume)
        elif ai_result["decision"] == "SELL":
            result = paper_sell(pair, volume)
        else:
            continue

        save_trade(pair, result)
        logger.info(f"{pair} — Trade executed and saved")

    # Portfolio status
    status = get_paper_status()
    logger.info(f"Portfolio: ${status.get('current_value', 0):.2f} | "
                f"PnL: ${status.get('unrealized_pnl', 0):.2f}")
    logger.info("--- Cycle complete ---")


def run(interval_seconds: int = 60):
    """Runs the agent loop every X seconds."""
    logger.info(f"KRATO agent started. Running every {interval_seconds} seconds.")
    init_db()
    while True:
        try:
            run_cycle()
        except Exception as e:
            logger.error(f"Cycle failed: {e}")
        time.sleep(interval_seconds)


if __name__ == "__main__":
    config = load_config()
    interval = config["orchestrator"]["interval_seconds"]
    run(interval_seconds=interval)
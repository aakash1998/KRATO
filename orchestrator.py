import time
import logging
import yaml
from pathlib import Path

from data.fetcher import get_market_data
from signals.indicators import calculate_all
from signals.aggregator import aggregate_signals
from strategy.position_sizing import calculate_volume
from risk.pre_trade import check_pre_trade
from execution.paper_trading import paper_buy, paper_sell, get_paper_status
from log_manager.decision_logger import log_decision
from storage.database import init_db, save_decision, save_trade
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

def load_config():
    config_path = Path(__file__).parent / "config" / "settings.yaml"
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

def run_cycle():
    """One full cycle — fetch, analyze, decide, risk check, execute, log, save."""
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

    for pair in pairs:
        df = get_market_data(pair)
        if df.empty:
            logger.warning(f"No data for {pair}, skipping.")
            continue

        df = calculate_all(df)
        latest_price = df["close"].iloc[-1]
        agg = aggregate_signals(df, pair)

        decision = {
            "pair": pair,
            "rsi": df["rsi"].iloc[-1],
            "decision": agg["signal"],
            "reason": " | ".join(agg["reasons"])
        }
        log_decision(decision)
        save_decision(decision)

        if decision["decision"] == "HOLD":
            continue

        volume = calculate_volume(pair, latest_price)
        if volume <= 0:
            logger.warning(f"{pair} — Volume is 0, skipping.")
            continue

        risk = check_pre_trade(decision["decision"], volume, latest_price)
        if not risk["approved"]:
            logger.warning(f"{pair} — Trade blocked: {risk['reason']}")
            continue

        if decision["decision"] == "BUY":
            result = paper_buy(pair, volume)
        elif decision["decision"] == "SELL":
            result = paper_sell(pair, volume)

        save_trade(pair, result)
        logger.info(f"{pair} — Trade saved to database")

    status = get_paper_status()
    logger.info(f"Portfolio value: ${status.get('current_value', 0):.2f} | PnL: ${status.get('unrealized_pnl', 0):.2f}")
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
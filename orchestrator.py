import time
import logging
import yaml
from pathlib import Path

from data.fetcher import get_market_data
from signals.indicators import calculate_rsi
from strategy.brain import make_decision
from log_manager.decision_logger import log_decision

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

def load_config():
    config_path = Path(__file__).parent / "config" / "settings.yaml"
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

def run_cycle():
    """One full cycle — fetch, analyze, decide, log."""
    config = load_config()
    pairs = config["trading"]["pairs"]

    logger.info("--- Starting new cycle ---")

    for pair in pairs:
        df = get_market_data(pair)
        if df.empty:
            logger.warning(f"No data for {pair}, skipping.")
            continue

        df = calculate_rsi(df)
        latest_rsi = df["rsi"].iloc[-1]
        decision = make_decision(pair, latest_rsi)
        log_decision(decision)

    logger.info("--- Cycle complete ---")


def run(interval_seconds: int = 300):
    """Runs the agent loop every X seconds. Default 5 minutes."""
    logger.info(f"KRATO agent started. Running every {interval_seconds} seconds.")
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
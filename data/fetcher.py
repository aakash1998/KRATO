import subprocess
import json
import time
import logging
import yaml
import pandas as pd
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

def load_config():
    config_path = Path(__file__).parent.parent / "config" / "settings.yaml"
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

def format_pair(pair: str) -> str:
    """Convert BTC/USD to BTCUSD for Kraken CLI."""
    return pair.replace("/", "")

def get_market_data(pair: str, interval: int = 60) -> pd.DataFrame:
    """
    Fetch OHLCV data for a given pair from Kraken CLI.
    Returns a clean pandas DataFrame.
    """
    try:
        kraken_pair = format_pair(pair)
        logger.info(f"Fetching market data for {pair}...")

        result = subprocess.run(
            ["kraken", "ohlc", kraken_pair, "--interval", str(interval), "-o", "json"],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode != 0:
            logger.error(f"Kraken CLI error: {result.stderr}")
            return pd.DataFrame()

        raw = json.loads(result.stdout)
        key = list(raw.keys())[0]
        candles = raw[key]

        df = pd.DataFrame(candles, columns=[
            "timestamp", "open", "high", "low", "close", "vwap", "volume", "count"
        ])

        df = df[["timestamp", "open", "high", "low", "close", "volume"]]
        df[["open", "high", "low", "close", "volume"]] = df[["open", "high", "low", "close", "volume"]].astype(float)
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="s")
        df = df.dropna()
        df = df.reset_index(drop=True)

        logger.info(f"Got {len(df)} candles for {pair}")
        return df

    except subprocess.TimeoutExpired:
        logger.error(f"Timeout fetching data for {pair}")
        return pd.DataFrame()

    except Exception as e:
        logger.error(f"Unexpected error fetching {pair}: {e}")
        return pd.DataFrame()


def fetch_all_pairs() -> dict:
    """Fetch data for all pairs in settings.yaml."""
    config = load_config()
    pairs = config["trading"]["pairs"]
    interval = config["trading"]["interval_minutes"]

    results = {}
    for pair in pairs:
        df = get_market_data(pair, interval)
        if not df.empty:
            results[pair] = df
        time.sleep(1)

    return results


if __name__ == "__main__":
    data = fetch_all_pairs()
    for pair, df in data.items():
        print(f"\n{pair}:")
        print(df.tail(3))
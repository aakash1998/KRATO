import subprocess
import json
import logging

logger = logging.getLogger(__name__)

def init_paper_account(balance: float = 10000.0) -> dict:
    """Initialize paper trading account with fake money."""
    try:
        result = subprocess.run(
            ["kraken", "paper", "init", "--balance", str(balance), "-o", "json"],
            capture_output=True, text=True, timeout=10
        )
        data = json.loads(result.stdout)
        logger.info(f"Paper account initialized with ${balance}")
        return data
    except Exception as e:
        logger.error(f"Failed to init paper account: {e}")
        return {}


def paper_buy(pair: str, volume: float) -> dict:
    """Place a paper buy order."""
    try:
        kraken_pair = pair.replace("/", "")
        result = subprocess.run(
            ["kraken", "paper", "buy", kraken_pair, str(volume), "-o", "json"],
            capture_output=True, text=True, timeout=10
        )
        data = json.loads(result.stdout)
        logger.info(f"Paper BUY {volume} {pair} at ${data.get('price')} | Order: {data.get('order_id')}")
        return data
    except Exception as e:
        logger.error(f"Failed to paper buy {pair}: {e}")
        return {}


def paper_sell(pair: str, volume: float) -> dict:
    """Place a paper sell order."""
    try:
        kraken_pair = pair.replace("/", "")
        result = subprocess.run(
            ["kraken", "paper", "sell", kraken_pair, str(volume), "-o", "json"],
            capture_output=True, text=True, timeout=10
        )
        data = json.loads(result.stdout)
        logger.info(f"Paper SELL {volume} {pair} at ${data.get('price')} | Order: {data.get('order_id')}")
        return data
    except Exception as e:
        logger.error(f"Failed to paper sell {pair}: {e}")
        return {}


def get_paper_status() -> dict:
    """Get current paper account status."""
    try:
        result = subprocess.run(
            ["kraken", "paper", "status", "-o", "json"],
            capture_output=True, text=True, timeout=10
        )
        return json.loads(result.stdout)
    except Exception as e:
        logger.error(f"Failed to get paper status: {e}")
        return {}


def get_paper_balance() -> dict:
    """Get current paper account balance."""
    try:
        result = subprocess.run(
            ["kraken", "paper", "balance", "-o", "json"],
            capture_output=True, text=True, timeout=10
        )
        return json.loads(result.stdout)
    except Exception as e:
        logger.error(f"Failed to get paper balance: {e}")
        return {}


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    status = get_paper_status()
    print("\nPaper Account Status:")
    print(f"  Current Value: ${status.get('current_value', 0):.2f}")
    print(f"  Total Trades:  {status.get('total_trades', 0)}")
    print(f"  Unrealized PnL: ${status.get('unrealized_pnl', 0):.2f}")
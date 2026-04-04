import logging
from execution.paper_trading import get_paper_balance

logger = logging.getLogger(__name__)

POSITION_SIZE_PCT = 0.10

def calculate_volume(pair: str, price: float) -> float:
    """
    Calculate how much of a coin to buy/sell.
    Uses 10% of available USD balance.
    Returns volume rounded to 4 decimal places.
    """
    try:
        balance = get_paper_balance()
        usd_available = float(balance.get("balances", {}).get("USD", {}).get("available", 0))

        trade_usd = usd_available * POSITION_SIZE_PCT
        volume = trade_usd / price
        volume = round(volume, 4)

        logger.info(f"{pair} — Available: ${usd_available:.2f} | Trade: ${trade_usd:.2f} | Volume: {volume}")
        return volume

    except Exception as e:
        logger.error(f"Position sizing failed: {e}")
        return 0.0


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    volume = calculate_volume("BTC/USD", 66900)
    print(f"\nVolume to trade: {volume} BTC")
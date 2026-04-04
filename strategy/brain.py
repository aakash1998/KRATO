import logging
import yaml
from pathlib import Path

logger = logging.getLogger(__name__)

def load_config():
    config_path = Path(__file__).parent.parent / "config" / "settings.yaml"
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

def make_decision(pair: str, rsi: float) -> dict:
    """
    Makes a buy/sell/hold decision based on RSI.
    RSI < 30 = buy
    RSI > 70 = sell
    Anything else = hold
    """
    try:
        config = load_config()
        rsi_buy = config["strategy"]["rsi_buy_threshold"]
        rsi_sell = config["strategy"]["rsi_sell_threshold"]

        if rsi < rsi_buy:
            decision = "BUY"
            reason = f"RSI {rsi:.2f} is below {rsi_buy} — oversold"
        elif rsi > rsi_sell:
            decision = "SELL"
            reason = f"RSI {rsi:.2f} is above {rsi_sell} — overbought"
        else:
            decision = "HOLD"
            reason = f"RSI {rsi:.2f} is between {rsi_buy} and {rsi_sell} — neutral"

        result = {
            "pair": pair,
            "rsi": rsi,
            "decision": decision,
            "reason": reason
        }

        logger.info(f"{pair} → {decision} | {reason}")
        return result

    except Exception as e:
        logger.error(f"Error making decision for {pair}: {e}")
        return {"pair": pair, "decision": "HOLD", "reason": "Error — defaulting to hold"}


if __name__ == "__main__":
    import sys
    sys.path.append("..")
    from data.fetcher import get_market_data
    from signals.indicators import calculate_rsi

    import logging
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    pairs = ["BTC/USD", "ETH/USD", "SOL/USD"]
    for pair in pairs:
        df = get_market_data(pair)
        df = calculate_rsi(df)
        latest_rsi = df["rsi"].iloc[-1]
        decision = make_decision(pair, latest_rsi)
        print(f"\n{decision['pair']}: {decision['decision']} — {decision['reason']}")
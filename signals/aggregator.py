import logging
import pandas as pd

logger = logging.getLogger(__name__)

def aggregate_signals(df: pd.DataFrame, pair: str) -> dict:
    """
    Combines RSI, MACD, Bollinger Bands and MA into one verdict.
    Each indicator votes — majority wins.
    Returns { pair, signal, score, reason }
    """
    try:
        latest = df.iloc[-1]
        votes = []
        reasons = []

        # RSI vote
        if latest["rsi"] < 30:
            votes.append("BUY")
            reasons.append(f"RSI {latest['rsi']:.1f} oversold")
        elif latest["rsi"] > 70:
            votes.append("SELL")
            reasons.append(f"RSI {latest['rsi']:.1f} overbought")
        else:
            votes.append("HOLD")
            reasons.append(f"RSI {latest['rsi']:.1f} neutral")

        # MACD vote
        if latest["macd"] > latest["macd_signal"]:
            votes.append("BUY")
            reasons.append("MACD above signal line")
        elif latest["macd"] < latest["macd_signal"]:
            votes.append("SELL")
            reasons.append("MACD below signal line")
        else:
            votes.append("HOLD")
            reasons.append("MACD flat")

        # Bollinger Bands vote
        if latest["close"] < latest["bb_lower"]:
            votes.append("BUY")
            reasons.append("Price below lower Bollinger Band")
        elif latest["close"] > latest["bb_upper"]:
            votes.append("SELL")
            reasons.append("Price above upper Bollinger Band")
        else:
            votes.append("HOLD")
            reasons.append("Price within Bollinger Bands")

        # Moving Average vote
        if latest["close"] > latest["ma"]:
            votes.append("BUY")
            reasons.append(f"Price above MA50")
        elif latest["close"] < latest["ma"]:
            votes.append("SELL")
            reasons.append(f"Price below MA50")
        else:
            votes.append("HOLD")
            reasons.append("Price at MA50")

        # Count votes
        buy_votes = votes.count("BUY")
        sell_votes = votes.count("SELL")
        hold_votes = votes.count("HOLD")

        if buy_votes >= 3:
            signal = "BUY"
        elif sell_votes >= 3:
            signal = "SELL"
        else:
            signal = "HOLD"

        result = {
            "pair": pair,
            "signal": signal,
            "buy_votes": buy_votes,
            "sell_votes": sell_votes,
            "hold_votes": hold_votes,
            "reasons": reasons
        }

        logger.info(f"{pair} → {signal} | BUY:{buy_votes} SELL:{sell_votes} HOLD:{hold_votes}")
        return result

    except Exception as e:
        logger.error(f"Aggregation failed for {pair}: {e}")
        return {"pair": pair, "signal": "HOLD", "reasons": ["Error — defaulting to HOLD"]}


if __name__ == "__main__":
    import sys
    import logging
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    from data.fetcher import get_market_data
    from signals.indicators import calculate_all

    df = get_market_data("BTC/USD")
    df = calculate_all(df)
    result = aggregate_signals(df, "BTC/USD")

    print(f"\nSignal: {result['signal']}")
    print(f"Votes — BUY: {result['buy_votes']} SELL: {result['sell_votes']} HOLD: {result['hold_votes']}")
    print("Reasons:")
    for r in result["reasons"]:
        print(f"  - {r}")
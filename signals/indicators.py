import pandas as pd
import pandas_ta as ta
import logging

logger = logging.getLogger(__name__)

def calculate_rsi(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """
    Calculate RSI for a given DataFrame.
    RSI below 30 = oversold = possible buy.
    RSI above 70 = overbought = possible sell.
    """
    try:
        df = df.copy()
        df["rsi"] = ta.rsi(df["close"], length=period)
        logger.info(f"RSI calculated. Latest value: {df['rsi'].iloc[-1]:.2f}")
        return df
    except Exception as e:
        logger.error(f"Error calculating RSI: {e}")
        return df


if __name__ == "__main__":
    import sys
    sys.path.append("..")
    from data.fetcher import get_market_data

    df = get_market_data("BTC/USD")
    df = calculate_rsi(df)
    print(df[["timestamp", "close", "rsi"]].tail(5))
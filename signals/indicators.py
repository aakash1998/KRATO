import pandas as pd
import pandas_ta as ta
import logging

logger = logging.getLogger(__name__)

def calculate_rsi(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """RSI — below 30 oversold, above 70 overbought."""
    df = df.copy()
    df["rsi"] = ta.rsi(df["close"], length=period)
    logger.info(f"RSI calculated. Latest: {df['rsi'].iloc[-1]:.2f}")
    return df

def calculate_macd(df: pd.DataFrame) -> pd.DataFrame:
    """MACD — when fast line crosses above slow line, bullish signal."""
    df = df.copy()
    macd = ta.macd(df["close"])
    df["macd"] = macd["MACD_12_26_9"]
    df["macd_signal"] = macd["MACDs_12_26_9"]
    df["macd_hist"] = macd["MACDh_12_26_9"]
    logger.info(f"MACD calculated. Latest: {df['macd'].iloc[-1]:.2f}")
    return df

def calculate_bollinger(df: pd.DataFrame) -> pd.DataFrame:
    """Bollinger Bands — price near lower band = buy, upper band = sell."""
    df = df.copy()
    bb = ta.bbands(df["close"], length=20)
    df["bb_upper"] = bb["BBU_20_2.0_2.0"]
    df["bb_middle"] = bb["BBM_20_2.0_2.0"]
    df["bb_lower"] = bb["BBL_20_2.0_2.0"]
    logger.info(f"Bollinger Bands calculated. Latest price: {df['close'].iloc[-1]:.2f}")
    return df

def calculate_ma(df: pd.DataFrame, period: int = 50) -> pd.DataFrame:
    """Moving Average — price above MA is bullish, below is bearish."""
    df = df.copy()
    df["ma"] = ta.sma(df["close"], length=period)
    logger.info(f"MA{period} calculated. Latest: {df['ma'].iloc[-1]:.2f}")
    return df

def calculate_all(df: pd.DataFrame) -> pd.DataFrame:
    """Run all indicators on the dataframe."""
    df = calculate_rsi(df)
    df = calculate_macd(df)
    df = calculate_bollinger(df)
    df = calculate_ma(df)
    return df


if __name__ == "__main__":
    import sys
    import logging
    sys.path.append("..")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    from data.fetcher import get_market_data
    df = get_market_data("BTC/USD")
    df = calculate_all(df)
    print(df[["timestamp", "close", "rsi", "macd", "bb_upper", "bb_lower", "ma"]].tail(3))
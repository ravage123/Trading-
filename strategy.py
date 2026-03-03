"""
Trading strategies that produce buy/sell signals on a DataFrame of OHLCV bars.

Each strategy function takes a DataFrame and returns it with an added 'signal' column:
  1  = buy
 -1  = sell
  0  = hold
"""

import pandas as pd


def sma_crossover(df, fast_period=20, slow_period=50):
    """
    Simple Moving Average crossover.
    Buy when fast SMA crosses above slow SMA, sell when it crosses below.
    """
    df = df.copy()
    df["sma_fast"] = df["close"].rolling(window=fast_period).mean()
    df["sma_slow"] = df["close"].rolling(window=slow_period).mean()

    df["signal"] = 0
    # Fast crosses above slow -> buy
    df.loc[
        (df["sma_fast"] > df["sma_slow"])
        & (df["sma_fast"].shift(1) <= df["sma_slow"].shift(1)),
        "signal",
    ] = 1
    # Fast crosses below slow -> sell
    df.loc[
        (df["sma_fast"] < df["sma_slow"])
        & (df["sma_fast"].shift(1) >= df["sma_slow"].shift(1)),
        "signal",
    ] = -1

    return df


def rsi_strategy(df, period=14, oversold=30, overbought=70):
    """
    RSI mean-reversion strategy.
    Buy when RSI drops below oversold, sell when RSI rises above overbought.
    """
    df = df.copy()
    delta = df["close"].diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)

    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()

    rs = avg_gain / avg_loss
    df["rsi"] = 100 - (100 / (1 + rs))

    df["signal"] = 0
    df.loc[df["rsi"] < oversold, "signal"] = 1
    df.loc[df["rsi"] > overbought, "signal"] = -1

    return df


def bollinger_bands(df, period=20, std_dev=2):
    """
    Bollinger Bands strategy.
    Buy when price touches lower band, sell when price touches upper band.
    """
    df = df.copy()
    df["bb_mid"] = df["close"].rolling(window=period).mean()
    df["bb_std"] = df["close"].rolling(window=period).std()
    df["bb_upper"] = df["bb_mid"] + std_dev * df["bb_std"]
    df["bb_lower"] = df["bb_mid"] - std_dev * df["bb_std"]

    df["signal"] = 0
    df.loc[df["close"] <= df["bb_lower"], "signal"] = 1
    df.loc[df["close"] >= df["bb_upper"], "signal"] = -1

    return df


STRATEGIES = {
    "sma_crossover": sma_crossover,
    "rsi": rsi_strategy,
    "bollinger_bands": bollinger_bands,
}

import pandas as pd
import numpy as np


def add_all_features(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    result = result.sort_values(["Symbol", "Date"])
    pieces = []
    for symbol, group in result.groupby("Symbol"):
        pieces.append(_compute_features(group))
    return pd.concat(pieces, ignore_index=True)


def _compute_features(g: pd.DataFrame) -> pd.DataFrame:
    g = g.copy()
    close = g["Close"]
    volume = g.get("Volume", pd.Series(0, index=g.index))
    bid = g.get("Outstanding_Bid", pd.Series(0, index=g.index))
    offer = g.get("Outstanding_Offer", pd.Series(0, index=g.index))

    # Price returns
    g["Return_1d"] = close.pct_change(1)
    g["Return_5d"] = close.pct_change(5)
    g["Return_10d"] = close.pct_change(10)

    # Moving averages
    g["SMA_5"] = close.rolling(5).mean()
    g["SMA_10"] = close.rolling(10).mean()
    g["SMA_20"] = close.rolling(20).mean()
    g["EMA_12"] = close.ewm(span=12, adjust=False).mean()
    g["EMA_26"] = close.ewm(span=26, adjust=False).mean()

    # MACD
    g["MACD"] = g["EMA_12"] - g["EMA_26"]
    g["MACD_Signal"] = g["MACD"].ewm(span=9, adjust=False).mean()
    g["MACD_Hist"] = g["MACD"] - g["MACD_Signal"]

    # RSI (14-day)
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    g["RSI_14"] = 100 - (100 / (1 + rs))

    # Bollinger Bands
    g["BB_Mid"] = close.rolling(20).mean()
    bb_std = close.rolling(20).std()
    g["BB_Upper"] = g["BB_Mid"] + 2 * bb_std
    g["BB_Lower"] = g["BB_Mid"] - 2 * bb_std
    g["BB_Width"] = (g["BB_Upper"] - g["BB_Lower"]) / g["BB_Mid"]
    g["BB_Position"] = (close - g["BB_Lower"]) / (g["BB_Upper"] - g["BB_Lower"])

    # Volatility
    g["Volatility_10d"] = g["Return_1d"].rolling(10).std()
    g["Volatility_20d"] = g["Return_1d"].rolling(20).std()

    # Volume features
    g["Volume_SMA_20"] = volume.rolling(20).mean()
    g["Volume_Ratio"] = volume / volume.rolling(20).mean().replace(0, np.nan)

    # Bid/Offer sentiment (the secret sauce for DSE)
    g["BO_Ratio"] = bid / offer.replace(0, np.nan)
    g["BO_Ratio_SMA5"] = g["BO_Ratio"].rolling(5).mean()
    g["BO_Momentum"] = g["BO_Ratio"] - g["BO_Ratio_SMA5"]
    g["Bid_Change"] = bid.pct_change()
    g["Offer_Change"] = offer.pct_change()
    g["Net_Order_Flow"] = bid - offer
    g["Order_Flow_Intensity"] = (bid - offer) / (bid + offer).replace(0, np.nan)

    # Turnover intensity
    turnover = g.get("Turnover", pd.Series(0, index=g.index))
    g["Turnover_SMA_10"] = turnover.rolling(10).mean()
    g["Turnover_Ratio"] = turnover / turnover.rolling(10).mean().replace(0, np.nan)

    # Price momentum
    g["Price_Above_SMA20"] = (close > g["SMA_20"]).astype(int)
    g["SMA5_Above_SMA20"] = (g["SMA_5"] > g["SMA_20"]).astype(int)

    # Target: next-day direction (1 = up, 0 = down/flat)
    g["Target_Direction"] = (close.shift(-1) > close).astype(int)
    g["Target_Return"] = close.pct_change(1).shift(-1)

    return g

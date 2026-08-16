import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import date, datetime
import pandas as pd

from src.ingestion.spreadsheet_loader import load_daily_data
from src.features.technical_indicators import add_all_features
from src.signals.signal_generator import SignalGenerator
from src.models.predictor import DSEPredictor
from src.portfolio.optimizer import PortfolioOptimizer
from src.api.subscription import router as subscription_router
from config.settings import DSE_SYMBOLS

app = FastAPI(
    title="AlphaSignal DSE",
    description="Premium DSE Market Intelligence & Prediction API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(subscription_router)

_cache: dict = {}


def get_data() -> pd.DataFrame:
    if "data" not in _cache or _cache.get("loaded_at", 0) < datetime.now().timestamp() - 3600:
        raw = load_daily_data()
        featured = add_all_features(raw)
        predictor = DSEPredictor()
        gen = SignalGenerator(predictor=predictor if predictor.is_ready else None)
        _cache["data"] = gen.generate_signals(featured)
        _cache["loaded_at"] = datetime.now().timestamp()
    return _cache["data"]


class MarketSummary(BaseModel):
    date: str
    total_turnover: float
    total_volume: int
    total_deals: int
    total_bid: int
    total_offer: int
    bo_ratio: float
    sentiment: str
    active_counters: int


class StockSignal(BaseModel):
    symbol: str
    date: str
    close: float
    change_pct: float
    signal: str
    confidence: float
    reasons: str
    rsi: float | None
    bo_ratio: float | None
    volume_ratio: float | None
    macd_hist: float | None


class PortfolioPosition(BaseModel):
    symbol: str
    weight: float
    amount: float
    confidence: float
    sector: str


@app.get("/")
def root():
    return {
        "name": "AlphaSignal DSE",
        "version": "1.0.0",
        "endpoints": [
            "/market/summary",
            "/signals",
            "/signals/{symbol}",
            "/portfolio/optimize",
            "/stocks",
            "/stocks/{symbol}/history",
        ],
    }


@app.get("/market/summary", response_model=MarketSummary)
def market_summary():
    df = get_data()
    latest_date = df["Date"].max()
    day = df[df["Date"] == latest_date]

    total_bid = int(day["Outstanding_Bid"].sum())
    total_offer = int(day["Outstanding_Offer"].sum())
    bo = total_bid / total_offer if total_offer > 0 else 0

    return MarketSummary(
        date=str(latest_date.date()),
        total_turnover=float(day["Turnover"].sum()),
        total_volume=int(day["Volume"].sum()),
        total_deals=int(day["Deals"].sum()),
        total_bid=total_bid,
        total_offer=total_offer,
        bo_ratio=round(bo, 4),
        sentiment="BULLISH" if bo > 1.2 else "BEARISH" if bo < 0.8 else "NEUTRAL",
        active_counters=len(day[day["Turnover"] > 0]),
    )


@app.get("/signals", response_model=list[StockSignal])
def get_signals(
    signal_filter: str = Query(None, alias="signal", description="BUY, SELL, or HOLD"),
    min_confidence: float = Query(0.0, description="Minimum confidence threshold"),
):
    df = get_data()
    latest_date = df["Date"].max()
    day = df[df["Date"] == latest_date].copy()

    if signal_filter:
        day = day[day["Signal"] == signal_filter.upper()]
    if min_confidence > 0:
        day = day[day["Confidence"] >= min_confidence]

    day = day.sort_values("Confidence", ascending=False)

    return [
        StockSignal(
            symbol=r["Symbol"],
            date=str(latest_date.date()),
            close=float(r["Close"]),
            change_pct=float(r.get("Change_Pct", 0) or 0),
            signal=r["Signal"],
            confidence=round(float(r["Confidence"]), 3),
            reasons=r.get("Reasons", ""),
            rsi=round(float(r["RSI_14"]), 1) if pd.notna(r.get("RSI_14")) else None,
            bo_ratio=round(float(r["BO_Ratio"]), 2) if pd.notna(r.get("BO_Ratio")) else None,
            volume_ratio=round(float(r["Volume_Ratio"]), 2) if pd.notna(r.get("Volume_Ratio")) else None,
            macd_hist=round(float(r["MACD_Hist"]), 2) if pd.notna(r.get("MACD_Hist")) else None,
        )
        for _, r in day.iterrows()
    ]


@app.get("/signals/{symbol}", response_model=StockSignal)
def get_stock_signal(symbol: str):
    df = get_data()
    stock = df[df["Symbol"] == symbol.upper()]
    if stock.empty:
        raise HTTPException(404, f"Symbol '{symbol}' not found")

    r = stock.iloc[-1]
    return StockSignal(
        symbol=r["Symbol"],
        date=str(r["Date"].date()),
        close=float(r["Close"]),
        change_pct=float(r.get("Change_Pct", 0) or 0),
        signal=r["Signal"],
        confidence=round(float(r["Confidence"]), 3),
        reasons=r.get("Reasons", ""),
        rsi=round(float(r["RSI_14"]), 1) if pd.notna(r.get("RSI_14")) else None,
        bo_ratio=round(float(r["BO_Ratio"]), 2) if pd.notna(r.get("BO_Ratio")) else None,
        volume_ratio=round(float(r["Volume_Ratio"]), 2) if pd.notna(r.get("Volume_Ratio")) else None,
        macd_hist=round(float(r["MACD_Hist"]), 2) if pd.notna(r.get("MACD_Hist")) else None,
    )


@app.get("/portfolio/optimize", response_model=list[PortfolioPosition])
def optimize_portfolio(capital: float = Query(10_000_000, description="Investment capital in TZS")):
    df = get_data()
    optimizer = PortfolioOptimizer()
    allocations = optimizer.optimize(df)

    return [
        PortfolioPosition(
            symbol=a.symbol,
            weight=round(a.weight, 4),
            amount=round(capital * a.weight),
            confidence=round(a.confidence, 3),
            sector=a.sector,
        )
        for a in allocations
    ]


@app.get("/stocks")
def list_stocks():
    df = get_data()
    latest = df.groupby("Symbol").last().reset_index()
    return [
        {
            "symbol": r["Symbol"],
            "close": float(r["Close"]),
            "change_pct": float(r.get("Change_Pct", 0) or 0),
            "mcap_b": float(r.get("MCAP_B", 0) or 0),
            "sector": r.get("Sector", "Unknown"),
        }
        for _, r in latest.iterrows()
    ]


@app.get("/stocks/{symbol}/history")
def stock_history(symbol: str, days: int = Query(30, le=365)):
    df = get_data()
    stock = df[df["Symbol"] == symbol.upper()].tail(days)
    if stock.empty:
        raise HTTPException(404, f"Symbol '{symbol}' not found")

    return [
        {
            "date": str(r["Date"].date()),
            "open": float(r["Open"]) if pd.notna(r["Open"]) else None,
            "close": float(r["Close"]),
            "high": float(r["High"]) if pd.notna(r["High"]) else None,
            "low": float(r["Low"]) if pd.notna(r["Low"]) else None,
            "volume": int(r["Volume"]) if pd.notna(r.get("Volume")) else 0,
            "turnover": float(r["Turnover"]) if pd.notna(r.get("Turnover")) else 0,
        }
        for _, r in stock.iterrows()
    ]

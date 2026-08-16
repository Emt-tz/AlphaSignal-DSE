import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
import pandas as pd
import numpy as np


def test_data_loading():
    from src.ingestion.spreadsheet_loader import load_daily_data
    df = load_daily_data()
    assert len(df) > 0
    assert "Symbol" in df.columns
    assert "Close" in df.columns
    assert "Date" in df.columns
    assert "datetime64" in str(df["Date"].dtype)


def test_feature_engineering():
    from src.ingestion.spreadsheet_loader import load_daily_data
    from src.features.technical_indicators import add_all_features

    df = load_daily_data()
    featured = add_all_features(df)

    assert "Symbol" in featured.columns
    assert "RSI_14" in featured.columns
    assert "MACD" in featured.columns
    assert "BO_Ratio" in featured.columns
    assert "BB_Position" in featured.columns
    assert "Target_Direction" in featured.columns
    assert len(featured) == len(df)


def test_signal_generation():
    from src.ingestion.spreadsheet_loader import load_daily_data
    from src.features.technical_indicators import add_all_features
    from src.signals.signal_generator import SignalGenerator

    df = load_daily_data()
    featured = add_all_features(df)
    gen = SignalGenerator()
    signals = gen.generate_signals(featured)

    assert "Signal" in signals.columns
    assert "Confidence" in signals.columns
    assert set(signals["Signal"].unique()).issubset({"BUY", "SELL", "HOLD"})
    assert signals["Confidence"].min() >= 0
    assert signals["Confidence"].max() <= 1


def test_backtest():
    from src.ingestion.spreadsheet_loader import load_daily_data
    from src.features.technical_indicators import add_all_features
    from src.signals.signal_generator import SignalGenerator
    from src.backtest.engine import BacktestEngine

    df = load_daily_data()
    featured = add_all_features(df)
    gen = SignalGenerator()
    signals = gen.generate_signals(featured)

    engine = BacktestEngine(initial_capital=10_000_000)
    result = engine.run(signals)

    assert result.equity_curve[-1] > 0
    assert result.max_drawdown <= 0
    assert 0 <= result.win_rate <= 1


def test_ml_predictor():
    from src.models.predictor import DSEPredictor
    predictor = DSEPredictor()

    if predictor.is_ready:
        from src.ingestion.spreadsheet_loader import load_daily_data
        from src.features.technical_indicators import add_all_features

        df = load_daily_data()
        featured = add_all_features(df)
        predicted = predictor.predict(featured)

        assert "ML_Prediction" in predicted.columns
        assert "ML_Confidence" in predicted.columns


def test_portfolio_optimizer():
    from src.ingestion.spreadsheet_loader import load_daily_data
    from src.features.technical_indicators import add_all_features
    from src.signals.signal_generator import SignalGenerator
    from src.portfolio.optimizer import PortfolioOptimizer

    df = load_daily_data()
    featured = add_all_features(df)
    gen = SignalGenerator()
    signals = gen.generate_signals(featured)

    optimizer = PortfolioOptimizer()
    allocations = optimizer.optimize(signals)

    total_weight = sum(a.weight for a in allocations)
    assert total_weight <= 1.01

    for a in allocations:
        assert 0 < a.weight <= 1.0
        assert a.confidence > 0


def test_subscription_plans():
    from src.payments.mpesa import SUBSCRIPTION_PLANS
    assert len(SUBSCRIPTION_PLANS) >= 3
    for plan_id, plan in SUBSCRIPTION_PLANS.items():
        assert "amount_tzs" in plan
        assert "tier" in plan
        assert plan["amount_tzs"] > 0

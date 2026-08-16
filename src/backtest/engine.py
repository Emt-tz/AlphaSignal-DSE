import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd
import numpy as np
from dataclasses import dataclass, field


@dataclass
class Trade:
    symbol: str
    entry_date: pd.Timestamp
    entry_price: float
    exit_date: pd.Timestamp = None
    exit_price: float = 0.0
    direction: str = "LONG"
    size: int = 1
    signal_confidence: float = 0.0
    pnl: float = 0.0
    pnl_pct: float = 0.0


@dataclass
class BacktestResult:
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: float = 0.0
    total_return: float = 0.0
    avg_return_per_trade: float = 0.0
    max_drawdown: float = 0.0
    sharpe_ratio: float = 0.0
    profit_factor: float = 0.0
    avg_holding_days: float = 0.0
    best_trade: float = 0.0
    worst_trade: float = 0.0
    trades: list = field(default_factory=list)
    equity_curve: list = field(default_factory=list)


class BacktestEngine:
    def __init__(
        self,
        initial_capital: float = 10_000_000,
        position_size_pct: float = 0.1,
        commission_pct: float = 0.003,
        slippage_pct: float = 0.001,
        max_holding_days: int = 10,
    ):
        self.initial_capital = initial_capital
        self.position_size_pct = position_size_pct
        self.commission_pct = commission_pct
        self.slippage_pct = slippage_pct
        self.max_holding_days = max_holding_days

    def run(self, df: pd.DataFrame, signal_col: str = "Signal", confidence_col: str = "Confidence") -> BacktestResult:
        result = BacktestResult()
        capital = self.initial_capital
        equity_curve = [capital]
        open_positions: dict[str, Trade] = {}
        trades: list[Trade] = []

        all_dates = sorted(df["Date"].unique())

        for date in all_dates:
            day_data = df[df["Date"] == date]

            symbols_to_close = []
            for sym, trade in open_positions.items():
                row = day_data[day_data["Symbol"] == sym]
                if row.empty:
                    continue
                row = row.iloc[0]
                days_held = (date - trade.entry_date).days

                should_exit = (
                    days_held >= self.max_holding_days
                    or row.get(signal_col) == "SELL"
                )

                if should_exit:
                    exit_price = row["Close"] * (1 - self.slippage_pct)
                    commission = exit_price * trade.size * self.commission_pct
                    trade.exit_date = date
                    trade.exit_price = exit_price
                    trade.pnl = (exit_price - trade.entry_price) * trade.size - commission
                    trade.pnl_pct = trade.pnl / (trade.entry_price * trade.size)
                    capital += (exit_price * trade.size) + trade.pnl
                    trades.append(trade)
                    symbols_to_close.append(sym)

            for sym in symbols_to_close:
                del open_positions[sym]

            for _, row in day_data.iterrows():
                sym = row["Symbol"]
                if sym in open_positions:
                    continue
                if row.get(signal_col) != "BUY":
                    continue
                if row.get(confidence_col, 0) < 0.5:
                    continue

                position_value = capital * self.position_size_pct
                price = row["Close"] * (1 + self.slippage_pct)
                size = int(position_value / price)
                if size <= 0:
                    continue

                commission = price * size * self.commission_pct
                cost = price * size + commission
                if cost > capital:
                    continue

                capital -= cost
                open_positions[sym] = Trade(
                    symbol=sym,
                    entry_date=date,
                    entry_price=price,
                    size=size,
                    signal_confidence=row.get(confidence_col, 0),
                )

            portfolio_value = capital
            for sym, trade in open_positions.items():
                row = day_data[day_data["Symbol"] == sym]
                if not row.empty:
                    portfolio_value += row.iloc[0]["Close"] * trade.size
            equity_curve.append(portfolio_value)

        for sym, trade in open_positions.items():
            last_row = df[df["Symbol"] == sym].iloc[-1]
            trade.exit_date = last_row["Date"]
            trade.exit_price = last_row["Close"]
            trade.pnl = (trade.exit_price - trade.entry_price) * trade.size
            trade.pnl_pct = trade.pnl / (trade.entry_price * trade.size)
            trades.append(trade)

        result.trades = trades
        result.equity_curve = equity_curve
        result.total_trades = len(trades)

        if trades:
            pnls = [t.pnl_pct for t in trades]
            result.winning_trades = sum(1 for p in pnls if p > 0)
            result.losing_trades = sum(1 for p in pnls if p <= 0)
            result.win_rate = result.winning_trades / result.total_trades
            result.total_return = (equity_curve[-1] / self.initial_capital) - 1
            result.avg_return_per_trade = np.mean(pnls)
            result.best_trade = max(pnls)
            result.worst_trade = min(pnls)

            gross_profit = sum(p for p in pnls if p > 0)
            gross_loss = abs(sum(p for p in pnls if p < 0))
            result.profit_factor = gross_profit / gross_loss if gross_loss > 0 else float("inf")

            holding_days = [(t.exit_date - t.entry_date).days for t in trades if t.exit_date]
            result.avg_holding_days = np.mean(holding_days) if holding_days else 0

            eq = np.array(equity_curve)
            peak = np.maximum.accumulate(eq)
            drawdown = (eq - peak) / peak
            result.max_drawdown = drawdown.min()

            daily_returns = np.diff(eq) / eq[:-1]
            if daily_returns.std() > 0:
                result.sharpe_ratio = (daily_returns.mean() / daily_returns.std()) * np.sqrt(252)

        return result

    def print_report(self, result: BacktestResult):
        print("=" * 60)
        print("ALPHASIGNAL DSE — BACKTEST REPORT")
        print("=" * 60)
        print(f"  Initial Capital:      TZS {self.initial_capital:,.0f}")
        print(f"  Final Value:          TZS {result.equity_curve[-1]:,.0f}")
        print(f"  Total Return:         {result.total_return:.2%}")
        print(f"  Sharpe Ratio:         {result.sharpe_ratio:.2f}")
        print(f"  Max Drawdown:         {result.max_drawdown:.2%}")
        print(f"  Profit Factor:        {result.profit_factor:.2f}")
        print("-" * 60)
        print(f"  Total Trades:         {result.total_trades}")
        print(f"  Win Rate:             {result.win_rate:.1%}")
        print(f"  Avg Return/Trade:     {result.avg_return_per_trade:.2%}")
        print(f"  Best Trade:           {result.best_trade:.2%}")
        print(f"  Worst Trade:          {result.worst_trade:.2%}")
        print(f"  Avg Holding Days:     {result.avg_holding_days:.1f}")
        print("=" * 60)

        if result.trades:
            print("\nTop 5 Trades:")
            sorted_trades = sorted(result.trades, key=lambda t: t.pnl, reverse=True)
            for t in sorted_trades[:5]:
                print(f"  {t.symbol} | {t.entry_date.date()} → {t.exit_date.date()} | "
                      f"PnL: {t.pnl_pct:.2%} | Confidence: {t.signal_confidence:.0%}")


if __name__ == "__main__":
    from src.ingestion.spreadsheet_loader import load_daily_data
    from src.features.technical_indicators import add_all_features
    from src.signals.signal_generator import SignalGenerator

    print("Loading and processing data...")
    raw = load_daily_data()
    featured = add_all_features(raw)

    print("Generating signals...")
    gen = SignalGenerator()
    signaled = gen.generate_signals(featured)

    print("Running backtest...")
    engine = BacktestEngine(initial_capital=10_000_000)
    result = engine.run(signaled)
    engine.print_report(result)

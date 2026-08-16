import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd
import numpy as np
from dataclasses import dataclass


@dataclass
class PortfolioAllocation:
    symbol: str
    weight: float
    signal: str
    confidence: float
    sector: str
    expected_return: float
    risk: float


class PortfolioOptimizer:
    def __init__(
        self,
        max_position_pct: float = 0.20,
        max_sector_pct: float = 0.40,
        min_confidence: float = 0.6,
        risk_free_rate: float = 0.05,
    ):
        self.max_position_pct = max_position_pct
        self.max_sector_pct = max_sector_pct
        self.min_confidence = min_confidence
        self.risk_free_rate = risk_free_rate

    def optimize(self, df: pd.DataFrame) -> list[PortfolioAllocation]:
        latest = df.groupby("Symbol").last().reset_index()
        candidates = latest[
            (latest["Signal"] == "BUY") &
            (latest["Confidence"] >= self.min_confidence)
        ].copy()

        if candidates.empty:
            return []

        candidates["Score"] = (
            candidates["Confidence"] * 0.4
            + candidates.get("BO_Ratio", pd.Series(1.0)).clip(0, 5).fillna(1) / 5 * 0.3
            + (1 - candidates.get("Volatility_20d", pd.Series(0.02)).fillna(0.02).clip(0, 0.1) / 0.1) * 0.2
            + candidates.get("Volume_Ratio", pd.Series(1.0)).clip(0, 3).fillna(1) / 3 * 0.1
        )

        candidates = candidates.sort_values("Score", ascending=False)

        allocations = []
        remaining_weight = 1.0
        sector_weights: dict[str, float] = {}

        for _, row in candidates.iterrows():
            if remaining_weight <= 0.02:
                break

            sector = row.get("Sector", "Unknown")
            current_sector = sector_weights.get(sector, 0.0)

            weight = min(
                self.max_position_pct,
                remaining_weight,
                self.max_sector_pct - current_sector,
                row["Score"] * 0.25,
            )

            if weight < 0.02:
                continue

            allocations.append(PortfolioAllocation(
                symbol=row["Symbol"],
                weight=weight,
                signal=row["Signal"],
                confidence=row["Confidence"],
                sector=sector,
                expected_return=row.get("Target_Return", 0.0) if pd.notna(row.get("Target_Return")) else 0.0,
                risk=row.get("Volatility_20d", 0.02) if pd.notna(row.get("Volatility_20d")) else 0.02,
            ))

            remaining_weight -= weight
            sector_weights[sector] = current_sector + weight

        total = sum(a.weight for a in allocations)
        if total > 0:
            for a in allocations:
                a.weight /= total

        return allocations

    def print_allocation(self, allocations: list[PortfolioAllocation], capital: float = 10_000_000):
        print("=" * 70)
        print("ALPHASIGNAL DSE — PORTFOLIO ALLOCATION")
        print("=" * 70)
        print(f"  Capital: TZS {capital:,.0f}")
        print(f"  Positions: {len(allocations)}")
        print("-" * 70)
        print(f"  {'Symbol':<10} {'Weight':>8} {'Amount (TZS)':>15} {'Conf':>6} {'Sector':<20}")
        print("-" * 70)

        for a in allocations:
            amount = capital * a.weight
            print(f"  {a.symbol:<10} {a.weight:>7.1%} {amount:>15,.0f} {a.confidence:>5.0%} {a.sector:<20}")

        cash = capital * max(0, 1 - sum(a.weight for a in allocations))
        print("-" * 70)
        print(f"  {'CASH':<10} {'':>8} {cash:>15,.0f}")
        print("=" * 70)

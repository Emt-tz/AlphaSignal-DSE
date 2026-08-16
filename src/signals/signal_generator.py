import pandas as pd
import numpy as np
from config.settings import SIGNAL_CONFIDENCE_THRESHOLD


class SignalGenerator:
    def __init__(self, predictor=None):
        self.predictor = predictor

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        signals = df.reset_index(drop=True).copy()

        if self.predictor and self.predictor.is_ready:
            signals = self.predictor.predict(signals)

        signals["Signal"] = "HOLD"
        signals["Confidence"] = 0.5
        signals["Reasons"] = ""

        for idx, row in signals.iterrows():
            score, reasons = self._score_row(row)

            ml_pred = row.get("ML_Prediction")
            ml_conf = row.get("ML_Confidence")
            if pd.notna(ml_pred) and pd.notna(ml_conf):
                ml_direction = 1 if ml_pred == 1 else -1
                ml_weight = 0.35 * ml_conf
                score = score * 0.65 + ml_direction * ml_weight
                reasons.append(f"ML predicts {'UP' if ml_pred == 1 else 'DOWN'} ({ml_conf:.0%})")

            signals.at[idx, "Confidence"] = abs(score)

            if score > SIGNAL_CONFIDENCE_THRESHOLD:
                signals.at[idx, "Signal"] = "BUY"
            elif score < -SIGNAL_CONFIDENCE_THRESHOLD:
                signals.at[idx, "Signal"] = "SELL"

            signals.at[idx, "Reasons"] = "; ".join(reasons)

        return signals

    def _score_row(self, row) -> tuple[float, list[str]]:
        score = 0.0
        reasons = []

        bo = row.get("BO_Ratio")
        if pd.notna(bo):
            if bo > 2.0:
                score += 0.3
                reasons.append(f"Strong buying pressure (B/O={bo:.1f})")
            elif bo > 1.2:
                score += 0.15
                reasons.append(f"Moderate buying pressure (B/O={bo:.1f})")
            elif bo < 0.5:
                score -= 0.3
                reasons.append(f"Strong selling pressure (B/O={bo:.1f})")
            elif bo < 0.8:
                score -= 0.15
                reasons.append(f"Moderate selling pressure (B/O={bo:.1f})")

        bo_mom = row.get("BO_Momentum")
        if pd.notna(bo_mom):
            if bo_mom > 0.5:
                score += 0.15
                reasons.append("B/O momentum accelerating")
            elif bo_mom < -0.5:
                score -= 0.15
                reasons.append("B/O momentum declining")

        rsi = row.get("RSI_14")
        if pd.notna(rsi):
            if rsi < 30:
                score += 0.2
                reasons.append(f"Oversold (RSI={rsi:.0f})")
            elif rsi > 70:
                score -= 0.2
                reasons.append(f"Overbought (RSI={rsi:.0f})")

        bb_pos = row.get("BB_Position")
        if pd.notna(bb_pos):
            if bb_pos < 0.1:
                score += 0.1
                reasons.append("Near lower Bollinger Band")
            elif bb_pos > 0.9:
                score -= 0.1
                reasons.append("Near upper Bollinger Band")

        vol_ratio = row.get("Volume_Ratio")
        if pd.notna(vol_ratio) and vol_ratio > 2.0:
            reasons.append(f"High volume spike ({vol_ratio:.1f}x avg)")
            score *= 1.2

        macd_hist = row.get("MACD_Hist")
        if pd.notna(macd_hist):
            if macd_hist > 0:
                score += 0.1
                reasons.append("MACD bullish")
            else:
                score -= 0.1
                reasons.append("MACD bearish")

        sma_cross = row.get("SMA5_Above_SMA20")
        if pd.notna(sma_cross):
            if sma_cross == 1:
                score += 0.05
            else:
                score -= 0.05

        score = max(-1.0, min(1.0, score))
        return score, reasons

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd
import numpy as np
import pickle
from config.settings import MODELS_DIR
from src.models.train import FEATURE_COLS


class DSEPredictor:
    def __init__(self, model_path: Path = None):
        if model_path is None:
            model_path = MODELS_DIR / "direction_model.pkl"
        self.model = None
        self.model_path = model_path
        if model_path.exists():
            with open(model_path, "rb") as f:
                self.model = pickle.load(f)

    @property
    def is_ready(self) -> bool:
        return self.model is not None

    def predict(self, df: pd.DataFrame) -> pd.DataFrame:
        result = df.copy()
        result["ML_Prediction"] = np.nan
        result["ML_Confidence"] = np.nan

        valid_mask = result[FEATURE_COLS].notna().all(axis=1)
        if not valid_mask.any() or not self.is_ready:
            return result

        X = result.loc[valid_mask, FEATURE_COLS].values
        proba = self.model.predict_proba(X)
        result.loc[valid_mask, "ML_Prediction"] = self.model.predict(X)
        result.loc[valid_mask, "ML_Confidence"] = proba.max(axis=1)

        return result

    def predict_latest(self, df: pd.DataFrame) -> list[dict]:
        predicted = self.predict(df)
        latest_date = predicted["Date"].max()
        latest = predicted[predicted["Date"] == latest_date]

        results = []
        for _, row in latest.iterrows():
            if pd.isna(row.get("ML_Prediction")):
                continue
            direction = "UP" if row["ML_Prediction"] == 1 else "DOWN"
            results.append({
                "symbol": row["Symbol"],
                "date": str(row["Date"].date()),
                "close": float(row["Close"]),
                "predicted_direction": direction,
                "ml_confidence": round(float(row["ML_Confidence"]), 3),
            })

        return sorted(results, key=lambda x: x["ml_confidence"], reverse=True)

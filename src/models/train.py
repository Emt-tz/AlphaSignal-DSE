import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd
import numpy as np
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import accuracy_score, classification_report
from sklearn.ensemble import GradientBoostingClassifier
import pickle

from config.settings import PROCESSED_DATA_DIR, MODELS_DIR
from src.ingestion.spreadsheet_loader import load_daily_data, save_processed
from src.features.technical_indicators import add_all_features

FEATURE_COLS = [
    "Return_1d", "Return_5d", "Return_10d",
    "RSI_14", "MACD", "MACD_Signal", "MACD_Hist",
    "BB_Position", "BB_Width",
    "Volatility_10d", "Volatility_20d",
    "Volume_Ratio",
    "BO_Ratio", "BO_Ratio_SMA5", "BO_Momentum",
    "Order_Flow_Intensity",
    "Turnover_Ratio",
    "Price_Above_SMA20", "SMA5_Above_SMA20",
]


def prepare_training_data(df: pd.DataFrame):
    df = df.dropna(subset=FEATURE_COLS + ["Target_Direction"])
    X = df[FEATURE_COLS].values
    y = df["Target_Direction"].values
    return X, y, df


def train_model():
    print("Loading data...")
    raw = load_daily_data()
    print(f"Raw: {len(raw)} records")

    print("Engineering features...")
    featured = add_all_features(raw)
    save_processed(featured, "featured_data.parquet")

    print("Preparing training data...")
    X, y, df = prepare_training_data(featured)
    print(f"Training samples: {len(X)}, Features: {X.shape[1]}")
    print(f"Class balance: UP={y.mean():.2%}, DOWN={1 - y.mean():.2%}")

    tscv = TimeSeriesSplit(n_splits=5)
    scores = []

    for fold, (train_idx, val_idx) in enumerate(tscv.split(X)):
        X_train, X_val = X[train_idx], X[val_idx]
        y_train, y_val = y[train_idx], y[val_idx]

        model = GradientBoostingClassifier(
            n_estimators=200,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.8,
            min_samples_leaf=20,
            random_state=42,
        )
        model.fit(X_train, y_train)

        y_pred = model.predict(X_val)
        acc = accuracy_score(y_val, y_pred)
        scores.append(acc)
        print(f"  Fold {fold + 1}: accuracy={acc:.4f}")

    print(f"\nMean CV accuracy: {np.mean(scores):.4f} (+/- {np.std(scores):.4f})")

    print("\nTraining final model on all data...")
    final_model = GradientBoostingClassifier(
        n_estimators=200,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.8,
        min_samples_leaf=20,
        random_state=42,
    )
    final_model.fit(X, y)

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    model_path = MODELS_DIR / "direction_model.pkl"
    with open(model_path, "wb") as f:
        pickle.dump(final_model, f)
    print(f"Model saved to {model_path}")

    importances = pd.Series(final_model.feature_importances_, index=FEATURE_COLS)
    importances = importances.sort_values(ascending=False)
    print("\nFeature importances:")
    for feat, imp in importances.head(10).items():
        print(f"  {feat}: {imp:.4f}")

    return final_model


if __name__ == "__main__":
    train_model()

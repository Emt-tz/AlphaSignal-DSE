import pandas as pd
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from config.settings import RAW_DATA_DIR, PROCESSED_DATA_DIR


def load_daily_data(filepath: Path = None) -> pd.DataFrame:
    if filepath is None:
        filepath = RAW_DATA_DIR / "DSEMarket_Tracker.xlsx"

    df = pd.read_excel(filepath, sheet_name="Daily Data", header=None)

    header_row = df[df.iloc[:, 0] == "Date"].index[0]
    df.columns = df.iloc[header_row].values
    df = df.iloc[header_row + 1:].reset_index(drop=True)

    df["Date"] = pd.to_datetime(df["Date"])

    numeric_cols = [
        "Open", "Prev Close", "Close", "High", "Low", "Change (%)",
        "Turnover (TZS)", "Deals", "Volume",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    bid_col = [c for c in df.columns if "Bid" in str(c)]
    offer_col = [c for c in df.columns if "Offer" in str(c)]
    mcap_col = [c for c in df.columns if "MCAP" in str(c)]

    if bid_col:
        df.rename(columns={bid_col[0]: "Outstanding_Bid"}, inplace=True)
        df["Outstanding_Bid"] = pd.to_numeric(df["Outstanding_Bid"], errors="coerce")
    if offer_col:
        df.rename(columns={offer_col[0]: "Outstanding_Offer"}, inplace=True)
        df["Outstanding_Offer"] = pd.to_numeric(df["Outstanding_Offer"], errors="coerce")
    if mcap_col:
        df.rename(columns={mcap_col[0]: "MCAP_B"}, inplace=True)
        df["MCAP_B"] = pd.to_numeric(df["MCAP_B"], errors="coerce")

    df = df.rename(columns={"Change (%)": "Change_Pct", "Turnover (TZS)": "Turnover"})
    df = df.dropna(subset=["Date", "Symbol", "Close"])
    if "Sector" in df.columns:
        df["Sector"] = df["Sector"].astype(str).replace("nan", "Unknown")
    df = df.sort_values(["Symbol", "Date"]).reset_index(drop=True)

    return df


def load_lookup(filepath: Path = None) -> pd.DataFrame:
    if filepath is None:
        filepath = RAW_DATA_DIR / "DSEMarket_Tracker.xlsx"

    df = pd.read_excel(filepath, sheet_name="Lookup", header=None)
    header_row = df[df.iloc[:, 0] == "Symbol"].index[0]
    df.columns = df.iloc[header_row].values
    df = df.iloc[header_row + 1:].reset_index(drop=True)
    df = df.dropna(subset=["Symbol"])
    return df


def save_processed(df: pd.DataFrame, name: str = "daily_data.parquet"):
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    out = PROCESSED_DATA_DIR / name
    df.to_parquet(out, index=False)
    print(f"Saved {len(df)} rows to {out}")


if __name__ == "__main__":
    df = load_daily_data()
    print(f"Loaded {len(df)} records, {df['Symbol'].nunique()} symbols")
    print(f"Date range: {df['Date'].min()} to {df['Date'].max()}")
    print(f"\nColumns: {list(df.columns)}")
    print(f"\nSample:\n{df.head()}")
    save_processed(df)

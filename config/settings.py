from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
MODELS_DIR = BASE_DIR / "models" / "trained"

DSE_SYMBOLS = [
    "AFRIPRISE", "CRDB", "DCB", "DSE", "EABL", "JATU", "JHL", "KA", "KCB",
    "MBP", "MCB", "MKCB", "MUCOBA", "NICO", "NMB", "NICOL", "NMG", "PRISE",
    "SHOT", "SIMBA", "SWALA", "SWISS", "TBL", "TCC", "TCCL", "TICL", "TOL",
    "TPCC", "USL", "YETU",
]

SECTORS = {
    "Banking": ["CRDB", "DCB", "KCB", "MBP", "MCB", "MKCB", "MUCOBA", "NMB", "YETU"],
    "Insurance": ["JHL", "NICO", "NICOL"],
    "Finance": ["AFRIPRISE", "DSE"],
    "Consumer": ["EABL", "TBL", "TCC", "TCCL"],
    "Industrial": ["SIMBA", "SWISS", "TOL", "TPCC"],
    "Agriculture": ["JATU"],
    "Transport": ["KA", "PRISE", "SHOT"],
    "Energy": ["SWALA"],
    "Media": ["NMG"],
    "Telecom": ["TICL"],
    "Services": ["USL"],
}

PREDICTION_HORIZON = 1  # days ahead
LOOKBACK_WINDOW = 20  # trading days for feature calculation
SENTIMENT_THRESHOLD_BULLISH = 1.2  # B/O ratio above this = bullish
SENTIMENT_THRESHOLD_BEARISH = 0.8  # B/O ratio below this = bearish

SIGNAL_CONFIDENCE_THRESHOLD = 0.40  # minimum confidence to emit a signal

DATABASE_URL = "sqlite:///alphasignal.db"
REDIS_URL = "redis://localhost:6379/0"

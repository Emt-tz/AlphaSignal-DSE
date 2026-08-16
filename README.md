# AlphaSignal DSE

**Premium DSE Market Intelligence & Prediction Engine**

AI-powered buy/sell signals, sentiment analysis, and portfolio optimization for the Dar es Salaam Stock Exchange.

## Features

- **Market Prediction Engine** — ML-powered next-day price direction and magnitude forecasts
- **Sentiment Analysis** — Real-time bid/offer flow analysis with proprietary scoring (0-100)
- **Signal Generation** — Actionable BUY / SELL / HOLD signals with confidence levels
- **Technical Analysis** — RSI, MACD, Bollinger Bands, Volume Profile, Moving Averages
- **Portfolio Optimizer** — Risk-adjusted position sizing and sector allocation
- **Backtesting Engine** — Validate strategies against historical DSE data
- **API & Dashboard** — REST API + real-time web dashboard for subscribers

## Architecture

```
AlphaSignal-DSE/
├── data/                  # Raw & processed market data
│   ├── raw/               # Source spreadsheets & scraped data
│   └── processed/         # Cleaned, feature-engineered datasets
├── src/
│   ├── ingestion/         # Data pipeline & DSE scraper
│   ├── features/          # Feature engineering & technical indicators
│   ├── models/            # ML models (XGBoost, LSTM, Ensemble)
│   ├── signals/           # Signal generation & scoring
│   ├── backtest/          # Backtesting engine
│   ├── portfolio/         # Portfolio optimization
│   └── api/               # FastAPI REST API
├── dashboard/             # Web dashboard (React/Next.js)
├── notebooks/             # Research & exploration notebooks
├── tests/                 # Test suite
└── config/                # Configuration files
```

## Tech Stack

- **Data**: Python, Pandas, NumPy
- **ML**: XGBoost, TensorFlow/Keras (LSTM), scikit-learn
- **API**: FastAPI, SQLAlchemy, PostgreSQL
- **Dashboard**: Next.js, Recharts, TailwindCSS
- **Infrastructure**: Docker, Redis (caching), Celery (task queue)

## Getting Started

```bash
# Clone
git clone https://github.com/emt-tz/AlphaSignal-DSE.git
cd AlphaSignal-DSE

# Install dependencies
pip install -r requirements.txt

# Ingest historical data
python -m src.ingestion.spreadsheet_loader

# Train models
python -m src.models.train

# Start API
uvicorn src.api.main:app --reload

# Start dashboard
cd dashboard && npm install && npm run dev
```

## DSE Counters Tracked

All 30 listed equities on the Dar es Salaam Stock Exchange including CRDB, NMB, DSE, TBL, TCC, SWISSPORT, and cross-listed stocks (KCB, KA, EABL, JHL, NICO, USL).

## License

Proprietary — All rights reserved.

## Author

**Emmanuel Mtera** — [@emt-tz](https://github.com/emt-tz)

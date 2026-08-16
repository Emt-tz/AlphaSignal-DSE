import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd
from datetime import date, datetime
import json
import logging

from config.settings import RAW_DATA_DIR, PROCESSED_DATA_DIR, MODELS_DIR
from src.ingestion.spreadsheet_loader import load_daily_data
from src.ingestion.dse_scraper import DSEScraper
from src.features.technical_indicators import add_all_features
from src.models.predictor import DSEPredictor
from src.signals.signal_generator import SignalGenerator
from src.portfolio.optimizer import PortfolioOptimizer

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("alphasignal")


def run_daily_pipeline():
    today = date.today()
    log.info(f"=== AlphaSignal Daily Pipeline — {today} ===")

    if today.weekday() >= 5:
        log.info("Market closed (weekend). Skipping.")
        return None

    log.info("Step 1: Scraping today's DSE data...")
    scraper = DSEScraper()
    new_data = scraper.fetch_price_list(today)
    if not new_data.empty:
        scraper.save_daily_data(new_data, today)
        log.info(f"  Scraped {len(new_data)} records")
    else:
        log.warning("  No new data from DSE — using existing dataset")

    log.info("Step 2: Loading historical data...")
    df = load_daily_data()
    log.info(f"  {len(df)} total records, {df['Symbol'].nunique()} symbols")

    log.info("Step 3: Computing features...")
    featured = add_all_features(df)

    log.info("Step 4: Running ML predictions...")
    predictor = DSEPredictor()
    if predictor.is_ready:
        log.info("  ML model loaded successfully")
    else:
        log.warning("  No trained model found — using rule-based signals only")

    log.info("Step 5: Generating signals...")
    gen = SignalGenerator(predictor=predictor)
    signaled = gen.generate_signals(featured)

    latest_date = signaled["Date"].max()
    today_signals = signaled[signaled["Date"] == latest_date]

    buy_signals = today_signals[today_signals["Signal"] == "BUY"].sort_values("Confidence", ascending=False)
    sell_signals = today_signals[today_signals["Signal"] == "SELL"].sort_values("Confidence", ascending=False)

    log.info(f"  BUY signals: {len(buy_signals)}")
    log.info(f"  SELL signals: {len(sell_signals)}")
    log.info(f"  HOLD: {len(today_signals[today_signals['Signal'] == 'HOLD'])}")

    log.info("Step 6: Optimizing portfolio...")
    optimizer = PortfolioOptimizer()
    allocations = optimizer.optimize(signaled)
    if allocations:
        log.info(f"  Recommended {len(allocations)} positions")
        for a in allocations:
            log.info(f"    {a.symbol}: {a.weight:.1%} (confidence: {a.confidence:.0%})")

    report = {
        "date": str(today),
        "generated_at": datetime.now().isoformat(),
        "market_summary": {
            "total_turnover": float(today_signals["Turnover"].sum()),
            "total_volume": int(today_signals["Volume"].sum()),
            "active_counters": int(len(today_signals[today_signals["Turnover"] > 0])),
            "total_bid": int(today_signals["Outstanding_Bid"].sum()),
            "total_offer": int(today_signals["Outstanding_Offer"].sum()),
        },
        "signals": {
            "buy": [
                {
                    "symbol": r["Symbol"],
                    "close": float(r["Close"]),
                    "confidence": round(float(r["Confidence"]), 3),
                    "reasons": r.get("Reasons", ""),
                }
                for _, r in buy_signals.iterrows()
            ],
            "sell": [
                {
                    "symbol": r["Symbol"],
                    "close": float(r["Close"]),
                    "confidence": round(float(r["Confidence"]), 3),
                    "reasons": r.get("Reasons", ""),
                }
                for _, r in sell_signals.iterrows()
            ],
        },
        "portfolio": [
            {
                "symbol": a.symbol,
                "weight": round(a.weight, 4),
                "confidence": round(a.confidence, 3),
                "sector": a.sector,
            }
            for a in allocations
        ],
    }

    reports_dir = PROCESSED_DATA_DIR / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_path = reports_dir / f"daily_{today.strftime('%Y%m%d')}.json"
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)
    log.info(f"Step 7: Report saved to {report_path}")

    log.info("=== Pipeline complete ===")
    return report


def format_telegram_message(report: dict) -> str:
    lines = [
        f"📊 *AlphaSignal DSE — {report['date']}*",
        "",
        "🟢 *BUY SIGNALS:*",
    ]

    for s in report["signals"]["buy"][:5]:
        lines.append(f"  • {s['symbol']} @ TZS {s['close']:,.0f} ({s['confidence']:.0%})")

    if not report["signals"]["buy"]:
        lines.append("  Hakuna BUY signals leo")

    lines.append("")
    lines.append("🔴 *SELL SIGNALS:*")

    for s in report["signals"]["sell"][:5]:
        lines.append(f"  • {s['symbol']} @ TZS {s['close']:,.0f} ({s['confidence']:.0%})")

    if not report["signals"]["sell"]:
        lines.append("  Hakuna SELL signals leo")

    lines.append("")
    lines.append("💼 *PORTFOLIO PICKS:*")
    for p in report["portfolio"][:5]:
        lines.append(f"  • {p['symbol']}: {p['weight']:.1%} ({p['sector']})")

    summary = report["market_summary"]
    bo = summary["total_bid"] / summary["total_offer"] if summary["total_offer"] > 0 else 0
    sentiment = "🟢 BULLISH" if bo > 1.2 else "🔴 BEARISH" if bo < 0.8 else "⚪ NEUTRAL"

    lines.extend([
        "",
        f"📈 Market: {sentiment} (B/O: {bo:.2f})",
        f"💰 Turnover: TZS {summary['total_turnover']:,.0f}",
        "",
        "_Powered by AlphaSignal DSE_",
    ])

    return "\n".join(lines)


if __name__ == "__main__":
    report = run_daily_pipeline()
    if report:
        print("\n" + format_telegram_message(report))

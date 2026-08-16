import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import requests
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime, date
from config.settings import RAW_DATA_DIR

DSE_URL = "https://www.dse.co.tz"
MARKET_DATA_URL = f"{DSE_URL}/market-data"
PRICE_LIST_URL = f"{DSE_URL}/content/price-list"


class DSEScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "AlphaSignal-DSE/1.0 (Market Research)"
        })

    def fetch_price_list(self, target_date: date = None) -> pd.DataFrame:
        if target_date is None:
            target_date = date.today()

        params = {"date": target_date.strftime("%Y-%m-%d")}

        try:
            resp = self.session.get(PRICE_LIST_URL, params=params, timeout=30)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"Failed to fetch DSE data: {e}")
            return pd.DataFrame()

        soup = BeautifulSoup(resp.text, "lxml")
        tables = soup.find_all("table")

        if not tables:
            print("No market data table found on page")
            return pd.DataFrame()

        rows = []
        table = tables[0]
        headers = [th.get_text(strip=True) for th in table.find_all("th")]

        for tr in table.find_all("tr")[1:]:
            cells = [td.get_text(strip=True) for td in tr.find_all("td")]
            if cells and len(cells) >= 5:
                rows.append(cells)

        if not rows:
            print(f"No data rows found for {target_date}")
            return pd.DataFrame()

        df = pd.DataFrame(rows)
        if headers and len(headers) == df.shape[1]:
            df.columns = headers

        df["Date"] = pd.to_datetime(target_date)
        return df

    def fetch_market_summary(self) -> dict:
        try:
            resp = self.session.get(MARKET_DATA_URL, timeout=30)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"Failed to fetch market summary: {e}")
            return {}

        soup = BeautifulSoup(resp.text, "lxml")

        summary = {}
        for item in soup.find_all("div", class_="market-data-item"):
            label = item.find("span", class_="label")
            value = item.find("span", class_="value")
            if label and value:
                summary[label.get_text(strip=True)] = value.get_text(strip=True)

        return summary

    def save_daily_data(self, df: pd.DataFrame, target_date: date = None):
        if df.empty:
            return
        if target_date is None:
            target_date = date.today()

        out_dir = RAW_DATA_DIR / "daily"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_file = out_dir / f"dse_{target_date.strftime('%Y%m%d')}.csv"
        df.to_csv(out_file, index=False)
        print(f"Saved {len(df)} rows to {out_file}")


def run_daily_scrape():
    scraper = DSEScraper()
    today = date.today()

    if today.weekday() >= 5:
        print(f"Market closed (weekend: {today.strftime('%A')})")
        return

    print(f"Scraping DSE data for {today}...")
    df = scraper.fetch_price_list(today)

    if not df.empty:
        scraper.save_daily_data(df, today)
        print(f"Successfully scraped {len(df)} records")
    else:
        print("No data available — market may be closed or site unreachable")


if __name__ == "__main__":
    run_daily_scrape()

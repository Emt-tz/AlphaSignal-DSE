const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function fetchAPI<T>(endpoint: string): Promise<T> {
  const res = await fetch(`${API_BASE}${endpoint}`, {
    next: { revalidate: 300 },
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export interface MarketSummary {
  date: string;
  total_turnover: number;
  total_volume: number;
  total_deals: number;
  total_bid: number;
  total_offer: number;
  bo_ratio: number;
  sentiment: string;
  active_counters: number;
}

export interface StockSignal {
  symbol: string;
  date: string;
  close: number;
  change_pct: number;
  signal: string;
  confidence: number;
  reasons: string;
  rsi: number | null;
  bo_ratio: number | null;
  volume_ratio: number | null;
  macd_hist: number | null;
}

export interface PortfolioPosition {
  symbol: string;
  weight: number;
  amount: number;
  confidence: number;
  sector: string;
}

export interface StockData {
  symbol: string;
  close: number;
  change_pct: number;
  mcap_b: number;
  sector: string;
}

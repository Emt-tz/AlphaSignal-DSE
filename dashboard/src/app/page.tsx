"use client";

import { useEffect, useState } from "react";
import type {
  MarketSummary,
  StockSignal,
  PortfolioPosition,
} from "@/lib/api";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function fmt(n: number) {
  return new Intl.NumberFormat("en-TZ").format(n);
}

function StatCard({
  label,
  value,
  sub,
}: {
  label: string;
  value: string;
  sub?: string;
}) {
  return (
    <div className="bg-[#141414] border border-[#262626] rounded-xl p-5">
      <p className="text-[#a3a3a3] text-sm">{label}</p>
      <p className="text-2xl font-bold mt-1">{value}</p>
      {sub && <p className="text-sm text-[#a3a3a3] mt-1">{sub}</p>}
    </div>
  );
}

function SignalBadge({ signal }: { signal: string }) {
  const color =
    signal === "BUY"
      ? "bg-green-900/50 text-green-400 border-green-800"
      : signal === "SELL"
      ? "bg-red-900/50 text-red-400 border-red-800"
      : "bg-neutral-800 text-neutral-400 border-neutral-700";
  return (
    <span className={`px-2 py-0.5 rounded text-xs font-medium border ${color}`}>
      {signal}
    </span>
  );
}

export default function Dashboard() {
  const [summary, setSummary] = useState<MarketSummary | null>(null);
  const [signals, setSignals] = useState<StockSignal[]>([]);
  const [portfolio, setPortfolio] = useState<PortfolioPosition[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<"all" | "buy" | "sell">("all");

  useEffect(() => {
    Promise.all([
      fetch(`${API}/market/summary`).then((r) => r.json()),
      fetch(`${API}/signals`).then((r) => r.json()),
      fetch(`${API}/portfolio/optimize?capital=10000000`).then((r) => r.json()),
    ])
      .then(([s, sig, p]) => {
        setSummary(s);
        setSignals(sig);
        setPortfolio(p);
        setLoading(false);
      })
      .catch((e) => {
        setError(e.message);
        setLoading(false);
      });
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin h-8 w-8 border-2 border-green-500 border-t-transparent rounded-full mx-auto" />
          <p className="mt-4 text-[#a3a3a3]">Loading market data...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <p className="text-red-400 text-lg">Connection Error</p>
          <p className="text-[#a3a3a3] mt-2">
            Start the API: <code className="bg-[#262626] px-2 py-1 rounded">uvicorn src.api.main:app --reload</code>
          </p>
        </div>
      </div>
    );
  }

  const filteredSignals =
    tab === "all"
      ? signals
      : signals.filter((s) => s.signal === tab.toUpperCase());

  const buyCount = signals.filter((s) => s.signal === "BUY").length;
  const sellCount = signals.filter((s) => s.signal === "SELL").length;

  return (
    <div className="min-h-screen p-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold">
            Alpha<span className="text-green-500">Signal</span> DSE
          </h1>
          <p className="text-[#a3a3a3] mt-1">
            Market Intelligence Dashboard — {summary?.date}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <span
            className={`px-3 py-1.5 rounded-full text-sm font-medium ${
              summary?.sentiment === "BULLISH"
                ? "bg-green-900/50 text-green-400"
                : summary?.sentiment === "BEARISH"
                ? "bg-red-900/50 text-red-400"
                : "bg-neutral-800 text-neutral-400"
            }`}
          >
            {summary?.sentiment === "BULLISH"
              ? "🟢"
              : summary?.sentiment === "BEARISH"
              ? "🔴"
              : "⚪"}{" "}
            {summary?.sentiment}
          </span>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
        <StatCard
          label="Total Turnover"
          value={`TZS ${fmt(summary?.total_turnover || 0)}`}
        />
        <StatCard
          label="B/O Ratio"
          value={summary?.bo_ratio?.toFixed(2) || "—"}
          sub={`Bid: ${fmt(summary?.total_bid || 0)} | Offer: ${fmt(summary?.total_offer || 0)}`}
        />
        <StatCard
          label="Active Counters"
          value={`${summary?.active_counters || 0} / 34`}
        />
        <StatCard
          label="Signals Today"
          value={`${buyCount} BUY / ${sellCount} SELL`}
          sub={`${signals.length - buyCount - sellCount} HOLD`}
        />
      </div>

      <div className="grid md:grid-cols-3 gap-6">
        {/* Signals Table */}
        <div className="md:col-span-2 bg-[#141414] border border-[#262626] rounded-xl p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold">Signals</h2>
            <div className="flex gap-1 bg-[#0a0a0a] rounded-lg p-1">
              {(["all", "buy", "sell"] as const).map((t) => (
                <button
                  key={t}
                  onClick={() => setTab(t)}
                  className={`px-3 py-1 rounded-md text-sm transition ${
                    tab === t
                      ? "bg-[#262626] text-white"
                      : "text-[#a3a3a3] hover:text-white"
                  }`}
                >
                  {t.toUpperCase()}
                </button>
              ))}
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-[#a3a3a3] border-b border-[#262626]">
                  <th className="text-left py-2 pr-4">Symbol</th>
                  <th className="text-right py-2 pr-4">Close</th>
                  <th className="text-right py-2 pr-4">Change</th>
                  <th className="text-center py-2 pr-4">Signal</th>
                  <th className="text-right py-2 pr-4">Confidence</th>
                  <th className="text-right py-2 pr-4">RSI</th>
                  <th className="text-right py-2">B/O</th>
                </tr>
              </thead>
              <tbody>
                {filteredSignals.map((s) => (
                  <tr
                    key={s.symbol}
                    className="border-b border-[#262626]/50 hover:bg-[#1a1a1a] transition"
                  >
                    <td className="py-2.5 pr-4 font-medium">{s.symbol}</td>
                    <td className="text-right pr-4">
                      {fmt(s.close)}
                    </td>
                    <td
                      className={`text-right pr-4 ${
                        s.change_pct > 0
                          ? "text-green-400"
                          : s.change_pct < 0
                          ? "text-red-400"
                          : ""
                      }`}
                    >
                      {(s.change_pct * 100).toFixed(1)}%
                    </td>
                    <td className="text-center pr-4">
                      <SignalBadge signal={s.signal} />
                    </td>
                    <td className="text-right pr-4">
                      {(s.confidence * 100).toFixed(0)}%
                    </td>
                    <td className="text-right pr-4 text-[#a3a3a3]">
                      {s.rsi?.toFixed(0) || "—"}
                    </td>
                    <td className="text-right text-[#a3a3a3]">
                      {s.bo_ratio?.toFixed(1) || "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Portfolio */}
        <div className="bg-[#141414] border border-[#262626] rounded-xl p-5">
          <h2 className="text-lg font-semibold mb-4">
            Recommended Portfolio
          </h2>
          <p className="text-[#a3a3a3] text-sm mb-4">
            Capital: TZS 10,000,000
          </p>

          {portfolio.length === 0 ? (
            <p className="text-[#a3a3a3] text-sm">
              No positions recommended today. Hold cash.
            </p>
          ) : (
            <div className="space-y-3">
              {portfolio.map((p) => (
                <div
                  key={p.symbol}
                  className="bg-[#0a0a0a] rounded-lg p-3 border border-[#262626]"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-medium">{p.symbol}</span>
                    <span className="text-green-400 font-medium">
                      {(p.weight * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div className="flex items-center justify-between mt-1 text-sm text-[#a3a3a3]">
                    <span>{p.sector}</span>
                    <span>TZS {fmt(p.amount)}</span>
                  </div>
                  <div className="mt-2 bg-[#262626] rounded-full h-1.5">
                    <div
                      className="bg-green-500 h-1.5 rounded-full"
                      style={{ width: `${p.confidence * 100}%` }}
                    />
                  </div>
                </div>
              ))}
              <div className="pt-2 border-t border-[#262626] text-sm text-[#a3a3a3]">
                Total allocated:{" "}
                {(portfolio.reduce((s, p) => s + p.weight, 0) * 100).toFixed(1)}
                %
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Footer */}
      <div className="mt-8 text-center text-[#a3a3a3] text-sm">
        <p>AlphaSignal DSE — Powered by AI Market Intelligence</p>
        <p className="mt-1">
          Built by Emmanuel Mtera | Data updates daily at 17:00 EAT
        </p>
      </div>
    </div>
  );
}

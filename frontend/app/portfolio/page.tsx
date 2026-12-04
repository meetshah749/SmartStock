"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  PieChart as PieChartIcon,
  Layers,
  RefreshCw,
} from "lucide-react";
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip } from "recharts";
import { useAuth } from "@/lib/auth-context";
import { API_BASE_URL } from "@/lib/api-config";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import { TradeModal } from "@/components/trading/TradeModal";
import { DataState } from "@/components/ui/DataState";
import { PortfolioRisk } from "@/components/market/PortfolioRisk";
import { VirtualOrderBook } from "@/components/trading/VirtualOrderBook";
import { ObservedPerformance } from "@/components/market/ObservedPerformance";
import { LegacyHoldingIdentity } from "@/components/trading/LegacyHoldingIdentity";
import { PageHeader, WorkspaceTabs } from "@/components/ui/Workspace";
import { PaperReset } from "@/components/trading/PaperReset";

interface HoldingItem {
  identity_status?: string;
  id: string;
  symbol: string;
  company_name: string;
  quantity: number;
  avg_buy_price_rupees: number;
  total_invested_rupees: number;
  current_price_rupees: number;
  current_value_rupees: number;
  unrealized_pnl_rupees: number;
  unrealized_pnl_percent: number;
  data_status?: string;
  source?: string;
}

interface PortfolioSummary {
  total_invested_rupees: number;
  current_value_rupees: number;
  unrealized_pnl_rupees: number;
  unrealized_pnl_percent: number;
  realized_pnl_rupees: number;
  wallet_balance_rupees: number;
  holdings_count: number;
  valuation_status?: string;
}

const money = (value: number) => value.toLocaleString("en-IN", { style: "currency", currency: "INR" });

const COLORS = ["#355D98", "#6E88AE", "#8E9CAC", "#475569", "#A9BBD4", "#64748B"];

function PortfolioContent() {
  const { accessToken } = useAuth();
  const [summary, setSummary] = useState<PortfolioSummary | null>(null);
  const [holdings, setHoldings] = useState<HoldingItem[]>([]);
  const [loading, setLoading] = useState(true);

  const [activeTrade, setActiveTrade] = useState<{
    symbol: string;
    companyName: string;
    price: number;
    currency: string;
    orderType: "buy" | "sell";
  } | null>(null);

  const fetchData = useCallback(() => {
    if (!accessToken) return;
    setLoading(true);

    Promise.all([
      fetch(`${API_BASE_URL}/api/v1/portfolio`, {
        headers: { Authorization: `Bearer ${accessToken}` },
      }).then((res) => (res.ok ? res.json() : null)),
      fetch(`${API_BASE_URL}/api/v1/portfolio/holdings`, {
        headers: { Authorization: `Bearer ${accessToken}` },
      }).then((res) => { if (!res.ok) throw new Error("Holdings unavailable"); return res.json(); }),
    ])
      .then(([sumData, holdData]) => {
        if (!sumData || !Array.isArray(holdData)) throw new Error("Portfolio unavailable");
        setSummary(sumData);
        setHoldings(holdData);
      })
      .catch(() => { setSummary(null); setHoldings([]); })
      .finally(() => setLoading(false));
  }, [accessToken]);

  useEffect(() => {
    void Promise.resolve().then(fetchData);
  }, [fetchData]);

  const pieData = holdings.map((h) => ({
    name: h.symbol,
    value: h.current_value_rupees,
  }));

  if (loading && !summary) return <DataState loading title="Loading your portfolio..." />;
  if (!summary) return <DataState title="Portfolio unavailable" description="Your balances and holdings could not be loaded. No substitute values are shown." onRetry={fetchData} />;

  return (
    <div className="space-y-8">
      
      <PageHeader title="Portfolio" description="Your holdings, cash and simulated investment results." action={
        <button onClick={fetchData} disabled={loading} className="secondary-button"><RefreshCw className="h-4 w-4" />{loading ? "Refreshing..." : "Refresh Quotes"}</button>
      } />
      <section aria-label="Portfolio summary" className="workspace-panel p-5 sm:p-6">
        <p className="eyebrow">Virtual funds only</p>
        <div className="mt-3 flex flex-wrap items-end gap-x-10 gap-y-5">
          <div><h2 className="text-xs text-txt-muted">Portfolio Net Worth</h2><p className="financial-value">{money(summary.current_value_rupees + summary.wallet_balance_rupees)}</p><p className="text-xs text-txt-muted">Includes {money(summary.wallet_balance_rupees)} cash</p></div>
          <dl className="flex flex-wrap gap-x-8 gap-y-4">
            <div><dt className="text-xs text-txt-muted">Total invested</dt><dd className="mt-1 font-numeric text-lg">{money(summary.total_invested_rupees)}</dd></div>
            <div><dt className="text-xs text-txt-muted">Unrealized P&amp;L</dt><dd className={`mt-1 font-numeric text-lg ${summary.unrealized_pnl_rupees >= 0 ? "text-financial-profit" : "text-financial-loss"}`}>{summary.unrealized_pnl_rupees >= 0 ? "+" : ""}{money(summary.unrealized_pnl_rupees)} <span className="text-xs">({summary.unrealized_pnl_percent}%)</span></dd></div>
            <div><dt className="text-xs text-txt-muted">Realized P&amp;L</dt><dd className={`mt-1 font-numeric text-lg ${summary.realized_pnl_rupees >= 0 ? "text-financial-profit" : "text-financial-loss"}`}>{summary.realized_pnl_rupees >= 0 ? "+" : ""}{money(summary.realized_pnl_rupees)}</dd></div>
          </dl>
        </div>
        <p className="mt-4 border-t border-border pt-3 text-xs text-txt-muted">{summary.holdings_count} active positions. Valuation: {summary.valuation_status || "Source status unavailable"}.</p>
      </section>
      <WorkspaceTabs label="Portfolio workspace" items={[
        {id: "holdings", label: "Holdings", content: <div className="space-y-6">
      {/* Main Grid: Allocation Chart & Holdings Table */}
      <div className={`grid grid-cols-1 gap-6 ${holdings.length ? "lg:grid-cols-3" : ""}`}>
        
        {/* Holdings Table */}
        <div className={`${holdings.length ? "lg:col-span-2" : ""} p-5 sm:p-6 rounded-xl bg-surface-card border border-border space-y-4 `}>
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-txt-primary flex items-center gap-2">
              <Layers className="w-5 h-5 text-brand-bright" /> Active Holdings
            </h2>
            <Link href="/stocks" className="text-xs font-semibold text-brand-bright hover:underline">
              Trade More Equities
            </Link>
          </div>

          {loading ? (
            <div className="py-8 text-center text-xs text-txt-muted animate-pulse">
              Loading active portfolio positions...
            </div>
          ) : holdings.length === 0 ? (
            <div className="py-12 text-center text-xs text-txt-muted space-y-3">
              <p>You do not have any active stock holdings in your virtual portfolio.</p>
              <Link
                href="/stocks"
                className="inline-block px-5 py-2 rounded-xl bg-brand-primary text-white font-bold text-xs"
              >
                Browse Equities & Place Virtual Order
              </Link>
            </div>
          ) : (
            <div className="overflow-x-auto" role="region" aria-label="Holdings table" tabIndex={0}>
              <table className="w-full min-w-[640px] text-left text-xs font-numeric">
                <thead>
                  <tr className="border-b border-border text-txt-muted text-xs uppercase">
                    <th className="pb-3 font-semibold">Stock</th>
                    <th className="pb-3 font-semibold">Qty</th>
                    <th className="pb-3 font-semibold">Avg Buy</th>
                    <th className="pb-3 font-semibold">Current</th>
                    <th className="pb-3 font-semibold">Unrealized P&L</th>
                    <th className="pb-3 font-semibold text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/50">
                  {holdings.map((h) => {
                    const isProfit = h.unrealized_pnl_rupees >= 0;
                    return (
                      <tr key={h.id} className="hover:bg-surface-elevated transition-colors">
                        <td className="py-3.5">
                          <Link href={`/stocks/${h.symbol}`} className="font-semibold text-txt-primary hover:text-brand-bright">
                            {h.symbol}
                          </Link>
                          <span className="block text-xs text-txt-muted truncate max-w-[120px]">
                            {h.company_name}
                          </span>
                        </td>
                        <td className="py-3.5 font-bold text-txt-primary">{h.quantity}</td>
                        <td className="py-3.5 text-txt-secondary">₹{h.avg_buy_price_rupees.toFixed(2)}</td>
                        <td className="py-3.5 font-bold text-txt-primary">₹{h.current_price_rupees.toFixed(2)}<span className="block text-xs font-normal text-txt-muted">{h.data_status || "Source status unavailable"}</span></td>
                        <td className="py-3.5">
                          <span
                            className={`font-bold ${
                              isProfit ? "text-financial-profit" : "text-financial-loss"
                            }`}
                          >
                            {isProfit ? "+" : ""}₹{h.unrealized_pnl_rupees.toFixed(2)} ({h.unrealized_pnl_percent}%)
                          </span>
                        </td>
                        <td className="py-3.5 text-right">
                          <div className="flex items-center justify-end gap-1.5">
                            <button
                              onClick={() =>
                                setActiveTrade({
                                  symbol: h.symbol,
                                  companyName: h.company_name,
                                  price: h.current_price_rupees,
                                  currency: "INR",
                                  orderType: "buy",
                                })
                              }
                              className="px-2.5 py-1 rounded bg-financial-profit/20 text-financial-profit font-bold text-xs"
                            >
                              Buy
                            </button>
                            <button
                              onClick={() =>
                                setActiveTrade({
                                  symbol: h.symbol,
                                  companyName: h.company_name,
                                  price: h.current_price_rupees,
                                  currency: "INR",
                                  orderType: "sell",
                                })
                              }
                              className="px-2.5 py-1 rounded bg-financial-loss/20 text-financial-loss font-bold text-xs"
                            >
                              Sell
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Allocation is meaningful only for actual positions. */}
        {!!pieData.length && <div className="p-6 rounded-xl bg-surface-card border border-border space-y-4  flex flex-col justify-between">
          <h2 className="text-base font-bold text-txt-primary flex items-center gap-2">
            <PieChartIcon className="w-5 h-5 text-ai-light" /> Asset Allocation
          </h2>

          {pieData.length > 0 ? (
            <div className="w-full h-56 relative">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%"
                    cy="50%"
                    innerRadius={50}
                    outerRadius={80}
                    paddingAngle={4}
                    dataKey="value"
                  >
                    {pieData.map((_, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "var(--bg-card)",
                      borderColor: "var(--border)",
                      borderRadius: "0.75rem",
                      fontSize: "12px",
                      color: "var(--text-primary)",
                    }}
                    formatter={(val: any) => [`₹${val.toFixed(2)}`, "Asset Value"]}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="py-12 text-center text-xs text-txt-muted">
              Place virtual trades to view asset allocation charts.
            </div>
          )}

          <ul className="space-y-2 text-sm">{pieData.map((row, index) => <li key={row.name} className="flex items-center justify-between gap-3"><span className="flex items-center gap-2"><span aria-hidden="true" className="h-2 w-2 rounded-full" style={{background: COLORS[index % COLORS.length]}} />{row.name}</span><span className="font-numeric">{money(row.value)}</span></li>)}</ul>
          <div className="p-3 rounded-lg bg-surface-elevated border border-border text-xs text-txt-muted leading-relaxed">
            Portfolio balances are simulated for education and virtual trading strategy testing.
          </div>
        </div>}

      </div>

          <LegacyHoldingIdentity holdings={holdings} onResolved={fetchData} />
        </div>},
        {id: "performance", label: "Performance", content: <ObservedPerformance />},
        {id: "risk", label: "Risk analysis", content: <PortfolioRisk />},
        {id: "trading", label: "Paper trading", content: <div className="space-y-6"><div className="flex flex-wrap items-center justify-between gap-3"><p className="text-sm text-txt-secondary">Simulated orders, reservations and execution history.</p><Link href="/stocks" className="secondary-button">Find a stock to trade</Link></div><VirtualOrderBook onFilled={fetchData} /><PaperReset onReset={fetchData} /></div>},
      ]} />

      {activeTrade && (
        <TradeModal
          symbol={activeTrade.symbol}
          companyName={activeTrade.companyName}
          price={activeTrade.price}
          currency={activeTrade.currency}
          orderType={activeTrade.orderType}
          onClose={() => setActiveTrade(null)}
          onSuccess={fetchData}
        />
      )}

    </div>
  );
}

export default function PortfolioPage() {
  return (
    <ProtectedRoute>
      <PortfolioContent />
    </ProtectedRoute>
  );
}

"use client";
import { useEffect, useState } from "react";
import { DataState } from "@/components/ui/DataState";
import { fetchMarketArray, formatMarketPrice } from "@/lib/market-client";

interface IndexData {
  symbol: string;
  name: string;
  price: number;
  change_percent: number | null;
  currency: string;
  data_status: string;
  source?: string;
  timestamp?: string;
}
function validIndex(value: unknown): value is IndexData {
  if (!value || typeof value !== "object") return false;
  const row = value as Record<string, unknown>;
  return (
    typeof row.symbol === "string" &&
    typeof row.name === "string" &&
    typeof row.currency === "string" &&
    typeof row.data_status === "string" &&
    typeof row.price === "number" &&
    Number.isFinite(row.price) &&
    (row.change_percent === null ||
      (typeof row.change_percent === "number" && Number.isFinite(row.change_percent)))
  );
}
export function MarketIndicesBar() {
  const [state, setState] = useState<{
    loading: boolean;
    error: string;
    indices: IndexData[];
  }>({ loading: true, error: "", indices: [] });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    fetchMarketArray(
      "/api/v1/stocks/indices",
      AbortSignal.any([controller.signal, AbortSignal.timeout(12000)]),
    )
      .then((rows) => {
        if (!rows.every(validIndex))
          throw new Error("The provider returned incomplete index data.");
        if (!controller.signal.aborted)
          setState({ loading: false, error: "", indices: rows });
      })
      .catch(() => {
        if (!controller.signal.aborted)
          setState({
            loading: false,
            error: "The market provider could not return valid index data.",
            indices: [],
          });
      });
    return () => controller.abort();
  }, [attempt]);
  const retry = () => {
    setState({ loading: true, error: "", indices: [] });
    setAttempt((value) => value + 1);
  };
  if (state.loading)
    return <DataState loading title="Loading market indices…" />;
  if (state.error)
    return (
      <DataState
        title="Market indices unavailable"
        description={state.error}
        onRetry={retry}
      />
    );
  if (!state.indices.length)
    return (
      <DataState
        title="No market indices available"
        description="The configured provider returned no indices. No substitute prices are shown."
        onRetry={retry}
      />
    );
  return (
    <section
      aria-label="Market indices"
      className="market-index-grid"
    >
      <div className="contents">
        {state.indices.map((index) => (
          <div key={index.symbol} className="market-index-cell min-w-0 px-4 py-4 sm:px-5">
            <p className="text-xs font-medium text-txt-secondary">
              {index.name}
            </p>
            <p className="mt-1 flex items-center gap-3 font-numeric">
              <span className="text-xl font-semibold tracking-tight">
                {formatMarketPrice(index.price, index.currency)}
              </span>
              <span
                className={`text-xs ${index.change_percent === null ? "text-txt-muted" : index.change_percent >= 0 ? "text-financial-profit" : "text-financial-loss"}`}
              >
                {index.change_percent === null ? "Change unavailable" : `${index.change_percent > 0 ? "+" : ""}${index.change_percent.toFixed(2)}%`}
              </span>
            </p>
            <p className="mt-1 text-xs text-txt-muted">
              {index.data_status}
              {index.source ? ` · ${index.source}` : ""}
              {index.timestamp && !Number.isNaN(Date.parse(index.timestamp))
                ? ` · ${new Date(index.timestamp).toLocaleString("en-IN", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", day: "2-digit", month: "short" })} IST`
                : ""}
            </p>
          </div>
        ))}
      </div>
    </section>
  );
}

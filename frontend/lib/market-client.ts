import { API_BASE_URL } from "./api-config";

export interface StockSearchResult {
  symbol: string;
  company_name: string;
  exchange: string;
  price: number | null;
  currency: string;
  change_percent: number | null;
  data_status: string;
}

export function isSearchResult(value: unknown): value is StockSearchResult {
  if (!value || typeof value !== "object") return false;
  const row = value as Record<string, unknown>;
  return (
    typeof row.symbol === "string" &&
    !!row.symbol &&
    typeof row.company_name === "string" &&
    typeof row.exchange === "string" &&
    typeof row.currency === "string" &&
    typeof row.data_status === "string" &&
    (row.price === null ||
      (typeof row.price === "number" && Number.isFinite(row.price))) &&
    (row.change_percent === null ||
      (typeof row.change_percent === "number" &&
        Number.isFinite(row.change_percent)))
  );
}

const arrayCache = new Map<string, { expires: number; data: unknown[] }>();
const arrayFlights = new Map<string, Promise<unknown[]>>();
export async function fetchMarketArray(
  path: string,
  signal: AbortSignal,
): Promise<unknown[]> {
  signal.throwIfAborted();
  const cached = arrayCache.get(path);
  if (cached && cached.expires > Date.now()) return cached.data;
  let flight = arrayFlights.get(path);
  if (!flight) {
    flight = loadMarketArray(path).finally(() => arrayFlights.delete(path));
    arrayFlights.set(path, flight);
  }
  const data = await flight;
  signal.throwIfAborted();
  return data;
}

async function loadMarketArray(path: string): Promise<unknown[]> {
  // A component unmount must not cancel another component's identical request.
  const response = await fetch(`${API_BASE_URL}${path}`, { signal: AbortSignal.timeout(12000) });
  if (!response.ok)
    throw new Error("Market data is unavailable. Please try again.");
  const data: unknown = await response.json();
  if (!Array.isArray(data))
    throw new Error("The market provider returned an invalid response.");
  // Search retries must remain fresh, and malformed arrays must not poison the
  // cache before component-level validation has a chance to report the error.
  if (path === "/api/v1/stocks/indices" && data.length && data.every(value => {
    if (!value || typeof value !== "object") return false;
    const row = value as Record<string, unknown>;
    return typeof row.symbol === "string" && typeof row.name === "string" && typeof row.currency === "string" && typeof row.data_status === "string" && typeof row.price === "number" && Number.isFinite(row.price) && typeof row.change_percent === "number" && Number.isFinite(row.change_percent);
  })) arrayCache.set(path, { expires: Date.now() + 30000, data });
  while (arrayCache.size > 64) arrayCache.delete(arrayCache.keys().next().value!);
  return data;
}

export function formatMarketPrice(price: number | null, currency: string) {
  if (price === null || !Number.isFinite(price)) return "Unavailable";
  try {
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency,
      maximumFractionDigits: 2,
    }).format(price);
  } catch {
    return `${currency} ${price.toFixed(2)}`;
  }
}

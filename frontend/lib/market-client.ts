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

export async function fetchMarketArray(
  path: string,
  signal: AbortSignal,
): Promise<unknown[]> {
  const response = await fetch(`${API_BASE_URL}${path}`, { signal });
  if (!response.ok)
    throw new Error("Market data is unavailable. Please try again.");
  const data: unknown = await response.json();
  if (!Array.isArray(data))
    throw new Error("The market provider returned an invalid response.");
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

import { API_BASE_URL } from "./api-config";

export interface WatchlistMember {
  id: string;
  instrument: { id: string; symbol: string; exchange: string; company_name: string; isin: string | null; metadata_source: string };
}
export interface Watchlist { id: string; name: string; items: WatchlistMember[]; }

export async function watchlistRequest<T>(token: string, path = "", method = "GET", body?: unknown): Promise<T> {
  const response = await fetch(`${API_BASE_URL}/api/v1/watchlists${path}`, {
    method, headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (response.status === 204) return undefined as T;
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "The watchlist could not be updated.");
  return data as T;
}

/**
 * Centralized API configuration and URL resolution for SmartStock AI.
 * Uses NEXT_PUBLIC_API_URL when set, falling back to local backend gateway http://localhost:8000.
 */

export const API_BASE_URL =
  (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/+$/, "");

export function getApiUrl(path: string): string {
  const cleanPath = path.startsWith("/") ? path : `/${path}`;
  return `${API_BASE_URL}${cleanPath}`;
}

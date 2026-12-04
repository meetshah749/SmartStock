/**
 * Centralized API configuration and URL resolution for SmartStock AI.
 * Relative URLs use the fixed-upstream Next server proxy. Explicit public API
 * origins remain supported when a deployment configures matching backend CORS.
 */

export const API_BASE_URL =
  (process.env.NEXT_PUBLIC_API_URL || "").replace(/\/+$/, "");


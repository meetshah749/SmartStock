/**
 * Centralized API configuration and URL resolution for SmartStock AI.
 * Relative URLs use the fixed-upstream Next server proxy. Explicit public API
 * origins remain supported when a deployment configures matching backend CORS.
 */

// Browser sessions use same-origin HttpOnly cookies. Server-to-server and direct
// bearer API clients may still call FastAPI; no browser JWT is sent off-origin.
export const API_BASE_URL = "";


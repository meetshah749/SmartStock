"use client";
import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";

export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_verified: boolean;
  is_admin: boolean;
  created_at: string;
  wallet_balance_paise: number;
  wallet_balance_rupees: number;
}

interface AuthContextType {
  user: User | null;
  /** Non-secret session indicator for existing request helpers. The proxy supplies the JWT. */
  accessToken: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  registerUser: (data: Record<string, unknown>) => Promise<void>;
  logout: () => Promise<void>;
  refreshSession: () => Promise<void>;
}
const AuthContext = createContext<AuthContextType | undefined>(undefined);

async function currentSession(signal?: AbortSignal): Promise<User | null> {
  const response = await fetch("/api/v1/auth/me", { cache: "no-store", signal });
  if (response.ok) return response.json();
  if (response.status === 401 && response.headers.get("X-Session-Refresh-Available") === "1") {
    const refreshed = await fetch("/api/v1/auth/refresh", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}", signal });
    if (refreshed.ok) return (await refreshed.json()).user;
  }
  if (response.status !== 401) throw new Error("Your session could not be verified. Retry when the API is available.");
  return null;
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [sessionError, setSessionError] = useState("");
  const epoch = useRef(0);
  useEffect(() => {
    const controller = new AbortController(); const generation = epoch.current;
    // One-way security migration: old persistent browser tokens are discarded.
    for (const key of ["smartstock_access_token", "smartstock_refresh_token", "smartstock_user"]) localStorage.removeItem(key);
    void currentSession(controller.signal).then(value => { if (!controller.signal.aborted && generation === epoch.current) setUser(value); }).catch(() => { if (!controller.signal.aborted) setSessionError("Your session could not be verified. Retry when the API is available."); }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, []);
  const authenticate = async (path: string, payload: Record<string, unknown>) => {
    const generation = ++epoch.current;
    const response = await fetch(`/api/v1/auth/${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload), signal: AbortSignal.timeout(30000) });
    const data = await response.json();
    if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Authentication failed");
    setSessionError("");
    if (generation === epoch.current) setUser(data.user);
  };
  const login = async (email: string, password: string) => authenticate("login", { email: email.trim().toLowerCase(), password });
  const registerUser = async (payload: Record<string, unknown>) => authenticate("register", { ...payload, email: typeof payload.email === "string" ? payload.email.trim().toLowerCase() : payload.email });
  const logout = async () => {
    ++epoch.current;
    try { const response = await fetch("/api/v1/auth/logout", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}", signal: AbortSignal.timeout(15000) }); setSessionError(response.ok ? "" : "Signed out locally. Server-side revocation could not be confirmed."); }
    catch { setSessionError("Sign-out could not reach the API. Retry when it is available."); }
    finally { setUser(null); }
  };
  const refreshSession = useCallback(async () => {
    const generation = epoch.current;
    const value = await currentSession(AbortSignal.timeout(20000));
    setSessionError("");
    if (generation === epoch.current) setUser(value);
  }, []);
  return <AuthContext.Provider value={{ user, accessToken: user ? `cookie-session:${user.id}` : null, loading, login, registerUser, logout, refreshSession }}>{sessionError && <div role="alert" className="m-3 rounded-md border border-border p-3 text-sm">{sessionError}<button className="ml-3 underline" onClick={() => { void refreshSession().catch(() => setSessionError("Session unavailable. Retry when the API is available.")); }}>Retry session</button></div>}{children}</AuthContext.Provider>;
}
export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within an AuthProvider");
  return context;
}

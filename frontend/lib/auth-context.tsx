"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { API_BASE_URL } from "@/lib/api-config";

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
  accessToken: string | null;
  loading: boolean;
  login: (email: string, pass: string) => Promise<void>;
  registerUser: (data: any) => Promise<void>;
  logout: () => Promise<void>;
  refreshSession: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  // Restore session from server using /api/v1/auth/me on mount
  useEffect(() => {
    let isMounted = true;

    async function restoreSession() {
      const storedToken = localStorage.getItem("smartstock_access_token");
      const storedUser = localStorage.getItem("smartstock_user");
      const storedRefresh = localStorage.getItem("smartstock_refresh_token");

      if (!storedToken) {
        if (isMounted) setLoading(false);
        return;
      }

      // Optimistically restore cached state
      if (storedUser) {
        try {
          setUser(JSON.parse(storedUser));
          setAccessToken(storedToken);
        } catch {
          // ignore corrupted json
        }
      }

      try {
        // Validate with server via /api/v1/auth/me
        const res = await fetch(`${API_BASE_URL}/api/v1/auth/me`, {
          headers: {
            Authorization: `Bearer ${storedToken}`,
          },
        });

        if (res.ok) {
          const freshUser = await res.json();
          if (isMounted) {
            setUser(freshUser);
            setAccessToken(storedToken);
            localStorage.setItem("smartstock_user", JSON.stringify(freshUser));
          }
        } else if (res.status === 401 && storedRefresh) {
          // Token expired, attempt refresh
          const refreshRes = await fetch(`${API_BASE_URL}/api/v1/auth/refresh`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ refresh_token: storedRefresh }),
          });

          if (refreshRes.ok) {
            const data = await refreshRes.json();
            if (isMounted) {
              setAccessToken(data.access_token);
              setUser(data.user);
              localStorage.setItem("smartstock_access_token", data.access_token);
              localStorage.setItem("smartstock_refresh_token", data.refresh_token);
              localStorage.setItem("smartstock_user", JSON.stringify(data.user));
            }
          } else {
            // Refresh token invalid or revoked -> clear session
            if (isMounted) {
              setUser(null);
              setAccessToken(null);
              localStorage.removeItem("smartstock_access_token");
              localStorage.removeItem("smartstock_refresh_token");
              localStorage.removeItem("smartstock_user");
            }
          }
        } else if (res.status === 401) {
          if (isMounted) {
            setUser(null);
            setAccessToken(null);
            localStorage.removeItem("smartstock_access_token");
            localStorage.removeItem("smartstock_refresh_token");
            localStorage.removeItem("smartstock_user");
          }
        }
      } catch {
        // Network error during server validation: keep optimistic cached user
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    }

    restoreSession();

    return () => {
      isMounted = false;
    };
  }, []);

  const login = async (email: string, pass: string) => {
    const res = await fetch(`${API_BASE_URL}/api/v1/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: email.trim().toLowerCase(), password: pass }),
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Login failed");
    }

    const data = await res.json();
    setAccessToken(data.access_token);
    setUser(data.user);
    localStorage.setItem("smartstock_access_token", data.access_token);
    localStorage.setItem("smartstock_refresh_token", data.refresh_token);
    localStorage.setItem("smartstock_user", JSON.stringify(data.user));
  };

  const registerUser = async (payload: any) => {
    const normalizedPayload = {
      ...payload,
      email: payload.email ? payload.email.trim().toLowerCase() : payload.email,
    };

    const res = await fetch(`${API_BASE_URL}/api/v1/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(normalizedPayload),
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Registration failed");
    }

    const data = await res.json();
    setAccessToken(data.access_token);
    setUser(data.user);
    localStorage.setItem("smartstock_access_token", data.access_token);
    localStorage.setItem("smartstock_refresh_token", data.refresh_token);
    localStorage.setItem("smartstock_user", JSON.stringify(data.user));
  };

  const logout = async () => {
    const refreshToken = localStorage.getItem("smartstock_refresh_token");
    if (refreshToken) {
      try {
        await fetch(`${API_BASE_URL}/api/v1/auth/logout`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ refresh_token: refreshToken }),
        });
      } catch {
        // Silent catch for logout network errors
      }
    }
    setUser(null);
    setAccessToken(null);
    localStorage.removeItem("smartstock_access_token");
    localStorage.removeItem("smartstock_refresh_token");
    localStorage.removeItem("smartstock_user");
  };

  const refreshSession = async () => {
    const storedAccess = localStorage.getItem("smartstock_access_token");
    if (storedAccess) {
      try {
        const current = await fetch(`${API_BASE_URL}/api/v1/auth/me`, {
          headers: { Authorization: `Bearer ${storedAccess}` }, signal: AbortSignal.timeout(15000),
        });
        if (current.ok) {
          const currentUser = await current.json();
          setUser(currentUser);
          localStorage.setItem("smartstock_user", JSON.stringify(currentUser));
          return;
        }
        if (current.status !== 401) return;
      } catch { return; }
    }
    const storedRefresh = localStorage.getItem("smartstock_refresh_token");
    if (!storedRefresh) return;

    try {
      const res = await fetch(`${API_BASE_URL}/api/v1/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: storedRefresh }),
      });

      if (res.ok) {
        const data = await res.json();
        setAccessToken(data.access_token);
        setUser(data.user);
        localStorage.setItem("smartstock_access_token", data.access_token);
        localStorage.setItem("smartstock_refresh_token", data.refresh_token);
        localStorage.setItem("smartstock_user", JSON.stringify(data.user));
      } else {
        await logout();
      }
    } catch {
      // Keep offline cache if server temporarily unavailable
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        accessToken,
        loading,
        login,
        registerUser,
        logout,
        refreshSession,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}

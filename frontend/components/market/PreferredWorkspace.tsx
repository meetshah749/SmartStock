"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { researchRequest } from "@/lib/research-api";

export function PreferredWorkspace() {
  const { accessToken } = useAuth(); const [view, setView] = useState("overview");
  useEffect(() => { if (accessToken) void researchRequest<{ home_view: string }>("/documents/preferences", accessToken).then(value => setView(value.home_view)).catch(() => {}); }, [accessToken]);
  return view === "overview" ? null : <Link href={view === "portfolio" ? "/portfolio" : "/watchlists"} className="inline-block rounded-md border border-border px-4 py-2 text-sm">Open your preferred {view} workspace</Link>;
}

import { NextRequest, NextResponse } from "next/server";
import { createHash } from "node:crypto";

export const dynamic = "force-dynamic";
const MAX_BODY_BYTES = 1024 * 1024;
type Rotation = { status: number; data: Record<string, unknown> };
const rotations = new Map<string, { expires: number; pending: Promise<Rotation> }>();
async function rotate(token: string, base: URL): Promise<Rotation> {
  const key = createHash("sha256").update(token).digest("hex");
  const existing = rotations.get(key);
  if (existing && existing.expires > Date.now()) return existing.pending;
  for (const [entry, value] of rotations) if (value.expires <= Date.now()) rotations.delete(entry);
  if (rotations.size >= 1000) throw new Error("Session rotation capacity reached");
  const pending = fetch(new URL("/api/v1/auth/refresh", base), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh_token: token }), cache: "no-store", redirect: "manual", signal: AbortSignal.timeout(15000) }).then(async response => ({ status: response.status, data: await response.json() }));
  rotations.set(key, { expires: Date.now() + 5000, pending });
  return pending;
}

async function proxy(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const { path } = await context.params;
  const route = path.join("/");
  const mutation = !["GET", "HEAD"].includes(request.method);
  const origin = request.headers.get("origin");
  let sameOrigin = true;
  if (origin) {
    try {
      const parsed = new URL(origin);
      // Next may normalize its internal URL to localhost. The browser-controlled
      // Origin must match the actual HTTP Host; forwarded host headers are ignored.
      sameOrigin = ["http:", "https:"].includes(parsed.protocol) && parsed.host === request.headers.get("host");
      if (process.env.SMARTSTOCK_PUBLIC_ORIGIN) sameOrigin = origin === new URL(process.env.SMARTSTOCK_PUBLIC_ORIGIN).origin;
    } catch { sameOrigin = false; }
  }
  if (mutation && (!sameOrigin || request.headers.get("sec-fetch-site") === "cross-site")) {
    return Response.json({ detail: "Cross-origin mutations are forbidden." }, { status: 403 });
  }
  const base = process.env.BACKEND_API_URL || "http://127.0.0.1:8000";
  const upstream = new URL(base);
  if (!["http:", "https:"].includes(upstream.protocol) || upstream.username || upstream.password) {
    return Response.json({ detail: "The API upstream is not configured correctly." }, { status: 502 });
  }
  // Encode each segment rather than allowing a client-supplied host or path escape.
  if (path.some(part => !part || part === "." || part === ".." || /[\\/\x00-\x1f]/.test(part))) {
    return Response.json({ detail: "Invalid API path." }, { status: 400 });
  }
  upstream.pathname = `/api/v1/${path.map(encodeURIComponent).join("/")}`;
  upstream.search = request.nextUrl.search;
  const headers = new Headers({ Accept: "application/json" });
  for (const name of ["authorization", "content-type", "idempotency-key"]) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }
  const access = request.cookies.get("smartstock_session")?.value;
  const refresh = request.cookies.get("smartstock_refresh")?.value;
  const cookieOptions = { httpOnly: true, sameSite: "strict" as const, secure: process.env.SMARTSTOCK_PUBLIC_ORIGIN ? new URL(process.env.SMARTSTOCK_PUBLIC_ORIGIN).protocol === "https:" : request.nextUrl.protocol === "https:", path: "/api/v1" };
  const sessionIndicator = headers.get("authorization") === "Bearer cookie-session" || headers.get("authorization")?.startsWith("Bearer cookie-session:");
  const cookieAuth = !headers.has("authorization") || !!sessionIndicator;
  if (access && cookieAuth) headers.set("authorization", `Bearer ${access}`);
  else if (sessionIndicator) headers.delete("authorization");
  let body: ArrayBuffer | undefined;
  if (!["GET", "HEAD"].includes(request.method)) {
    if (Number(request.headers.get("content-length")) > MAX_BODY_BYTES) {
      return Response.json({ detail: "Request body is too large." }, { status: 413 });
    }
    body = await request.arrayBuffer();
    if (body.byteLength > MAX_BODY_BYTES) return Response.json({ detail: "Request body is too large." }, { status: 413 });
    if (["auth/refresh", "auth/logout"].includes(route) && refresh) {
      headers.set("content-type", "application/json");
      body = new TextEncoder().encode(JSON.stringify({ refresh_token: refresh })).buffer;
    }
  }
  try {
    let rotated: Rotation | undefined;
    let response: Response;
    if (route === "auth/refresh" && refresh) {
      rotated = await rotate(refresh, upstream);
      response = Response.json(rotated.data, { status: rotated.status });
    } else response = await fetch(upstream, {
      method: request.method, headers, body, cache: "no-store",
      redirect: "manual", signal: AbortSignal.any([request.signal, AbortSignal.timeout(90000)]),
    });
    if (response.status === 401 && cookieAuth && refresh && (!route.startsWith("auth/") || route === "auth/me")) {
      rotated = await rotate(refresh, upstream);
      if (rotated.status === 200) {
        headers.set("authorization", `Bearer ${rotated.data.access_token}`);
        response = await fetch(upstream, { method: request.method, headers, body, cache: "no-store", redirect: "manual", signal: AbortSignal.any([request.signal, AbortSignal.timeout(90000)]) });
      } else response = Response.json(rotated.data, { status: rotated.status });
    }
    const responseHeaders = new Headers({ "Cache-Control": "no-store" });
    responseHeaders.set("X-Session-Refresh-Available", refresh ? "1" : "0");
    for (const name of ["content-type", "content-disposition", "retry-after"]) {
      const value = response.headers.get(name);
      if (value) responseHeaders.set(name, value);
    }
    const sessionRoute = ["auth/login", "auth/register", "auth/refresh"].includes(route);
    let result: NextResponse;
    if (sessionRoute && response.ok) {
      const data = await response.json();
      const accessToken = data.access_token; const refreshToken = data.refresh_token;
      delete data.access_token; delete data.refresh_token;
      result = NextResponse.json(data, { status: response.status, headers: responseHeaders });
      const options = cookieOptions;
      result.cookies.set("smartstock_session", accessToken, { ...options, maxAge: 3600 });
      result.cookies.set("smartstock_refresh", refreshToken, { ...options, maxAge: 30 * 86400 });
    } else {
      result = new NextResponse(response.body, { status: response.status, headers: responseHeaders });
    }
    if (!sessionRoute && rotated?.status === 200) {
      const options = cookieOptions;
      result.cookies.set("smartstock_session", String(rotated.data.access_token), { ...options, maxAge: 3600 });
      result.cookies.set("smartstock_refresh", String(rotated.data.refresh_token), { ...options, maxAge: 30 * 86400 });
    }
    if (route === "auth/logout" || route === "auth/refresh" && !response.ok || rotated?.status === 401 || rotated?.status === 403) {
      for (const name of ["smartstock_session", "smartstock_refresh"]) result.cookies.set(name, "", { httpOnly: true, sameSite: "strict", path: "/api/v1", maxAge: 0 });
    }
    return result;
  } catch (cause) {
    const result = NextResponse.json({ detail: "The backend API is unavailable. Please try again." }, { status: cause instanceof Error && cause.name === "TimeoutError" ? 504 : 502 });
    if (route === "auth/logout") for (const name of ["smartstock_session", "smartstock_refresh"]) result.cookies.set(name, "", { httpOnly: true, sameSite: "strict", path: "/api/v1", maxAge: 0 });
    return result;
  }
}

export { proxy as GET, proxy as POST, proxy as PUT, proxy as PATCH, proxy as DELETE, proxy as HEAD };

import { NextRequest } from "next/server";

export const dynamic = "force-dynamic";
const MAX_BODY_BYTES = 1024 * 1024;

async function proxy(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const { path } = await context.params;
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
  let body: ArrayBuffer | undefined;
  if (!["GET", "HEAD"].includes(request.method)) {
    if (Number(request.headers.get("content-length")) > MAX_BODY_BYTES) {
      return Response.json({ detail: "Request body is too large." }, { status: 413 });
    }
    body = await request.arrayBuffer();
    if (body.byteLength > MAX_BODY_BYTES) return Response.json({ detail: "Request body is too large." }, { status: 413 });
  }
  try {
    const response = await fetch(upstream, {
      method: request.method, headers, body, cache: "no-store",
      redirect: "manual", signal: AbortSignal.any([request.signal, AbortSignal.timeout(90000)]),
    });
    const responseHeaders = new Headers({ "Cache-Control": "no-store" });
    for (const name of ["content-type", "content-disposition", "retry-after"]) {
      const value = response.headers.get(name);
      if (value) responseHeaders.set(name, value);
    }
    return new Response(response.body, { status: response.status, headers: responseHeaders });
  } catch (cause) {
    return Response.json({ detail: "The backend API is unavailable. Please try again." }, { status: cause instanceof Error && cause.name === "TimeoutError" ? 504 : 502 });
  }
}

export { proxy as GET, proxy as POST, proxy as PUT, proxy as PATCH, proxy as DELETE, proxy as HEAD };

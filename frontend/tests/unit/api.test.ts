import { afterEach, describe, expect, it, vi } from "vitest";
import { probeBackend } from "../../src/lib/api/backend";
import { fetchBackendStatus } from "../../src/lib/api/client";
import { parseBackendStatus } from "../../src/lib/api/contracts";

const health = { status: "ok", service: "marketpulse-api" };
const ready = { status: "ready", scope: "service_only", dependencies: {} };
const unavailable = { status: "unavailable", reason: "invalid_response" };
function transport(body: unknown = ready, status = 200) {
  return vi.fn<typeof fetch>().mockImplementation(async input =>
    Response.json(String(input).endsWith("/health") ? health : body, {
      status: String(input).endsWith("/health") ? 200 : status,
    }));
}
afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); });

describe("server health boundary", () => {
  it("uses fixed endpoints without credentials, caching or redirects", async () => {
    const fetcher = transport();
    expect(await probeBackend("http://127.0.0.1:8000", fetcher)).toEqual({ status: "connected", scope: "service_only" });
    expect(fetcher.mock.calls.map(([url]) => String(url))).toEqual(["http://127.0.0.1:8000/health", "http://127.0.0.1:8000/ready"]);
    for (const [, options] of fetcher.mock.calls) {
      expect(options).toMatchObject({ cache: "no-store", redirect: "error", credentials: "omit" });
      expect(options?.signal).toBeInstanceOf(AbortSignal);
      expect(options?.headers).toEqual({ Accept: "application/json" });
    }
  });
  it.each(["invalid", "http://public.example", "file:///private", "https://user:password@example.test", "http://localhost:8000/path", "http://localhost:8000?token=private", "https://example.test/#private", ""])("rejects unsafe configuration %s without fetching", async url => {
    const fetcher = transport();
    expect(await probeBackend(url, fetcher)).toEqual({ status: "unavailable", reason: "configuration" });
    expect(fetcher).not.toHaveBeenCalled();
  });
  it("reports required dependency readiness without forwarding extra fields", async () => {
    const fetcher = transport({ ...ready, scope: "required_dependencies", dependencies: { database: { status: "ready", reason: null } }, secret: "SYNTHETIC_SECRET" });
    expect(await probeBackend("http://localhost:8000", fetcher)).toEqual({ status: "connected", scope: "required_dependencies" });
  });
  it("reports missing dependency safely", async () => {
    const fetcher = transport({ status: "not_ready", scope: "required_dependencies", dependencies: { redis: { status: "unavailable", reason: "check_not_registered" } }, exception: "SYNTHETIC_SECRET" }, 503);
    expect(await probeBackend("http://localhost:8000", fetcher)).toEqual({ status: "degraded", reason: "not_ready" });
  });
  it.each([
    null, [], { ...ready, scope: "unknown" }, { ...ready, scope: ["service_only"] }, { ...ready, dependencies: [] },
    { ...ready, scope: "required_dependencies" },
    { ...ready, scope: "required_dependencies", dependencies: { unknown: { status: "ready" } } },
    { ...ready, scope: "required_dependencies", dependencies: { redis: { status: "unavailable", reason: "check_failed" } } },
    { ...ready, status: "not_ready" },
  ])("rejects malformed or inconsistent readiness %#", async body => {
    expect(await probeBackend("http://localhost:8000", transport(body))).toEqual(unavailable);
  });
  it("rejects a non-MarketPulse health response", async () => {
    const fetcher = vi.fn<typeof fetch>().mockImplementation(async () => Response.json({ status: "ok", service: "other" }));
    expect(await probeBackend("http://localhost:8000", fetcher)).toEqual(unavailable);
  });
  it("redacts connection exceptions", async () => {
    const fetcher = vi.fn<typeof fetch>().mockRejectedValue(new Error("SYNTHETIC_BACKEND_SECRET"));
    expect(await probeBackend("http://localhost:8000", fetcher)).toEqual({ status: "unavailable", reason: "connection" });
  });
  it("aborts slow requests with the three-second deadline", async () => {
    const deadline = AbortSignal.timeout(10);
    const spy = vi.spyOn(AbortSignal, "timeout").mockReturnValue(deadline);
    const fetcher = vi.fn<typeof fetch>().mockImplementation((_input, options) => new Promise((_resolve, reject) => {
      options?.signal?.addEventListener("abort", () => reject(new Error("SYNTHETIC_SECRET")), { once: true });
    }));
    expect(await probeBackend("http://localhost:8000", fetcher)).toEqual({ status: "unavailable", reason: "connection" });
    expect(spy).toHaveBeenCalledWith(3000);
  });
  it("rejects upstream HTTP errors and malformed JSON safely", async () => {
    expect(await probeBackend("http://localhost:8000", transport(ready, 500))).toEqual(unavailable);
    const fetcher = vi.fn<typeof fetch>().mockImplementation(async () => new Response("SYNTHETIC_SECRET", { status: 200 }));
    expect(await probeBackend("http://localhost:8000", fetcher)).toEqual(unavailable);
  });
  it("caps each backend body at 16 KiB", async () => {
    const fetcher = transport({ ...ready, ignored: "x".repeat(17000) });
    expect(await probeBackend("http://localhost:8000", fetcher)).toEqual(unavailable);
  });
});

describe("browser boundary", () => {
  it("strips unknown fields and rejects unknown states", () => {
    expect(parseBackendStatus({ status: "connected", scope: "service_only", secret: "PRIVATE" })).toEqual({ status: "connected", scope: "service_only" });
    expect(parseBackendStatus({ status: "unavailable", reason: "PRIVATE" })).toBeNull();
    expect(parseBackendStatus(null)).toBeNull();
  });
  it("uses only the same-origin endpoint and accepts safe 503 payloads", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(Response.json({ status: "degraded", reason: "not_ready" }, { status: 503 }));
    vi.stubGlobal("fetch", fetcher);
    const signal = new AbortController().signal;
    expect(await fetchBackendStatus(signal)).toEqual({ status: "degraded", reason: "not_ready" });
    expect(fetcher).toHaveBeenCalledWith("/api/backend-status", { signal, cache: "no-store", credentials: "omit" });
  });
  it.each([200, 502])("rejects contradictory/error HTTP %i", async status => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json({ status: "unavailable", reason: "connection" }, { status })));
    await expect(fetchBackendStatus(new AbortController().signal)).rejects.toThrow();
  });
});

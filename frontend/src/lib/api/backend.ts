import { isRecord, type BackendStatus } from "./contracts";

class InvalidResponse extends Error {}

async function readSmallJson(response: Response): Promise<unknown> {
  if (!response.body) throw new InvalidResponse();
  const reader = response.body.getReader();
  const chunks: Uint8Array[] = [];
  let length = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      length += value.byteLength;
      if (length > 16384) throw new InvalidResponse();
      chunks.push(value);
    }
    const bytes = new Uint8Array(length);
    let offset = 0;
    for (const chunk of chunks) { bytes.set(chunk, offset); offset += chunk.byteLength; }
    try { return JSON.parse(new TextDecoder().decode(bytes)) as unknown; }
    catch { throw new InvalidResponse(); }
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}

// Pure transport with injected configuration; the server-only entry owns env access.
export async function probeBackend(baseUrl: string, fetcher: typeof fetch = fetch): Promise<BackendStatus> {
  let base: URL;
  try {
    base = new URL(baseUrl);
    const loopback = ["localhost", "127.0.0.1", "[::1]"].includes(base.hostname);
    if (!(base.protocol === "https:" || (base.protocol === "http:" && loopback)) ||
        base.username || base.password || base.search || base.hash || base.pathname !== "/") throw new Error();
  } catch { return { status: "unavailable", reason: "configuration" }; }

  try {
    const options: RequestInit = { cache: "no-store", redirect: "error", credentials: "omit", signal: AbortSignal.timeout(3000), headers: { Accept: "application/json" } };
    const [health, ready] = await Promise.all([
      fetcher(new URL("/health", base), options), fetcher(new URL("/ready", base), options),
    ]);
    if (health.status !== 200 || ![200, 503].includes(ready.status))
      return { status: "unavailable", reason: "invalid_response" };
    const [healthBody, readyBody] = await Promise.all([readSmallJson(health), readSmallJson(ready)]);
    if (!isRecord(healthBody) || healthBody.status !== "ok" || healthBody.service !== "marketpulse-api" ||
        !isRecord(readyBody) || (readyBody.scope !== "service_only" && readyBody.scope !== "required_dependencies") ||
        !isRecord(readyBody.dependencies)) return { status: "unavailable", reason: "invalid_response" };
    const dependencies = Object.entries(readyBody.dependencies);
    const validDependencies = dependencies.every(([name, value]) =>
      ["database", "redis"].includes(name) && isRecord(value) &&
      (value.status === "ready" ? value.reason == null : value.status === "unavailable" &&
        (value.reason === "check_not_registered" || value.reason === "check_failed" || value.reason === "check_timed_out")));
    const scopeMatches = (readyBody.scope === "service_only") === (dependencies.length === 0);
    if (!validDependencies || !scopeMatches) return { status: "unavailable", reason: "invalid_response" };
    if (ready.status === 503 && readyBody.status === "not_ready") return { status: "degraded", reason: "not_ready" };
    if (ready.status === 200 && readyBody.status === "ready" && dependencies.every(([, value]) => isRecord(value) && value.status === "ready"))
      return { status: "connected", scope: readyBody.scope };
    return { status: "unavailable", reason: "invalid_response" };
  } catch (error) { return { status: "unavailable", reason: error instanceof InvalidResponse ? "invalid_response" : "connection" }; }
}

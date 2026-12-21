export type BackendStatus =
  | { status: "connected"; scope: "service_only" | "required_dependencies" }
  | { status: "degraded"; reason: "not_ready" }
  | { status: "unavailable"; reason: "configuration" | "connection" | "invalid_response" };

export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

// Reconstruct only allowlisted values. Never forward arbitrary backend bodies.
export function parseBackendStatus(value: unknown): BackendStatus | null {
  if (!isRecord(value)) return null;
  if (value.status === "connected" && (value.scope === "service_only" || value.scope === "required_dependencies"))
    return { status: "connected", scope: value.scope };
  if (value.status === "degraded" && value.reason === "not_ready")
    return { status: "degraded", reason: "not_ready" };
  if (value.status === "unavailable" && (value.reason === "configuration" || value.reason === "connection" || value.reason === "invalid_response"))
    return { status: "unavailable", reason: value.reason };
  return null;
}

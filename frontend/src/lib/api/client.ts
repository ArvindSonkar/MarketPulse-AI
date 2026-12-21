import { parseBackendStatus, type BackendStatus } from "./contracts";
export async function fetchBackendStatus(signal: AbortSignal): Promise<BackendStatus> {
  const response = await fetch("/api/backend-status", { signal, cache: "no-store", credentials: "omit" });
  if (![200, 503].includes(response.status)) throw new Error("Status unavailable");
  const data: unknown = await response.json();
  const result = parseBackendStatus(data);
  if (!result || (response.status === 200) !== (result.status === "connected")) throw new Error("Invalid status response");
  return result;
}

import "server-only";
import { probeBackend } from "./backend";
export function getBackendStatus() {
  return probeBackend(process.env.BACKEND_API_BASE_URL ?? "http://127.0.0.1:8000");
}

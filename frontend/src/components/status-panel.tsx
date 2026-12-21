"use client";
import { useEffect, useState } from "react";
import { fetchBackendStatus } from "../lib/api/client";
import type { BackendStatus } from "../lib/api/contracts";

type State = { kind: "loading" } | { kind: "result"; result: BackendStatus } | { kind: "error" };
export function StatusPanel() {
  const [state, setState] = useState<State>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 5000);
    let active = true;
    fetchBackendStatus(controller.signal).then(
      result => { if (active) setState({ kind: "result", result }); },
      () => { if (active) setState({ kind: "error" }); },
    ).finally(() => clearTimeout(timeout));
    return () => { active = false; controller.abort(); clearTimeout(timeout); };
  }, [attempt]);
  const connected = state.kind === "result" && state.result.status === "connected";
  const loading = state.kind === "loading";
  const title = loading ? "Checking backend" : connected ? "Backend connected" :
    state.kind === "result" && state.result.status === "degraded" ? "Backend not ready" : "Backend unavailable";
  const detail = loading ? "Checking service health and readiness…" : connected ?
    state.kind === "result" && state.result.status === "connected" && state.result.scope === "service_only" ? "Service-only readiness. Market data and research services are not connected." : "Required readiness checks passed. Market research features remain unavailable." :
    "The service could not confirm readiness. Check your local backend and try again. No market data is being loaded.";
  return <section className="status-panel" aria-label="Backend connectivity">
    <div className="status-copy" role="status" aria-live="polite" aria-atomic="true">
      <span className={`status-dot ${connected ? "online" : loading ? "checking" : "offline"}`} aria-hidden="true" />
      <div><h2>{title}</h2><p>{detail}</p></div>
    </div>
    <button className="button secondary" disabled={loading} onClick={() => { setState({ kind: "loading" }); setAttempt(n => n + 1); }}>
      {loading ? "Checking…" : "Check connection"}
    </button>
  </section>;
}

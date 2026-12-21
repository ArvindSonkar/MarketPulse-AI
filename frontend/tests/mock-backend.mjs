// Disposable local protocol fixture. Never imported by the application.
import { createServer } from "node:http";
let mode = "ready";
const modes = new Set(["ready", "degraded", "invalid", "timeout", "offline"]);
const server = createServer((req, res) => {
  const url = new URL(req.url, "http://127.0.0.1:18100");
  if (req.method === "POST" && url.pathname === "/test-control") {
    const selected = url.searchParams.get("mode");
    if (!modes.has(selected)) { res.writeHead(400).end(); return; }
    mode = selected;
    res.writeHead(204).end(); return;
  }
  if (!["/health", "/ready"].includes(url.pathname)) { res.writeHead(404).end(); return; }
  if (mode === "offline") { req.socket.destroy(); return; }
  if (mode === "timeout") return;
  res.setHeader("Content-Type", "application/json");
  if (mode === "invalid") { res.end(JSON.stringify({ secret: "SYNTHETIC_UPSTREAM_SECRET" })); return; }
  if (url.pathname === "/health") { res.end(JSON.stringify({ status: "ok", service: "marketpulse-api" })); return; }
  if (mode === "degraded") {
    res.writeHead(503).end(JSON.stringify({ status: "not_ready", scope: "required_dependencies", dependencies: { database: { status: "unavailable", reason: "check_not_registered" } } })); return;
  }
  res.end(JSON.stringify({ status: "ready", scope: "service_only", dependencies: {} }));
});
server.listen(18100, "127.0.0.1");
for (const signal of ["SIGTERM", "SIGINT"]) process.on(signal, () => { server.closeAllConnections(); server.close(); });

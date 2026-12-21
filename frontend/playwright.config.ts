import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "tests/e2e",
  fullyParallel: false,
  workers: 1,
  timeout: 20000,
  use: {
    baseURL: "http://127.0.0.1:3100",
    channel: process.env.PLAYWRIGHT_CHANNEL || "msedge",
    trace: "retain-on-failure",
  },
  webServer: [
    { command: "node tests/mock-backend.mjs", url: "http://127.0.0.1:18100/health", reuseExistingServer: false },
    {
      command: "node node_modules/next/dist/bin/next start --hostname 127.0.0.1 --port 3100",
      url: "http://127.0.0.1:3100", reuseExistingServer: false,
      env: { BACKEND_API_BASE_URL: "http://127.0.0.1:18100", NEXT_TELEMETRY_DISABLED: "1", OPENAI_API_KEY: "SYNTHETIC_BROWSER_LEAK_SENTINEL" },
    },
  ],
});

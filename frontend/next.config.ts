import type { NextConfig } from "next";
// npm scripts and the documented launch commands run from frontend/.
const config: NextConfig = {
  poweredByHeader: false,
  turbopack: { root: process.cwd() },
  outputFileTracingRoot: process.cwd(),
};
export default config;

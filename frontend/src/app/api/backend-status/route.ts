import { getBackendStatus } from "../../../lib/api/server";
export const dynamic = "force-dynamic";
export async function GET() {
  const result = await getBackendStatus();
  return Response.json(result, {
    status: result.status === "connected" ? 200 : 503,
    headers: { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" },
  });
}

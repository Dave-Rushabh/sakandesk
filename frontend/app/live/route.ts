import { liveStream } from "@/lib/api";
import { readSession } from "@/lib/session";

/** Tells a signed-in browser that something changed. */
export async function GET(request: Request) {
  const token = await readSession();
  if (!token) return new Response(null, { status: 401 });
  return liveStream(request, "/live", { "X-API-Key": process.env.SERVICE_API_KEY ?? "", Authorization: `Bearer ${token}` });
}

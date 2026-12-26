import { liveStream } from "@/lib/api";

/** The same for one tenant's page. The token from their link decides which request. */
export async function GET(request: Request, { params }: RouteContext<"/live/[token]">) {
  const token = encodeURIComponent((await params).token);
  return liveStream(request, `/intake/track/${token}/live`, { "X-Intake-Key": process.env.INTAKE_API_KEY ?? "" });
}

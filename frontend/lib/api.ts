// The only file that talks to the Python API. "server-only" makes the build fail if a
// browser component imports it, so the service key can't end up in the browser.
import "server-only";
import type { CostReport, Ticket, TicketDetail, UnitWithTenant } from "./types";

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const base = process.env.API_URL ?? "http://localhost:8000";
  const response = await fetch(`${base}/api${path}`, {
    ...init,
    cache: "no-store",
    headers: {
      "Content-Type": "application/json",
      "X-API-Key": process.env.SERVICE_API_KEY ?? "",
    },
  });
  if (!response.ok) throw new ApiError(response.status, `${path} answered ${response.status}`);
  return response.json();
}

export const api = {
  tickets: () => request<Ticket[]>("/tickets"),
  ticket: (id: number) => request<TicketDetail>(`/tickets/${id}`),
  units: () => request<UnitWithTenant[]>("/units"),
  costs: () => request<CostReport>("/metrics/cost"),
  create: (unit_id: number, text: string) =>
    request<TicketDetail>("/tickets", { method: "POST", body: JSON.stringify({ unit_id, text }) }),
  triage: (id: number) => request<TicketDetail>(`/tickets/${id}/triage`, { method: "POST" }),
  draft: (id: number) => request<TicketDetail>(`/tickets/${id}/draft`, { method: "POST" }),
  review: (id: number, decision: "approve" | "reject") =>
    request<TicketDetail>(`/drafts/${id}/${decision}`, { method: "POST" }),
};

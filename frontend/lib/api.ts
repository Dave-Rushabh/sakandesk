// The only file that talks to the Python API. "server-only" makes the build fail if a
// browser component imports it, so the keys and the session can't end up in the browser.
import "server-only";
import { readSession } from "./session";
import type {
  Board, BuildingName, BuildingView, CostReport, DemoAccount, HistoryEvent, Home, ImportReport, Me, Page, Role,
  StaffMember, TicketDetail,
} from "./types";

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function send<T>(path: string, init: RequestInit, headers: Record<string, string>): Promise<T> {
  const base = process.env.API_URL ?? "http://localhost:8000";
  if (typeof init.body === "string") headers["Content-Type"] = "application/json";
  const response = await fetch(`${base}/api${path}`, { ...init, cache: "no-store", headers });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(response.status, typeof body?.detail === "string" ? body.detail : path);
  }
  return response.status === 204 ? (undefined as T) : response.json();
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = await readSession();
  return send<T>(path, init, {
    "X-API-Key": process.env.SERVICE_API_KEY ?? "",
    ...(token && { Authorization: `Bearer ${token}` }),
  });
}

const post = <T>(path: string, body?: object, method = "POST") =>
  request<T>(path, { method, body: body && JSON.stringify(body) });

type Search = Record<string, string | number | undefined>;
const query = (search: Search) =>
  new URLSearchParams(Object.entries(search).filter(([, x]) => x !== undefined && x !== "").map(([k, x]) => [k, String(x)]));

export const api = {
  signIn: (email: string, password: string) =>
    post<{ token: string; max_age_seconds: number }>("/auth/sign-in", { email, password }),
  signOut: () => post<void>("/auth/sign-out"),
  me: () => request<Me>("/auth/me"),
  demoAccounts: () => request<DemoAccount[]>("/auth/demo-accounts"),
  changePassword: (current_password: string, new_password: string) =>
    post<void>("/auth/password", { current_password, new_password }),

  board: (search: Search) => request<Board>(`/tickets?${query(search)}`),
  ticket: (id: number) => request<TicketDetail>(`/tickets/${id}`),
  ticketHistory: (id: number) => request<HistoryEvent[]>(`/tickets/${id}/history`),
  homes: (search: Search) => request<Page<Home>>(`/homes?${query(search)}`),
  building: (id: number) => request<BuildingView>(`/buildings/${id}`),
  create: (unit_id: number, text: string) => post<TicketDetail>("/tickets", { unit_id, text }),
  triage: (id: number) => post<TicketDetail>(`/tickets/${id}/triage`),
  draft: (id: number) => post<TicketDetail>(`/tickets/${id}/draft`),
  review: (id: number, decision: "approve" | "reject") => post<TicketDetail>(`/drafts/${id}/${decision}`),

  history: (search: Search) => request<Page<HistoryEvent>>(`/history?${query(search)}`),
  costs: () => request<CostReport>("/metrics/cost"),
  staff: () => request<StaffMember[]>("/staff"),
  addStaff: (person: { name: string; email: string; role: Role; temporary_password: string }) =>
    post<StaffMember>("/staff", person),
  updateStaff: (id: number, change: { role?: Role; is_active?: boolean; temporary_password?: string }) =>
    post<StaffMember>(`/staff/${id}`, change, "PATCH"),
  importHomes: (file: File, checkOnly: boolean) => {
    const body = new FormData();
    body.set("file", file);
    return request<ImportReport>(`/import?check_only=${checkOnly}`, { method: "POST", body });
  },
};

// The tenant's page uses its own key and never the session: it can send requests, not read them.
const intakeKey = () => ({ "X-Intake-Key": process.env.INTAKE_API_KEY ?? "" });
export const intake = {
  enabled: () => Boolean(process.env.INTAKE_API_KEY),
  buildings: () => send<BuildingName[]>("/intake/buildings", {}, intakeKey()),
  send: (body: { reference: string; building: string; unit: string; name: string; phone: string | null; message: string }) =>
    send<{ ticket_id: number }>("/intake/requests", { method: "POST", body: JSON.stringify(body) }, intakeKey()),
};

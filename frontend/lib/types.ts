// These match the Pydantic classes in backend/app/schemas.py.

export type Language = "en" | "ar";
export type Urgency = "emergency" | "high" | "normal" | "low";
export type Category = "cooling" | "plumbing" | "electrical" | "appliance" | "access" | "pest" | "other";
export type Status = "new" | "triaged" | "awaiting_approval" | "approved" | "solved";
export type Step = "get_tenant_and_lease" | "find_free_slots" | "propose_visit" | "submit_reply";

export type Role = "agent" | "manager" | "admin";
export type Permission =
  | "handle_requests" | "review_replies" | "see_history" | "see_costs" | "import_data" | "manage_staff";
export type Action =
  | "signed_in" | "sign_in_failed" | "signed_out" | "password_changed" | "request_received" | "request_sorted"
  | "draft_written" | "draft_edited" | "message_sent" | "message_received" | "request_solved" | "draft_approved" | "draft_rejected" | "data_imported" | "staff_added" | "staff_changed"
  | "password_reset";

export interface StaffMember {
  id: number; email: string; name: string; role: Role; is_active: boolean; must_change_password: boolean;
}
export interface Me extends StaffMember { permissions: Permission[]; new_messages: number; demo_mode: boolean; ai_limit_reached: boolean }
export interface DemoAccount { email: string; name: string; role: Role; password: string }

export interface BuildingName { name_en: string; name_ar: string }
export interface Building extends BuildingName { id: number }
export interface Unit { id: number; floor: number; number: string; building: Building }
export interface Home extends Unit { tenant_name: string }

export interface UnitView { id: number; floor: number; number: string; tenant_name: string | null }
export interface LitHome { unit_id: number; ticket_id: number; urgency: Urgency | null; answered: boolean }
export interface BuildingView extends Building { units: UnitView[]; lit: LitHome[] }

export interface Page<Item> { items: Item[]; total: number; page: number; page_size: number }

export interface Ticket {
  id: number;
  text: string;
  status: Status;
  category: Category | null;
  urgency: Urgency | null;
  language: Language | null;
  summary_en: string | null;
  summary_ar: string | null;
  needs_human: boolean;
  source: "staff" | "website";
  contact_name: string | null;
  has_new_message: boolean;
  created_at: string;
  tenant: { id: number; name: string; preferred_language: Language };
  unit: Unit;
}

export interface Board extends Page<Ticket> {
  homes_waiting: number; counts: Record<Urgency, number>; skyline: BuildingView[];
}

export interface HistoryEvent {
  id: number; created_at: string; action: Action; actor: string | null; ticket_id: number | null;
  unit_number: string | null; details: Record<string, string | number | boolean>;
}

export interface ImportReport {
  saved: boolean; rows: number; new_buildings: number; new_homes: number; new_leases: number;
  updated_leases: number; problem_count: number; problems: { row: number; column: string | null; problem: string }[];
}

export interface Slot { id: number; technician: string; category: Category; starts_at: string }
export interface ChatMessage { id: number; author: "tenant" | "team"; body: string; created_at: string }

export interface Draft {
  id: number;
  body_en: string;
  body_ar: string;
  status: "pending" | "approved" | "rejected";
  steps: Step[];
  edited: boolean;
  proposed_slot: Slot | null;
  created_at: string;
}

export interface TicketDetail extends Ticket {
  drafts: Draft[]; contact_phone: string | null; reporter_is_on_lease: boolean; reply_language: Language;
  booked_visit: Slot | null; messages: (ChatMessage & { staff_name: string | null })[];
}

/** What the tenant's own page gets. It has no internal information. */
export interface TrackedTicket {
  id: number; text: string; status: Status; category: Category | null; urgency: Urgency | null; created_at: string;
  unit: Unit; booked_visit: { technician: string; starts_at: string } | null; messages: ChatMessage[];
}

export interface Answer { answer: string; tickets: Ticket[] }

export interface CostReport {
  daily_budget_usd: number;
  spent_today_usd: number;
  total_usd: number;
  rows: {
    model: string; purpose: string; calls: number; input_tokens: number; output_tokens: number;
    cache_read_tokens: number; cost_usd: number; average_latency_ms: number;
  }[];
}

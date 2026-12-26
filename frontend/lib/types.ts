// These match the Pydantic classes in backend/app/schemas.py.

export type Language = "en" | "ar";
export type Urgency = "emergency" | "high" | "normal" | "low";
export type Category = "cooling" | "plumbing" | "electrical" | "appliance" | "access" | "pest" | "other";
export type Status = "new" | "triaged" | "awaiting_approval" | "approved";
export type Step = "get_tenant_and_lease" | "find_free_slots" | "propose_visit" | "submit_reply";

export interface Building { id: number; name_en: string; name_ar: string }
export interface Unit { id: number; floor: number; number: string; building: Building }
export interface UnitWithTenant extends Unit { tenant_name: string | null }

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
  created_at: string;
  tenant: { id: number; name: string; preferred_language: Language };
  unit: Unit;
}

export interface Draft {
  id: number;
  body_en: string;
  body_ar: string;
  status: "pending" | "approved" | "rejected";
  steps: Step[];
  proposed_slot: { id: number; technician: string; category: Category; starts_at: string } | null;
  created_at: string;
}

export interface TicketDetail extends Ticket { drafts: Draft[] }

export interface CostReport {
  demo_mode: boolean;
  daily_budget_usd: number;
  spent_today_usd: number;
  total_usd: number;
  rows: {
    model: string; purpose: string; calls: number; input_tokens: number; output_tokens: number;
    cache_read_tokens: number; cost_usd: number; average_latency_ms: number;
  }[];
}

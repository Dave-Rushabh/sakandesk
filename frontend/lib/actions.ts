"use server";
// Server Actions: forms in the browser call these, and these call the Python API.
// Anyone can call them with any values, so each value is checked here or by the API.

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { api, ApiError, intake } from "./api";
import { isLocale, type ErrorCode, type Locale } from "./i18n";
import { clearSession, saveSession } from "./session";
import type { ImportReport, Role } from "./types";

export type ActionState = { error?: ErrorCode; done?: boolean };

const byStatus: Record<number, ErrorCode> = {
  401: "signedOut", 403: "forbidden", 404: "invalid", 409: "conflict", 422: "invalid", 429: "budget", 502: "ai",
};
const toErrorCode = (error: unknown, special: Record<number, ErrorCode> = {}): ErrorCode =>
  error instanceof ApiError ? (special[error.status] ?? byStatus[error.status] ?? "offline") : "offline";

const text = (form: FormData, name: string) => {
  const value = form.get(name);
  return typeof value === "string" ? value.trim() : "";
};
const toId = (form: FormData, name: string) => {
  const id = Number(form.get(name));
  return Number.isInteger(id) && id > 0 ? id : null;
};
const toLocale = (form: FormData): Locale => {
  const value = text(form, "locale");
  return isLocale(value) ? value : "en";
};

export async function signIn(_: ActionState, form: FormData): Promise<ActionState> {
  try {
    // Not trimmed: a space can be part of a password.
    const session = await api.signIn(text(form, "email"), String(form.get("password") ?? ""));
    await saveSession(session.token, session.max_age_seconds);
  } catch (error) {
    return { error: toErrorCode(error, { 401: "signIn", 422: "signIn" }) };
  }
  redirect(`/${toLocale(form)}`);
}

export async function signOut(form: FormData) {
  await api.signOut().catch(() => {}); // Already signed out is fine too.
  await clearSession();
  redirect(`/${toLocale(form)}/sign-in`);
}

export async function changePassword(_: ActionState, form: FormData): Promise<ActionState> {
  const next = String(form.get("new_password") ?? "");
  if (next.length < 12 || next.length > 128) return { error: "passwordLength" };
  try {
    await api.changePassword(String(form.get("current_password") ?? ""), next);
  } catch (error) {
    return { error: toErrorCode(error, { 400: "passwordWrong" }) };
  }
  redirect(`/${toLocale(form)}`);
}

export async function createTicket(_: ActionState, form: FormData): Promise<ActionState> {
  const unitId = toId(form, "unit_id");
  const message = text(form, "text");
  if (!unitId || message.length < 5 || message.length > 2000) return { error: "invalid" };
  let id: number;
  try {
    id = (await api.create(unitId, message)).id;
  } catch (error) {
    return { error: toErrorCode(error) };
  }
  redirect(`/${toLocale(form)}/tickets/${id}`);
}

export async function updateTicket(_: ActionState, form: FormData): Promise<ActionState> {
  const id = toId(form, "id");
  const intent = form.get("intent");
  if (!id) return { error: "conflict" };
  try {
    if (intent === "triage") await api.triage(id);
    else if (intent === "draft") await api.draft(id);
    else if (intent === "approve" || intent === "reject") await api.review(id, intent);
  } catch (error) {
    return { error: toErrorCode(error) };
  }
  revalidatePath("/[locale]", "layout");
  return {};
}

export async function addStaff(_: ActionState, form: FormData): Promise<ActionState> {
  try {
    await api.addStaff({
      name: text(form, "name"), email: text(form, "email"), role: text(form, "role") as Role,
      temporary_password: String(form.get("temporary_password") ?? ""),
    });
  } catch (error) {
    return { error: toErrorCode(error, { 409: "emailTaken", 422: "staffInvalid" }) };
  }
  revalidatePath("/[locale]/staff", "page");
  return { done: true };
}

export async function updateStaff(_: ActionState, form: FormData): Promise<ActionState> {
  const id = toId(form, "id");
  if (!id) return { error: "conflict" };
  const active = text(form, "is_active");
  try {
    await api.updateStaff(id, {
      role: (text(form, "role") as Role) || undefined,
      is_active: active ? active === "true" : undefined,
      temporary_password: String(form.get("temporary_password") ?? "") || undefined,
    });
  } catch (error) {
    return { error: toErrorCode(error, { 422: "passwordLength" }) };
  }
  revalidatePath("/[locale]/staff", "page");
  return { done: true };
}

export type ImportState = { report?: ImportReport; problem?: string; error?: ErrorCode };

export async function importHomes(form: FormData): Promise<ImportState> {
  const file = form.get("file");
  if (!(file instanceof File)) return { error: "invalid" };
  try {
    return { report: await api.importHomes(file, form.get("save") !== "true") };
  } catch (error) {
    if (error instanceof ApiError && error.status === 422) return { problem: error.message };
    return { error: toErrorCode(error) };
  }
}

export type ReportState = { ticketId?: number; error?: ErrorCode };

/** The tenant's page. In a real installation this code lives on the property company's website. */
export async function sendReport(_: ReportState, form: FormData): Promise<ReportState> {
  if (!intake.enabled()) return { error: "offline" };
  try {
    const receipt = await intake.send({
      reference: text(form, "reference"), building: text(form, "building"), unit: text(form, "unit"),
      name: text(form, "name"), phone: text(form, "phone") || null, message: text(form, "message"),
    });
    return { ticketId: receipt.ticket_id };
  } catch (error) {
    return { error: toErrorCode(error, { 422: "homeNotFound", 429: "tooMany" }) };
  }
}

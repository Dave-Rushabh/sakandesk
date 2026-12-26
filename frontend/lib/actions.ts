"use server";
// Server Actions: forms in the browser call these, and these call the Python API.

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { api, ApiError } from "./api";
import { isLocale, type Dictionary } from "./i18n";

export type ErrorCode = Exclude<keyof Dictionary["errors"], "title" | "retry" | "notFound" | "home">;
export type ActionState = { error?: ErrorCode };

function toErrorCode(error: unknown): ErrorCode {
  if (!(error instanceof ApiError)) return "offline";
  if (error.status === 409) return "conflict";
  if (error.status === 429) return "budget";
  if (error.status === 502) return "ai";
  if (error.status === 404 || error.status === 422) return "invalid";
  return "offline";
}

// Form values come from the browser, so check them before using them.
const toId = (value: FormDataEntryValue | null) => {
  const id = Number(value);
  return Number.isInteger(id) && id > 0 ? id : null;
};

export async function createTicket(_: ActionState, form: FormData): Promise<ActionState> {
  const unitId = toId(form.get("unit_id"));
  const text = String(form.get("text") ?? "").trim();
  const locale = String(form.get("locale"));
  if (!unitId || text.length < 5 || text.length > 2000) return { error: "invalid" };
  let id: number;
  try {
    id = (await api.create(unitId, text)).id;
  } catch (error) {
    return { error: toErrorCode(error) };
  }
  redirect(`/${isLocale(locale) ? locale : "en"}/tickets/${id}`);
}

export async function updateTicket(_: ActionState, form: FormData): Promise<ActionState> {
  const id = toId(form.get("id"));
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

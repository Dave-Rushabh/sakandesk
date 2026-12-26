"use client";
import { useActionState } from "react";
import { updateTicket } from "@/lib/actions";
import { dictionaries, type Locale } from "@/lib/i18n";

/** One button that changes a request or a draft, with its own waiting text and error. */
export function TicketAction({ id, intent, label, busy, locale, primary = false }: {
  id: number; intent: "triage" | "draft" | "approve" | "reject";
  label: string; busy: string; locale: Locale; primary?: boolean;
}) {
  const [state, action, pending] = useActionState(updateTicket, {});
  return (
    <form action={action}>
      <input type="hidden" name="id" value={id} />
      <input type="hidden" name="intent" value={intent} />
      <button className={primary ? "button primary" : "button"} disabled={pending}>{pending ? busy : label}</button>
      {state.error && <p className="error" role="alert">{dictionaries[locale].errors[state.error]}</p>}
    </form>
  );
}

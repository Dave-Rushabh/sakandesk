"use client";
import { useActionState, type ReactNode } from "react";
import type { ActionState } from "@/lib/actions";
import { dictionaries, type Locale } from "@/lib/i18n";

/** A form that calls a Server Action, with its own waiting text, error and success message. */
export function Form({ action, locale, submit, busy, done, className, children, primary = true, blocked }: {
  action: (state: ActionState, form: FormData) => Promise<ActionState>;
  locale: Locale; submit: string; busy: string; done?: string; className?: string; children?: ReactNode; primary?: boolean;
  /** Why the button is switched off, for example because the AI limit is used up. */
  blocked?: string;
}) {
  const [state, run, pending] = useActionState(action, {});
  return (
    <form
      className={className} action={run}
      // React empties a form after its action. Keep what the person typed when there was an error.
      onReset={(event) => { if (!state.done) event.preventDefault(); }}
    >
      <input type="hidden" name="locale" value={locale} />
      {children}
      <button className={primary ? "button primary" : "button"} disabled={pending || !!blocked} data-blocked={blocked ? true : undefined}>{pending ? busy : submit}</button>
      {blocked && <p className="limit-note">{blocked}</p>}
      {state.error && <p className="error" role="alert">{dictionaries[locale].errors[state.error]}</p>}
      {state.done && done && <p className="success" role="status">{done}</p>}
    </form>
  );
}

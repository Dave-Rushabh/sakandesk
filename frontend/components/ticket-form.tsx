"use client";
import { useActionState } from "react";
import { createTicket } from "@/lib/actions";
import { dictionaries, type Locale } from "@/lib/i18n";
import type { UnitWithTenant } from "@/lib/types";

export function TicketForm({ units, locale }: { units: UnitWithTenant[]; locale: Locale }) {
  const t = dictionaries[locale];
  const [state, action, pending] = useActionState(createTicket, {});
  const buildings = Map.groupBy(units, (unit) => (locale === "ar" ? unit.building.name_ar : unit.building.name_en));

  return (
    <form className="request-form" action={action} onReset={(event) => event.preventDefault()}>
      <input type="hidden" name="locale" value={locale} />
      <label htmlFor="unit_id">{t.form.unit}</label>
      <select id="unit_id" name="unit_id" required defaultValue="">
        <option value="" disabled>{t.form.chooseUnit}</option>
        {[...buildings].map(([name, homes]) => (
          <optgroup label={name} key={name}>
            {homes.map((home) => (
              <option value={home.id} key={home.id}>{`${home.number}, ${home.tenant_name}`}</option>
            ))}
          </optgroup>
        ))}
      </select>
      <label htmlFor="text">{t.form.message}</label>
      <textarea id="text" name="text" required minLength={5} maxLength={2000} rows={6} dir="auto" aria-describedby="hint" />
      <p id="hint" className="quiet">{t.form.hint}</p>
      {state.error && <p className="error" role="alert">{t.errors[state.error]}</p>}
      <button className="button primary" disabled={pending}>{pending ? t.form.saving : t.form.submit}</button>
    </form>
  );
}

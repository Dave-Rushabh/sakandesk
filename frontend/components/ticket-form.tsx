"use client";
import { useActionState, useState, type ReactNode } from "react";
import { createTicket } from "@/lib/actions";
import { dictionaries, type Locale } from "@/lib/i18n";
import type { UnitWithTenant } from "@/lib/types";
import { Nav, Night } from "./shell";
import { Towers } from "./towers";

/** Choose a home by its window or from the list. Both show the same choice. */
export function TicketForm({ units, locale, note }: { units: UnitWithTenant[]; locale: Locale; note: ReactNode }) {
  const t = dictionaries[locale];
  const [state, action, pending] = useActionState(createTicket, {});
  const [unitId, setUnitId] = useState("");
  const homes = units.filter((unit) => unit.tenant_name);
  const buildings = Map.groupBy(homes, (unit) => (locale === "ar" ? unit.building.name_ar : unit.building.name_en));

  return (
    <div className="shell">
      <Night locale={locale}>
        <div className="skyline">
          <p className="night-title">{t.form.pick}</p>
          <Towers units={units} locale={locale} renderHome={(home) =>
            home.tenant_name && (
              <button type="button" key={home.id} className="window lived" aria-pressed={unitId === String(home.id)}
                aria-label={`${home.number}, ${home.tenant_name}`} onClick={() => setUnitId(String(home.id))}>
                {home.number}
              </button>
            )} />
        </div>
        <p className="night-foot">{t.form.pickHelp}</p>
      </Night>
      <main>
        <Nav locale={locale} />
        {note}
        <h1>{t.form.title}</h1>
        <form className="request-form" action={action} onReset={(event) => event.preventDefault()}>
          <input type="hidden" name="locale" value={locale} />
          <label htmlFor="unit_id">{t.form.unit}</label>
          <select id="unit_id" name="unit_id" required value={unitId} onChange={(event) => setUnitId(event.target.value)}>
            <option value="" disabled>{t.form.chooseUnit}</option>
            {[...buildings].map(([name, list]) => (
              <optgroup label={name} key={name}>
                {list.map((home) => (
                  <option value={home.id} key={home.id}>{`${name}${locale === "ar" ? "، " : ", "}${home.number}: ${home.tenant_name}`}</option>
                ))}
              </optgroup>
            ))}
          </select>
          <label htmlFor="text">{t.form.message}</label>
          <textarea id="text" name="text" required minLength={5} maxLength={2000} rows={7} dir="auto" aria-describedby="hint" />
          <p id="hint" className="quiet">{t.form.hint}</p>
          {state.error && <p className="error" role="alert">{t.errors[state.error]}</p>}
          <button className="button primary" disabled={pending}>{pending ? t.form.saving : t.form.submit}</button>
        </form>
      </main>
    </div>
  );
}

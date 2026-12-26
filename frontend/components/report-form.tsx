"use client";
import { useActionState } from "react";
import { sendReport } from "@/lib/actions";
import { dictionaries, fill, nameOf, type Locale } from "@/lib/i18n";
import type { BuildingName } from "@/lib/types";

export function ReportForm({ buildings, locale, reference }: { buildings: BuildingName[]; locale: Locale; reference: string }) {
  const { report: t, errors } = dictionaries[locale];
  const [state, action, pending] = useActionState(sendReport, {});
  if (state.ticketId) {
    return (
      <div role="status">
        <h1>{t.done}</h1>
        <p>{fill(t.doneText, { n: state.ticketId })}</p>
        <a className="button" href={`/${locale}/report`}>{t.again}</a>
      </div>
    );
  }
  return (
    <>
      <h1>{t.title}</h1>
      <p className="danger">{t.danger}</p>
      <form className="fields" action={action} onReset={(event) => event.preventDefault()}>
        {/* Sending the same form twice, for example on a bad connection, creates one request. */}
        <input type="hidden" name="reference" value={reference} />
        <label htmlFor="building">{t.building}</label>
        <select id="building" name="building" required>
          {buildings.map((building) => <option key={building.name_en} value={building.name_en}>{nameOf(building, locale)}</option>)}
        </select>
        <div className="pair">
          <label>{t.unit}<input name="unit" required maxLength={20} dir="ltr" /></label>
          <label>{t.name}<input name="name" autoComplete="name" required minLength={2} maxLength={80} dir="auto" /></label>
        </div>
        <label htmlFor="phone">{t.phone}</label>
        <input id="phone" name="phone" type="tel" autoComplete="tel" maxLength={30} dir="ltr" />
        <label htmlFor="message">{t.message}</label>
        <textarea id="message" name="message" required minLength={5} maxLength={2000} rows={4} dir="auto" />
        <button className="button primary" disabled={pending}>{pending ? t.busy : t.submit}</button>
        {state.error && <p className="error" role="alert">{errors[state.error]}</p>}
      </form>
    </>
  );
}

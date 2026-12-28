"use client";
import Link from "next/link";
import { useState, useTransition } from "react";
import { ask, type AskState } from "@/lib/actions";
import { dictionaries, nameOf, type Locale } from "@/lib/i18n";
import { windowColour } from "@/lib/urgency";

/** One box, two buttons: Search filters the list, Ask answers a question in words. */
export function SearchBox({ locale, q, keep, blocked = false }: { locale: Locale; q?: string; keep: Record<string, string | undefined>; blocked?: boolean }) {
  const t = dictionaries[locale];
  const [text, setText] = useState(q ?? "");
  const [result, setResult] = useState<AskState>({});
  const [pending, start] = useTransition();
  return (
    <>
      <form className="search" action={`/${locale}`}>
        {Object.entries(keep).map(([name, value]) => value && <input key={name} type="hidden" name={name} value={value} />)}
        <input type="search" name="q" value={text} onChange={(event) => setText(event.target.value)}
          placeholder={t.board.askHelp} aria-label={t.board.askHelp} maxLength={300} />
        <button className="button">{t.search}</button>
        <button type="button" className="button primary" disabled={pending || blocked} data-blocked={blocked || undefined}
          onClick={() => start(async () => setResult(await ask(text, locale)))}>
          {pending ? t.board.asking : t.board.ask}
        </button>
      </form>
      {blocked && <p className="limit-note">{t.limit.ask}</p>}
      <div aria-live="polite">
        {result.error && <p className="error">{t.errors[result.error]}</p>}
        {result.answer && (
          <section className="answer">
            <p dir="auto">{result.answer.answer}</p>
            <ul>
              {result.answer.tickets.map((ticket) => (
                <li key={ticket.id}>
                  <Link className="home-row" href={`/${locale}/tickets/${ticket.id}`}>
                    <span className="window lit" data-urgency={windowColour(ticket)}>{ticket.unit.number}</span>
                    <strong dir="auto">{(locale === "ar" ? ticket.summary_ar : ticket.summary_en) ?? ticket.text}</strong>
                    <span className="quiet">{nameOf(ticket.unit.building, locale)}</span>
                  </Link>
                </li>
              ))}
            </ul>
            <button type="button" className="plain" onClick={() => setResult({})}>{t.board.close}</button>
          </section>
        )}
      </div>
    </>
  );
}

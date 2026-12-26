import Link from "next/link";
import { notFound } from "next/navigation";
import { DemoNote } from "@/components/demo-note";
import { rank, Towers } from "@/components/towers";
import { api } from "@/lib/api";
import { dictionaries, formatDate, isLocale, type Locale } from "@/lib/i18n";
import type { Ticket } from "@/lib/types";

function TicketRow({ ticket, locale }: { ticket: Ticket; locale: Locale }) {
  const t = dictionaries[locale];
  const summary = locale === "ar" ? ticket.summary_ar : ticket.summary_en;
  const building = locale === "ar" ? ticket.unit.building.name_ar : ticket.unit.building.name_en;
  return (
    <li>
      <Link className="ticket-row" href={`/${locale}/tickets/${ticket.id}`}>
        <span className="window lit" data-urgency={ticket.status === "approved" ? "done" : (ticket.urgency ?? "none")}>
          {ticket.unit.number}
        </span>
        <span className="ticket-main">
          <strong dir="auto">{summary ?? ticket.text}</strong>
          <span className="quiet">{building}{locale === "ar" ? "، " : ", "}<bdi>{ticket.tenant.name}</bdi></span>
        </span>
        <span className="ticket-side">
          <span>{ticket.urgency ? t.urgency[ticket.urgency] : t.notSorted}</span>
          <span className="quiet">{ticket.needs_human && ticket.status !== "approved" ? t.needsHuman : t.status[ticket.status]}</span>
          <time className="quiet" dateTime={ticket.created_at}>{formatDate(ticket.created_at, locale)}</time>
        </span>
      </Link>
    </li>
  );
}

export default async function Board({ params }: PageProps<"/[locale]">) {
  const { locale } = await params;
  if (!isLocale(locale)) notFound();
  const t = dictionaries[locale];
  const [tickets, units] = await Promise.all([api.tickets(), api.units()]);
  const open = tickets.filter((x) => x.status !== "approved").sort((a, b) => rank(a) - rank(b));
  const done = tickets.filter((x) => x.status === "approved");

  return (
    <>
      <DemoNote t={t} />
      <div className="board">
        <section className="skyline">
          <Towers units={units} tickets={open} locale={locale} t={t} />
          <p className="quiet">{t.board.towerHelp}</p>
          <ul className="legend">
            {(["emergency", "high", "normal", "low"] as const).map((urgency) => (
              <li key={urgency}><span className="window lit" data-urgency={urgency} />{t.urgency[urgency]}</li>
            ))}
          </ul>
        </section>
        <section>
          <h1>{t.board.title}</h1>
          {open.length ? (
            <ul className="ticket-list">{open.map((x) => <TicketRow key={x.id} ticket={x} locale={locale} />)}</ul>
          ) : (
            <p>{t.board.empty}</p>
          )}
          {done.length > 0 && (
            <>
              <h2>{t.board.done}</h2>
              <ul className="ticket-list">{done.map((x) => <TicketRow key={x.id} ticket={x} locale={locale} />)}</ul>
            </>
          )}
        </section>
      </div>
    </>
  );
}

import Link from "next/link";
import { notFound } from "next/navigation";
import { DemoNote } from "@/components/demo-note";
import { Nav, Night } from "@/components/shell";
import { Towers } from "@/components/towers";
import { api } from "@/lib/api";
import { dictionaries, formatDate, isLocale, plural, type Locale } from "@/lib/i18n";
import type { Ticket } from "@/lib/types";
import { rank, urgencies, windowColour } from "@/lib/urgency";

function TicketRow({ ticket, locale }: { ticket: Ticket; locale: Locale }) {
  const t = dictionaries[locale];
  const summary = locale === "ar" ? ticket.summary_ar : ticket.summary_en;
  const building = locale === "ar" ? ticket.unit.building.name_ar : ticket.unit.building.name_en;
  const waitsForPerson = ticket.needs_human && ticket.status === "triaged";
  return (
    <li>
      <Link className="ticket-row" href={`/${locale}/tickets/${ticket.id}`}>
        <span className="window lit" data-urgency={windowColour(ticket)}>{ticket.unit.number}</span>
        <span className="ticket-main">
          <strong dir="auto">{summary ?? ticket.text}</strong>
          <span className="quiet">{building}{locale === "ar" ? "، " : ", "}<bdi>{ticket.tenant.name}</bdi></span>
        </span>
        <span className="ticket-side">
          <span>{ticket.urgency ? t.urgency[ticket.urgency] : t.notSorted}</span>
          <span className="quiet">{waitsForPerson ? t.needsHuman : t.status[ticket.status]}</span>
          <time className="quiet" dateTime={ticket.created_at}>{formatDate(ticket.created_at, locale)}</time>
        </span>
      </Link>
    </li>
  );
}

export default async function Board({ params, searchParams }: PageProps<"/[locale]">) {
  const [{ locale }, query] = await Promise.all([params, searchParams]);
  if (!isLocale(locale)) notFound();
  const t = dictionaries[locale];
  const [tickets, units] = await Promise.all([api.tickets(), api.units()]);
  const open = tickets.filter((x) => x.status !== "approved").sort((a, b) => rank(a) - rank(b));
  const done = tickets.filter((x) => x.status === "approved");
  const filter = urgencies.find((urgency) => urgency === query.urgency);
  const shown = filter ? open.filter((x) => x.urgency === filter) : open;

  // One window can have several requests. Going from least to most urgent keeps the most urgent.
  const byHome = new Map(shown.toReversed().map((ticket) => [ticket.unit.id, ticket]));
  const waiting = new Set(open.map((x) => x.unit.id)).size;

  return (
    <div className="shell">
      <Night locale={locale}>
        <div className="skyline">
          <p className="night-title">{waiting ? plural(t.board.waiting, waiting, locale) : t.board.noneWaiting}</p>
          <Towers units={units} locale={locale} renderHome={(home) => {
            const ticket = byHome.get(home.id);
            return ticket && (
              <Link key={home.id} className="window lit" data-urgency={windowColour(ticket)} href={`/${locale}/tickets/${ticket.id}`}
                aria-label={`${home.number}, ${ticket.urgency ? t.urgency[ticket.urgency] : t.notSorted}`}>
                {home.number}
              </Link>
            );
          }} />
        </div>
        <ul className="legend night-foot">
          {urgencies.map((urgency) => (
            <li key={urgency}><span className="window lit" data-urgency={urgency} />{t.urgency[urgency]}</li>
          ))}
        </ul>
      </Night>
      <main>
        <Nav locale={locale} />
        <DemoNote t={t} />
        <h1>{t.board.title}</h1>
        <nav className="filters" aria-label={t.board.filter}>
          <Link href={`/${locale}`} aria-current={filter ? undefined : "true"} scroll={false}>{t.board.all} <b>{open.length}</b></Link>
          {urgencies.map((urgency) => (
            <Link key={urgency} href={`/${locale}?urgency=${urgency}`} aria-current={filter === urgency ? "true" : undefined} scroll={false}>
              {t.urgency[urgency]} <b>{open.filter((x) => x.urgency === urgency).length}</b>
            </Link>
          ))}
        </nav>
        {shown.length > 0
          ? <ul className="ticket-list">{shown.map((x) => <TicketRow key={x.id} ticket={x} locale={locale} />)}</ul>
          : <p>{filter ? t.board.noneInFilter : t.board.empty}</p>}
        {done.length > 0 && !filter && (
          <>
            <h2>{t.board.done}</h2>
            <ul className="ticket-list">{done.map((x) => <TicketRow key={x.id} ticket={x} locale={locale} />)}</ul>
          </>
        )}
      </main>
    </div>
  );
}

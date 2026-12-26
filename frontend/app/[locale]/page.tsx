import Link from "next/link";
import { DemoNote } from "@/components/demo-note";
import { address, one, pageNumber, Pager } from "@/components/pager";
import { Nav, Night } from "@/components/shell";
import { Towers } from "@/components/towers";
import { api } from "@/lib/api";
import { signedIn } from "@/lib/guard";
import { dictionaries, formatDate, nameOf, plural, type Locale } from "@/lib/i18n";
import type { Ticket } from "@/lib/types";
import { urgencies, windowColour } from "@/lib/urgency";

function TicketRow({ ticket, locale }: { ticket: Ticket; locale: Locale }) {
  const t = dictionaries[locale];
  const summary = locale === "ar" ? ticket.summary_ar : ticket.summary_en;
  const waitsForPerson = ticket.needs_human && ticket.status === "triaged";
  return (
    <li>
      <Link className="ticket-row" href={`/${locale}/tickets/${ticket.id}`}>
        <span className="window lit" data-urgency={windowColour(ticket)}>{ticket.unit.number}</span>
        <span className="ticket-main">
          <strong dir="auto">{summary ?? ticket.text}</strong>
          <span className="quiet">{nameOf(ticket.unit.building, locale)}{locale === "ar" ? "، " : ", "}<bdi>{ticket.tenant.name}</bdi></span>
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

/** The search, the filter and the page are all in the address, so they can be shared and go back. */
export default async function Board({ params, searchParams }: PageProps<"/[locale]">) {
  const { locale, me, t } = await signedIn((await params).locale);
  const search = await searchParams;
  const q = one(search.q)?.slice(0, 100);
  const urgency = urgencies.find((x) => x === one(search.urgency));
  const state = one(search.state) === "answered" ? "answered" : undefined;
  const board = await api.board({ q, urgency, state, page: pageNumber(search.page) });
  const path = `/${locale}`;
  const lit = new Map(board.skyline.flatMap((building) => building.lit.map((home) => [home.unit_id, home])));
  const all = urgencies.reduce((sum, x) => sum + board.counts[x], 0);

  return (
    <div className="shell">
      <Night locale={locale}>
        <div className="skyline">
          <p className="night-title">{board.homes_waiting ? plural(t.board.waiting, board.homes_waiting, locale) : t.board.noneWaiting}</p>
          <Towers buildings={board.skyline} locale={locale} renderHome={(home) => {
            const light = lit.get(home.id);
            return light && (
              <Link key={home.id} className="window lit" data-urgency={light.answered ? "done" : (light.urgency ?? "none")}
                href={`/${locale}/tickets/${light.ticket_id}`}
                aria-label={`${home.number}, ${light.urgency ? t.urgency[light.urgency] : t.notSorted}`}>
                {home.number}
              </Link>
            );
          }} />
        </div>
        <ul className="legend night-foot">
          {urgencies.map((x) => <li key={x}><span className="window lit" data-urgency={x} />{t.urgency[x]}</li>)}
        </ul>
      </Night>
      <main>
        <Nav locale={locale} me={me} />
        <DemoNote t={t} me={me} />
        <div className="title-row">
          <h1>{state ? t.board.done : t.board.title}</h1>
          <Link href={address(path, { q, state: state ? undefined : "answered" })}>{state ? t.board.title : t.board.done}</Link>
        </div>
        <form className="search" action={path}>
          {state && <input type="hidden" name="state" value={state} />}
          {urgency && <input type="hidden" name="urgency" value={urgency} />}
          <input type="search" name="q" defaultValue={q} placeholder={t.board.search} aria-label={t.board.search} maxLength={100} />
          <button className="button">{t.search}</button>
        </form>
        <nav className="filters" aria-label={t.board.filter}>
          {[undefined, ...urgencies].map((x) => (
            <Link key={x ?? "all"} href={address(path, { q, state, urgency: x })} aria-current={x === urgency ? "true" : undefined} scroll={false}>
              {x ? t.urgency[x] : t.board.all} <b>{x ? board.counts[x] : all}</b>
            </Link>
          ))}
        </nav>
        {board.items.length > 0
          ? <ul className="ticket-list">{board.items.map((x) => <TicketRow key={x.id} ticket={x} locale={locale} />)}</ul>
          : <p>{q || urgency || state ? t.board.noneFound : t.board.empty}</p>}
        <Pager locale={locale} path={path} keep={{ q, state, urgency }} list={board} />
      </main>
    </div>
  );
}

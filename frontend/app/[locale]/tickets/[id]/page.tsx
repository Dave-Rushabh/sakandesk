import Link from "next/link";
import { notFound } from "next/navigation";
import { Chat } from "@/components/chat";
import { DemoNote } from "@/components/demo-note";
import { DraftEditor } from "@/components/draft-editor";
import { Form } from "@/components/form";
import { describe } from "@/components/history-text";
import { Nav, Night } from "@/components/shell";

import { Towers } from "@/components/towers";
import { sendMessage, updateTicket } from "@/lib/actions";
import { api, ApiError } from "@/lib/api";
import { signedIn } from "@/lib/guard";
import { dateParts, formatDate, nameOf } from "@/lib/i18n";
import type { TicketDetail } from "@/lib/types";
import { windowColour } from "@/lib/urgency";

async function load(id: number): Promise<TicketDetail> {
  if (!Number.isInteger(id) || id < 1) notFound();
  try {
    return await api.ticket(id);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) notFound();
    throw error;
  }
}

export default async function TicketPage({ params }: PageProps<"/[locale]/tickets/[id]">) {
  const { locale: language, id } = await params;
  const { locale, me, t } = await signedIn(language);
  const ticket = await load(Number(id));
  const [tower, events] = await Promise.all([api.building(ticket.unit.building.id), api.ticketHistory(ticket.id)]);
  const mayReview = me.permissions.includes("review_replies");
  const summary = locale === "ar" ? ticket.summary_ar : ticket.summary_en;
  const building = nameOf(ticket.unit.building, locale);
  const action = (id: number, intent: string, submit: string, busy: string, primary = false, blocked?: string) => (
    <Form action={updateTicket} locale={locale} submit={submit} busy={busy} primary={primary} blocked={blocked}>
      <input type="hidden" name="id" value={id} />
      <input type="hidden" name="intent" value={intent} />
    </Form>
  );
  const noReplies = me.ai_limit_reached ? t.limit.reply : undefined;
  const draft = ticket.status === "awaiting_approval" ? ticket.drafts.findLast((x) => x.status === "pending") : undefined;
  const visit = draft?.proposed_slot ?? ticket.booked_visit;
  const day = visit && dateParts(visit.starts_at, locale);
  const person = ticket.contact_name ?? ticket.tenant.name;
  const bubbles = [
    { id: "first", mine: false, who: person, body: ticket.text, at: ticket.created_at },
    ...ticket.messages.map((x) => ({ id: x.id, mine: x.author === "team", who: x.author === "team" ? (x.staff_name ?? "") : person, body: x.body, at: x.created_at })),
  ];
  const comma = locale === "ar" ? "، " : ", ";
  const colour = windowColour(ticket);
  const urgency = ticket.urgency ? t.urgency[ticket.urgency] : t.notSorted;
  const composer = (
    <Form action={sendMessage} locale={locale} submit={t.ticket.send} busy={t.ticket.sending} className="composer">
      <input type="hidden" name="id" value={ticket.id} />
      <textarea name="body" rows={3} required maxLength={2000} dir="auto" placeholder={t.ticket.more} aria-label={t.ticket.more} />
    </Form>
  );
  return (
    <div className="shell narrow-shell">
      <Night locale={locale} narrow>
        <div className="skyline wide-only">
          <p className="night-place">{building}{comma}{t.ticket.floor.replace("{n}", String(ticket.unit.floor))}</p>
          <p className="night-title">{t.ticket.home.replace("{n}", ticket.unit.number)}</p>
          <Towers buildings={[tower]} locale={locale} captions={false}
            renderHome={(home) => home.id === ticket.unit.id && (
              <span key={home.id} className="window lit here" data-urgency={colour}>{home.number}</span>
            )} />
        </div>
        <div className="home-strip">
          <span className="window lit" data-urgency={colour}>{ticket.unit.number}</span>
          <p><strong>{urgency}</strong>{building}{comma}{t.ticket.floor.replace("{n}", String(ticket.unit.floor))}</p>
        </div>
      </Night>

      <main>
        <Nav locale={locale} me={me} />
        <DemoNote t={t} me={me} />
        <Link className="back" href={`/${locale}`}>{t.ticket.back}</Link>
        <p className="tags">
          <span className="tag wide-only" data-urgency={colour}>{urgency}</span>
          {ticket.has_new_message && <strong className="badge">{t.newMessage}</strong>}
          {ticket.needs_human && colour !== "done" && <strong className="attention">{t.needsHuman}</strong>}
        </p>
        <h1 dir="auto">{summary ?? t.notSorted}</h1>
        <dl className="facts">
          <div><dt>{t.ticket.tenant}</dt><dd><bdi>{ticket.tenant.name}</bdi></dd></div>
          {ticket.contact_name && <div><dt>{t.ticket.contact}</dt><dd><bdi>{ticket.contact_name}</bdi></dd></div>}
          {ticket.contact_phone && <div><dt>{t.ticket.phone}</dt><dd><bdi>{ticket.contact_phone}</bdi></dd></div>}
          <div><dt>{t.ticket.source}</dt><dd>{ticket.source === "website" ? t.ticket.fromWebsite : t.ticket.fromStaff}</dd></div>
          <div><dt>{t.ticket.type}</dt><dd>{ticket.category ? t.category[ticket.category] : t.notSorted}</dd></div>
          <div><dt>{t.ticket.received}</dt><dd>{formatDate(ticket.created_at, locale)}</dd></div>
          <div><dt>{t.ticket.status}</dt><dd>{t.status[ticket.status]}</dd></div>
        </dl>

        {!ticket.reporter_is_on_lease && <p className="warning">{t.ticket.notOnLease}</p>}
        <h2>{t.ticket.chat}</h2>
        <Chat bubbles={bubbles} locale={locale} label={t.ticket.chat} />
        {ticket.source === "staff" && <p className="demo-note">{t.ticket.offline}</p>}
        {ticket.status === "solved" && <p className="approved">{t.ticket.solvedNote}</p>}

        {visit && day && (
          <div className="visit">
            <time className="calendar" dateTime={visit.starts_at}>
              <span>{day.weekday}</span><b>{day.day}</b><span>{day.month}</span>
            </time>
            <p>
              <span className="quiet">{draft?.proposed_slot ? t.ticket.visit : t.ticket.visitBooked}</span>
              <strong><bdi>{day.time}</bdi>{comma}<bdi>{visit.technician}</bdi></strong>
              <span className="quiet">{t.category[visit.category]}</span>
            </p>
          </div>
        )}

        {ticket.status === "new" && (
          action(ticket.id, "triage", t.ticket.sort, t.ticket.sorting, true, me.ai_limit_reached ? t.limit.sort : undefined)
        )}
        {ticket.status === "triaged" && (
          <section className="suggest">
            {!noReplies && <p>{t.ticket.noReply}</p>}
            {action(ticket.id, "draft", t.ticket.write, t.ticket.writing, true, noReplies)}
          </section>
        )}
        {draft ? (
          <section className="suggest">
            <h2 id="draft-title">{t.ticket.suggested}</h2>
            {!mayReview && <p className="demo-note">{t.ticket.waitingForManager}</p>}
            {/* The key starts a fresh box for a new suggestion, and after a saved change. */}
            <DraftEditor key={`${draft.id}-${draft.body_en}-${draft.body_ar}`} draft={draft} language={ticket.reply_language} locale={locale} mayReview={mayReview} />
            <details>
              <summary>{t.ticket.basedOn}</summary>
              <ol>{draft.steps.map((step, index) => <li key={index}>{t.steps[step]}</li>)}</ol>
              {action(ticket.id, "draft", t.ticket.rewrite, t.ticket.writing, false, noReplies)}
            </details>
            <details>
              <summary>{t.ticket.own}</summary>
              <p className="quiet">{t.ticket.ownHelp}</p>
              {composer}
            </details>
          </section>
        ) : composer}
        {ticket.status === "approved" && action(ticket.id, "solve", t.ticket.solve, t.ticket.solving)}

        <details className="trail">
          <summary>{t.ticket.history}</summary>
          <ol>
            {events.map((event) => {
              const { who, what } = describe(event, t);
              return <li key={event.id}><time className="quiet">{formatDate(event.created_at, locale)}</time> <bdi>{who}</bdi>: {what}</li>;
            })}
          </ol>
        </details>
      </main>
    </div>
  );
}

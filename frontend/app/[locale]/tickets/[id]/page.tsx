import Link from "next/link";
import { notFound } from "next/navigation";
import { DemoNote } from "@/components/demo-note";
import { Form } from "@/components/form";
import { describe } from "@/components/history-text";
import { Nav, Night } from "@/components/shell";

import { Towers } from "@/components/towers";
import { updateTicket } from "@/lib/actions";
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
  const action = (id: number, intent: string, submit: string, busy: string, primary = false) => (
    <Form action={updateTicket} locale={locale} submit={submit} busy={busy} primary={primary}>
      <input type="hidden" name="id" value={id} />
      <input type="hidden" name="intent" value={intent} />
    </Form>
  );
  const draft = ticket.drafts.findLast((x) => x.status !== "rejected");
  const visit = draft?.proposed_slot;
  const day = visit && dateParts(visit.starts_at, locale);
  const comma = locale === "ar" ? "، " : ", ";
  const colour = windowColour(ticket);
  const urgency = ticket.urgency ? t.urgency[ticket.urgency] : t.notSorted;
  // Show the tenant's own language first: that is the version they will receive.
  const languages = ticket.tenant.preferred_language === "ar" ? (["ar", "en"] as const) : (["en", "ar"] as const);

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
          {ticket.needs_human && ticket.status !== "approved" && <strong className="attention">{t.needsHuman}</strong>}
        </p>
        <h1 dir="auto">{summary ?? t.notSorted}</h1>
        <blockquote dir="auto">{ticket.text}</blockquote>
        <dl className="facts">
          <div><dt>{t.ticket.tenant}</dt><dd><bdi>{ticket.tenant.name}</bdi></dd></div>
          {ticket.contact_name && <div><dt>{t.ticket.contact}</dt><dd><bdi>{ticket.contact_name}</bdi></dd></div>}
          {ticket.contact_phone && <div><dt>{t.ticket.phone}</dt><dd><bdi>{ticket.contact_phone}</bdi></dd></div>}
          <div><dt>{t.ticket.source}</dt><dd>{ticket.source === "website" ? t.ticket.fromWebsite : t.ticket.fromStaff}</dd></div>
          <div><dt>{t.ticket.type}</dt><dd>{ticket.category ? t.category[ticket.category] : t.notSorted}</dd></div>
          <div><dt>{t.ticket.received}</dt><dd>{formatDate(ticket.created_at, locale)}</dd></div>
          <div><dt>{t.ticket.status}</dt><dd>{t.status[ticket.status]}</dd></div>
        </dl>

        <h2>{draft?.status === "pending" ? t.ticket.drafted : t.ticket.reply}</h2>
        {ticket.status === "new" && (
          action(ticket.id, "triage", t.ticket.sort, t.ticket.sorting, true)
        )}
        {ticket.status === "triaged" && (
          <>
            <p>{t.ticket.noReply}</p>
            {action(ticket.id, "draft", t.ticket.write, t.ticket.writing, true)}
          </>
        )}
        {draft && (
          <>
            {draft.status === "approved" && <p className="approved">{t.ticket.approvedNote}</p>}
            <div className="letters">
              {languages.map((language) => (
                <section className="letter" key={language} lang={language} dir={language === "ar" ? "rtl" : "ltr"}>
                  <h3>{language === "ar" ? "العربية" : "English"}</h3>
                  <p>{language === "ar" ? draft.body_ar : draft.body_en}</p>
                </section>
              ))}
            </div>
            <details>
              <summary>{t.ticket.basedOn}</summary>
              <ol>{draft.steps.map((step, index) => <li key={index}>{t.steps[step]}</li>)}</ol>
            </details>
            {draft.status === "pending" && !mayReview && <p className="demo-note">{t.ticket.waitingForManager}</p>}
            <div className="decision">
              {visit && day && (
                <div className="visit">
                  <time className="calendar" dateTime={visit.starts_at}>
                    <span>{day.weekday}</span><b>{day.day}</b><span>{day.month}</span>
                  </time>
                  <p>
                    <span className="quiet">{draft.status === "approved" ? t.ticket.visitBooked : t.ticket.visit}</span>
                    <strong><bdi>{day.time}</bdi>{comma}<bdi>{visit.technician}</bdi></strong>
                    <span className="quiet">{t.category[visit.category]}</span>
                  </p>
                </div>
              )}
              {draft.status === "pending" && (
                <div className="actions">
                  {mayReview && action(draft.id, "reject", t.ticket.reject, t.ticket.rejecting)}
                  {action(ticket.id, "draft", t.ticket.rewrite, t.ticket.writing)}
                  {mayReview && (
                    <div className="approve">
                      {action(draft.id, "approve", visit ? t.ticket.approveVisit : t.ticket.approve, t.ticket.approving, true)}
                    </div>
                  )}
                </div>
              )}
            </div>
          </>
        )}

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

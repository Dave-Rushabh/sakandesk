import Link from "next/link";
import { notFound } from "next/navigation";
import { DemoNote } from "@/components/demo-note";
import { TicketAction } from "@/components/ticket-action";
import { api, ApiError } from "@/lib/api";
import { dictionaries, formatDate, isLocale } from "@/lib/i18n";
import type { TicketDetail } from "@/lib/types";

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
  const { locale, id } = await params;
  if (!isLocale(locale)) notFound();
  const t = dictionaries[locale];
  const ticket = await load(Number(id));
  const summary = locale === "ar" ? ticket.summary_ar : ticket.summary_en;
  const building = locale === "ar" ? ticket.unit.building.name_ar : ticket.unit.building.name_en;
  const draft = ticket.drafts.findLast((x) => x.status !== "rejected");
  // Show the tenant's own language first: that is the version they will receive.
  const languages = ticket.tenant.preferred_language === "ar" ? (["ar", "en"] as const) : (["en", "ar"] as const);

  return (
    <>
      <DemoNote t={t} />
      <Link className="back" href={`/${locale}`}>{t.ticket.back}</Link>
      <div className="ticket-title">
        <span className="window lit large" data-urgency={ticket.status === "approved" ? "done" : (ticket.urgency ?? "none")}>
          {ticket.unit.number}
        </span>
        <div>
          <h1 dir="auto">{summary ?? t.notSorted}</h1>
          <p>
            {ticket.urgency ? t.urgency[ticket.urgency] : t.notSorted}
            {ticket.needs_human && <strong className="attention">{t.needsHuman}</strong>}
          </p>
        </div>
      </div>

      <div className="ticket-page">
        <section>
          <h2>{t.ticket.message}</h2>
          <blockquote dir="auto">{ticket.text}</blockquote>
          <dl>
            <div><dt>{t.ticket.tenant}</dt><dd><bdi>{ticket.tenant.name}</bdi></dd></div>
            <div><dt>{t.ticket.home}</dt><dd>{building}{locale === "ar" ? "، " : ", "}{t.board.unit} {ticket.unit.number}</dd></div>
            <div><dt>{t.ticket.type}</dt><dd>{ticket.category ? t.category[ticket.category] : t.notSorted}</dd></div>
            <div><dt>{t.ticket.received}</dt><dd>{formatDate(ticket.created_at, locale)}</dd></div>
          </dl>
        </section>

        <section>
          <h2>{t.ticket.reply}</h2>
          {ticket.status === "new" && (
            <TicketAction id={ticket.id} intent="triage" label={t.ticket.sort} busy={t.ticket.sorting} locale={locale} primary />
          )}
          {ticket.status === "triaged" && (
            <>
              <p>{t.ticket.noReply}</p>
              <TicketAction id={ticket.id} intent="draft" label={t.ticket.write} busy={t.ticket.writing} locale={locale} primary />
            </>
          )}
          {draft && (
            <>
              {languages.map((language) => (
                <p className="letter" key={language} lang={language} dir={language === "ar" ? "rtl" : "ltr"}>
                  {language === "ar" ? draft.body_ar : draft.body_en}
                </p>
              ))}
              {draft.proposed_slot && (
                <p className="visit">
                  <span className="quiet">{draft.status === "approved" ? t.ticket.visitBooked : t.ticket.visit}</span>
                  <strong>{formatDate(draft.proposed_slot.starts_at, locale)}{locale === "ar" ? "، " : ", "}<bdi>{draft.proposed_slot.technician}</bdi></strong>
                </p>
              )}
              <details>
                <summary>{t.ticket.basedOn}</summary>
                <ol>{draft.steps.map((step, index) => <li key={index}>{t.steps[step]}</li>)}</ol>
              </details>
              {draft.status === "approved" ? (
                <p className="approved">{t.ticket.approvedNote}</p>
              ) : (
                <div className="actions">
                  <TicketAction id={draft.id} intent="approve" busy={t.ticket.approving} locale={locale} primary
                    label={draft.proposed_slot ? t.ticket.approveVisit : t.ticket.approve} />
                  <TicketAction id={ticket.id} intent="draft" label={t.ticket.rewrite} busy={t.ticket.writing} locale={locale} />
                  <TicketAction id={draft.id} intent="reject" label={t.ticket.reject} busy={t.ticket.rejecting} locale={locale} />
                </div>
              )}
            </>
          )}
        </section>
      </div>
    </>
  );
}

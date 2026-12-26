import Link from "next/link";
import { notFound } from "next/navigation";
import { DemoNote } from "@/components/demo-note";
import { Nav, Night } from "@/components/shell";
import { TicketAction } from "@/components/ticket-action";
import { Towers } from "@/components/towers";
import { api, ApiError } from "@/lib/api";
import { dateParts, dictionaries, formatDate, isLocale } from "@/lib/i18n";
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
  const { locale, id } = await params;
  if (!isLocale(locale)) notFound();
  const t = dictionaries[locale];
  const [ticket, units] = await Promise.all([load(Number(id)), api.units()]);
  const summary = locale === "ar" ? ticket.summary_ar : ticket.summary_en;
  const building = locale === "ar" ? ticket.unit.building.name_ar : ticket.unit.building.name_en;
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
          <Towers units={units.filter((x) => x.building.id === ticket.unit.building.id)} locale={locale} captions={false}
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
        <Nav locale={locale} />
        <DemoNote t={t} />
        <Link className="back" href={`/${locale}`}>{t.ticket.back}</Link>
        <p className="tags">
          <span className="tag wide-only" data-urgency={colour}>{urgency}</span>
          {ticket.needs_human && ticket.status !== "approved" && <strong className="attention">{t.needsHuman}</strong>}
        </p>
        <h1 dir="auto">{summary ?? t.notSorted}</h1>
        <blockquote dir="auto">{ticket.text}</blockquote>
        <dl className="facts">
          <div><dt>{t.ticket.tenant}</dt><dd><bdi>{ticket.tenant.name}</bdi></dd></div>
          <div><dt>{t.ticket.type}</dt><dd>{ticket.category ? t.category[ticket.category] : t.notSorted}</dd></div>
          <div><dt>{t.ticket.received}</dt><dd>{formatDate(ticket.created_at, locale)}</dd></div>
          <div><dt>{t.ticket.status}</dt><dd>{t.status[ticket.status]}</dd></div>
        </dl>

        <h2>{draft?.status === "pending" ? t.ticket.drafted : t.ticket.reply}</h2>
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
                  <TicketAction id={draft.id} intent="reject" label={t.ticket.reject} busy={t.ticket.rejecting} locale={locale} />
                  <TicketAction id={ticket.id} intent="draft" label={t.ticket.rewrite} busy={t.ticket.writing} locale={locale} />
                  <div className="approve">
                    <TicketAction id={draft.id} intent="approve" busy={t.ticket.approving} locale={locale} primary
                      label={visit ? t.ticket.approveVisit : t.ticket.approve} />
                  </div>
                </div>
              )}
            </div>
          </>
        )}
      </main>
    </div>
  );
}

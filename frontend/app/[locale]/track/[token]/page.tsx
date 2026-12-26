import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Chat } from "@/components/chat";
import { Form } from "@/components/form";
import { Live } from "@/components/live";
import { LanguageSwitch } from "@/components/shell";
import { CopyLink, ReplyNotice } from "@/components/track-tools";
import { writeToTeam } from "@/lib/actions";
import { ApiError, intake } from "@/lib/api";
import { dictionaries, fill, formatDate, isLocale, nameOf } from "@/lib/i18n";
import type { TrackedTicket } from "@/lib/types";

// The address contains the tenant's secret, so search engines must not list it.
export const metadata: Metadata = { robots: { index: false, follow: false } };

async function load(token: string): Promise<TrackedTicket> {
  if (!intake.enabled()) notFound();
  try {
    return await intake.track(token);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) notFound();
    throw error;
  }
}

/** The tenant's own page for one request. The link is the key: whoever has it can read and write. */
export default async function Track({ params }: PageProps<"/[locale]/track/[token]">) {
  const { locale, token } = await params;
  if (!isLocale(locale)) notFound();
  const all = dictionaries[locale];
  const t = all.track;
  const ticket = await load(token);
  const visit = ticket.booked_visit;
  const comma = locale === "ar" ? "، " : ", ";
  const lastReply = ticket.messages.findLast((x) => x.author === "team");
  const solved = ticket.status === "solved";
  const weAnsweredLast = ticket.messages.at(-1)?.author === "team";

  const title = solved ? t.solved
    : !lastReply ? t.received
    : !weAnsweredLast ? t.message
    : visit ? t.booked : t.replied;

  const steps = [
    { done: true, title: t.stepReceived, text: formatDate(ticket.created_at, locale) },
    ticket.category
      ? { done: true, title: t.stepIdentified, text: all.category[ticket.category] + (ticket.urgency ? comma + all.urgency[ticket.urgency] : "") }
      : { done: false, title: t.stepIdentified, text: t.stepIdentifying },
    { done: Boolean(lastReply), title: t.stepReplied, text: lastReply ? t.stepReplyHelp : t.stepReplying },
    ...(visit ? [{ done: true, title: t.stepVisit, text: formatDate(visit.starts_at, locale) + comma + visit.technician }] : []),
    { done: solved, title: t.stepSolved, text: t.stepSolvedHelp },
  ];
  const current = steps.findIndex((step) => !step.done);
  const bubbles = [
    { id: "first", mine: true, who: t.you, body: ticket.text, at: ticket.created_at },
    ...ticket.messages.map((x) => ({ id: x.id, mine: x.author === "tenant", who: x.author === "tenant" ? t.you : t.team, body: x.body, at: x.created_at })),
  ];

  return (
    <div className="track">
      <Live url={`/live/${encodeURIComponent(token)}`} evenWhenHidden />
      <ReplyNotice token={token} lastReply={lastReply?.id ?? 0} locale={locale} />
      <header>
        <div className="tenant-bar"><Link href={`/${locale}/report`}>{all.report.site}</Link><LanguageSwitch locale={locale} /></div>
        <h1>{title}</h1>
        <p>{fill(t.ticket, { n: ticket.id })}{comma}{nameOf(ticket.unit.building, locale)} {ticket.unit.number}</p>
      </header>
      <main>
        <section>
          <h2>{t.progress}</h2>
          <ol className="progress">
            {steps.map((step, index) => (
              <li key={step.title} data-state={step.done ? "done" : index === current ? "now" : "later"} aria-current={index === current ? "step" : undefined}>
                <strong>{step.title}</strong><span>{step.text}</span>
              </li>
            ))}
          </ol>
          <div className="keep">
            <strong>{t.keep}</strong>
            <p>{t.keepHelp}</p>
            <CopyLink locale={locale} />
          </div>
        </section>
        <section id="chat">
          <h2>{t.chat}</h2>
          <Chat bubbles={bubbles} locale={locale} label={t.chat} />
          {!lastReply && <p className="wait">{t.wait} {t.live}</p>}
          <Form action={writeToTeam} locale={locale} submit={t.send} busy={t.sending} className="composer">
            <input type="hidden" name="token" value={token} />
            <textarea name="body" rows={2} required maxLength={2000} dir="auto" placeholder={t.write} aria-label={t.write} />
          </Form>
          <p><Link href={`/${locale}/report`}>{t.another}</Link></p>
        </section>
      </main>
    </div>
  );
}

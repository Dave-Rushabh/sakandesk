import { notFound } from "next/navigation";
import { PublicDemoNote } from "@/components/demo-note";
import { ReportForm } from "@/components/report-form";
import { SavedRequests } from "@/components/saved-requests";
import { LanguageSwitch } from "@/components/shell";
import { intake } from "@/lib/api";
import { dictionaries, isLocale } from "@/lib/i18n";

/** An example of the property company's own website, where tenants report a problem. */
export default async function Report({ params }: PageProps<"/[locale]/report">) {
  const { locale } = await params;
  if (!isLocale(locale) || !intake.enabled()) notFound();
  const t = dictionaries[locale].report;
  return (
    <div className="shell tenant">
      <aside>
        <div className="tenant-bar"><b>{t.site}</b><LanguageSwitch locale={locale} /></div>
        <p className="tenant-question">{t.question}</p>
        <p className="tenant-note">{t.note}</p>
      </aside>
      <main className="centred">
        <PublicDemoNote t={dictionaries[locale]} />
        <SavedRequests locale={locale} />
        <ReportForm buildings={await intake.buildings()} locale={locale} reference={`web-${crypto.randomUUID()}`} />
      </main>
    </div>
  );
}

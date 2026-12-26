import { ImportForm } from "@/components/import-form";
import { Office } from "@/components/shell";
import { signedIn } from "@/lib/guard";

export default async function ImportPage({ params }: PageProps<"/[locale]/import">) {
  const { locale, me, t: all } = await signedIn((await params).locale, "import_data");
  const t = all.import;
  return (
    <Office locale={locale} me={me} title={t.title} help={t.help}>
      <ol className="steps">
        {t.steps.map(([title, text], index) => (
          <li key={title}>
            <strong>{index + 1}. {title}</strong>
            <span>{text}</span>
            {index === 0 && (
              <span className="downloads">
                <a href="/templates/sakandesk-homes.xlsx" download>{t.excel}</a>
                <a href="/templates/sakandesk-homes.csv" download>{t.csv}</a>
              </span>
            )}
          </li>
        ))}
      </ol>
      <ImportForm locale={locale} />
    </Office>
  );
}

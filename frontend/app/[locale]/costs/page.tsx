import { notFound } from "next/navigation";
import { DemoNote } from "@/components/demo-note";
import { Nav, Night } from "@/components/shell";
import { api } from "@/lib/api";
import { dictionaries, isLocale } from "@/lib/i18n";

const dollars = (value: number) => `$${value.toFixed(value > 0 && value < 0.1 ? 4 : 2)}`;

export default async function Costs({ params }: PageProps<"/[locale]/costs">) {
  const { locale } = await params;
  if (!isLocale(locale)) notFound();
  const t = dictionaries[locale];
  const report = await api.costs();
  const percent = Math.min(100, Math.round((report.spent_today_usd / report.daily_budget_usd) * 100)) || 0;
  // <bdi> keeps "$0.50" in one piece inside Arabic text.
  const headline = t.costs.today.split(/(\{spent\}|\{limit\})/).map((part, index) =>
    part === "{spent}" ? <bdi key={index}>{dollars(report.spent_today_usd)}</bdi>
    : part === "{limit}" ? <bdi key={index}>{dollars(report.daily_budget_usd)}</bdi> : part);
  return (
    <div className="stacked">
      <Night locale={locale}>
        <Nav locale={locale} />
        <div className="budget">
          <h1>{headline}</h1>
          <div className="meter" role="img" aria-label={t.costs.used.replace("{n}", String(percent))}>
            <div style={{ inlineSize: `${percent}%` }} />
          </div>
          <p>{t.costs.limitHelp}</p>
        </div>
      </Night>
      <main>
        <DemoNote t={t} />
        {report.rows.length > 0 && <h2>{t.costs.total.replace("{n}", dollars(report.total_usd))}</h2>}
      {report.rows.length === 0 ? <p>{t.costs.empty}</p> : (
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>{t.costs.task}</th><th>{t.costs.model}</th><th>{t.costs.calls}</th><th>{t.costs.tokensIn}</th>
                <th>{t.costs.tokensOut}</th><th>{t.costs.cached}</th><th>{t.costs.time}</th><th>{t.costs.cost}</th>
              </tr>
            </thead>
            <tbody>
              {report.rows.map((row) => (
                <tr key={row.model + row.purpose}>
                  <td>{t.costs.purposes[row.purpose] ?? row.purpose}</td><td><bdi>{row.model}</bdi></td>
                  <td>{row.calls}</td><td>{row.input_tokens.toLocaleString("en")}</td>
                  <td>{row.output_tokens.toLocaleString("en")}</td><td>{row.cache_read_tokens.toLocaleString("en")}</td>
                  <td><bdi>{(row.average_latency_ms / 1000).toFixed(1)} s</bdi></td><td><bdi>{dollars(row.cost_usd)}</bdi></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      </main>
    </div>
  );
}

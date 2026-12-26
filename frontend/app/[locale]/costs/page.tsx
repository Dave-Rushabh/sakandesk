import { notFound } from "next/navigation";
import { DemoNote } from "@/components/demo-note";
import { api } from "@/lib/api";
import { dictionaries, isLocale } from "@/lib/i18n";

const dollars = (value: number) => `$${value.toFixed(value > 0 && value < 0.1 ? 4 : 2)}`;

export default async function Costs({ params }: PageProps<"/[locale]/costs">) {
  const { locale } = await params;
  if (!isLocale(locale)) notFound();
  const t = dictionaries[locale];
  const report = await api.costs();
  return (
    <>
      <DemoNote t={t} />
      <h1>{t.costs.title}</h1>
      <dl className="cost-summary">
        <div><dt>{t.costs.today}</dt><dd dir="ltr">{dollars(report.spent_today_usd)}</dd></div>
        <div><dt>{t.costs.limit}</dt><dd dir="ltr">{dollars(report.daily_budget_usd)}</dd></div>
        <div><dt>{t.costs.total}</dt><dd dir="ltr">{dollars(report.total_usd)}</dd></div>
      </dl>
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
    </>
  );
}

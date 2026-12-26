"use client";
import { useState, useTransition } from "react";
import { importHomes, type ImportState } from "@/lib/actions";
import { dictionaries, fill, plural, type Locale } from "@/lib/i18n";

const MAX_BYTES = 4 * 1024 * 1024;

/** Choosing a file checks it. Saving is a second, separate step. */
export function ImportForm({ locale }: { locale: Locale }) {
  const { import: t, errors } = dictionaries[locale];
  const [file, setFile] = useState<File | null>(null);
  const [state, setState] = useState<ImportState>({});
  const [pending, start] = useTransition();
  const translate = (text: string) => t.problems[text] ?? text;
  const report = state.report;

  const send = (chosen: File, save: boolean) =>
    start(async () => {
      const form = new FormData();
      form.set("file", chosen);
      form.set("save", String(save));
      setState(await importHomes(form));
    });

  function choose(chosen: File | undefined) {
    if (!chosen) return;
    setFile(chosen);
    setState({});
    if (chosen.size > MAX_BYTES) setState({ problem: t.tooBig });
    else send(chosen, false);
  }

  return (
    <>
      <div className="drop">
        <p><strong dir="auto">{file?.name ?? t.choose}</strong><span className="quiet">{t.types}</span></p>
        <label className="button">
          {file ? t.another : t.choose}
          <input type="file" accept=".xlsx,.csv,.json" disabled={pending}
            onChange={(event) => { choose(event.target.files?.[0]); event.target.value = ""; }} />
        </label>
      </div>
      <div aria-live="polite">
        {pending && <p>{report ? t.saving : t.checking}</p>}
        {state.error && <p className="error">{errors[state.error]}</p>}
        {state.problem && <p className="error" dir="auto">{translate(state.problem)}</p>}
        {report && report.problem_count > 0 && (
          <>
            <h2>{plural(t.correct, report.problem_count, locale)}</h2>
            <p>{t.correctHelp}</p>
            <div className="table-scroll" tabIndex={0}>
              <table>
                <thead><tr><th>{t.row}</th><th>{t.column}</th><th>{t.problem}</th></tr></thead>
                <tbody>
                  {report.problems.map((item, index) => (
                    <tr key={index}><td>{item.row}</td><td><bdi>{item.column}</bdi></td><td className="wraps" dir="auto">{translate(item.problem)}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
        {report && report.problem_count === 0 && (
          <>
            <h2>{report.saved ? t.saved : t.ready}</h2>
            <dl className="counts">
              {(Object.keys(t.counts) as (keyof typeof t.counts)[]).map((key) => (
                <div key={key}><dt>{t.counts[key]}</dt><dd>{report[key].toLocaleString("en")}</dd></div>
              ))}
            </dl>
            {!report.saved && file && (
              <button className="button primary" disabled={pending} onClick={() => send(file, true)}>
                {pending ? t.saving : fill(t.save, { n: report.rows.toLocaleString("en") })}
              </button>
            )}
          </>
        )}
      </div>
    </>
  );
}

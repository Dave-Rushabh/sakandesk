import Link from "next/link";
import { describe } from "@/components/history-text";
import { one, pageNumber, Pager } from "@/components/pager";
import { Office } from "@/components/shell";
import { api } from "@/lib/api";
import { signedIn } from "@/lib/guard";
import { formatDate } from "@/lib/i18n";
import type { Action } from "@/lib/types";

export default async function HistoryPage({ params, searchParams }: PageProps<"/[locale]/history">) {
  const { locale, me, t: all } = await signedIn((await params).locale, "see_history");
  const t = all.history;
  const search = await searchParams;
  const q = one(search.q)?.slice(0, 100);
  const action = Object.keys(t.actions).find((x) => x === one(search.action)) as Action | undefined;
  const list = await api.history({ q, action, page: pageNumber(search.page) });
  const path = `/${locale}/history`;
  return (
    <Office locale={locale} me={me} title={t.title} help={t.help}>
      <form className="search" action={path}>
        <input type="search" name="q" defaultValue={q} placeholder={t.search} aria-label={t.search} maxLength={100} />
        <select name="action" defaultValue={action ?? ""} aria-label={t.action}>
          <option value="">{t.all}</option>
          {Object.entries(t.actions).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
        <button className="button">{all.search}</button>
      </form>
      {list.items.length === 0 ? <p>{t.empty}</p> : (
        <div className="table-scroll" tabIndex={0}>
          <table className="history-table">
            <thead><tr><th>{t.when}</th><th>{t.who}</th><th>{t.what}</th><th>{t.home}</th></tr></thead>
            <tbody>
              {list.items.map((event) => {
                const { who, what } = describe(event, all);
                return (
                  <tr key={event.id}>
                    <td><time dateTime={event.created_at}>{formatDate(event.created_at, locale)}</time></td>
                    <td><bdi>{who}</bdi></td>
                    <td className="wraps">{what}</td>
                    <td>{event.ticket_id && <Link className="window" data-urgency="done" href={`/${locale}/tickets/${event.ticket_id}`}>{event.unit_number}</Link>}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      <Pager locale={locale} path={path} keep={{ q, action }} list={list} />
    </Office>
  );
}

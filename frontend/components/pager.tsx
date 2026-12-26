import Link from "next/link";
import { dictionaries, fill, type Locale } from "@/lib/i18n";

export type Search = Record<string, string | string[] | undefined>;

/** One text value from the address, or undefined. ?q=a&q=b gives a list, which is ignored. */
export const one = (value: string | string[] | undefined) => (typeof value === "string" && value.trim() ? value.trim() : undefined);

export const pageNumber = (value: string | string[] | undefined) => {
  const page = Number(one(value));
  return Number.isInteger(page) && page >= 1 && page <= 10_000 ? page : 1;
};

/** Build an address, leaving out everything that is empty. */
export function address(path: string, values: Record<string, string | number | undefined>) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(values)) if (value !== undefined && value !== "") query.set(key, String(value));
  return query.size ? `${path}?${query}` : path;
}

export function Pager({ locale, path, keep, list }: {
  locale: Locale; path: string; keep: Record<string, string | undefined>; list: { total: number; page: number; page_size: number };
}) {
  const t = dictionaries[locale].pages;
  const last = Math.ceil(list.total / list.page_size);
  if (last <= 1 && list.page === 1) return null;
  const from = Math.min((list.page - 1) * list.page_size + 1, list.total);
  const to = Math.min(list.page * list.page_size, list.total);
  const step = (page: number, label: string, possible: boolean) =>
    possible
      ? <Link className="button" href={address(path, { ...keep, page: page > 1 ? page : undefined })}>{label}</Link>
      : <span className="button off">{label}</span>;
  return (
    <nav className="pager" aria-label={t.label}>
      {step(Math.min(list.page - 1, Math.max(last, 1)), t.previous, list.page > 1)}
      <span>{fill(t.range, { from, to, total: list.total })}</span>
      {step(list.page + 1, t.next, list.page < last)}
    </nav>
  );
}

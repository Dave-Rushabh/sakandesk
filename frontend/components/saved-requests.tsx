"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { checkRequests, type SavedStatus } from "@/lib/actions";
import { dictionaries, fill, nameOf, type Locale } from "@/lib/i18n";
import { forget, readSaved } from "@/lib/saved-requests";

/** Notifications for the tenant: the requests from this device, and which have a new reply. */
export function SavedRequests({ locale }: { locale: Locale }) {
  const { report: t, track } = dictionaries[locale];
  const [list, setList] = useState<(SavedStatus & { isNew: boolean })[]>([]);
  const load = useCallback(async () => {
    const saved = readSaved();
    if (saved.length === 0 || document.hidden) return;
    const seen = new Map(saved.map((x) => [x.token, x.seen]));
    setList((await checkRequests(saved.map((x) => x.token))).map((x) => ({ ...x, isNew: x.lastReply > (seen.get(x.token) ?? 0) })));
  }, []);
  useEffect(() => {
    load();
    const timer = setInterval(load, 20_000);
    return () => clearInterval(timer);
  }, [load]);

  if (list.length === 0) return null;
  return (
    <section className="saved">
      <h2>{t.saved}</h2>
      <ul>
        {list.map((item) => (
          <li key={item.token}>
            <Link href={`/${locale}/track/${item.token}`}>{fill(track.ticket, { n: item.id })}</Link>
            <span className="quiet">{nameOf(item.place, locale)} {item.unit}</span>
            {item.isNew && <strong className="badge">{t.newReply}</strong>}
            <button type="button" className="plain" onClick={() => { forget(item.token); setList(list.filter((x) => x !== item)); }}>{t.remove}</button>
          </li>
        ))}
      </ul>
    </section>
  );
}

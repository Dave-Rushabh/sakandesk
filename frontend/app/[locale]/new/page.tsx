import Link from "next/link";
import { DemoNote } from "@/components/demo-note";
import { Form } from "@/components/form";
import { address, one, pageNumber, Pager } from "@/components/pager";
import { Nav, Night } from "@/components/shell";
import { Towers } from "@/components/towers";
import { createTicket } from "@/lib/actions";
import { api } from "@/lib/api";
import { signedIn } from "@/lib/guard";
import { nameOf } from "@/lib/i18n";

/** Two steps, kept in the address: find the home (?q=504), then write (?building=1&home=20). */
export default async function NewRequest({ params, searchParams }: PageProps<"/[locale]/new">) {
  const { locale, me, t: all } = await signedIn((await params).locale);
  const t = all.form;
  const search = await searchParams;
  const q = one(search.q)?.slice(0, 100);
  const path = `/${locale}/new`;
  const list = await api.homes({ q, page: pageNumber(search.page) });

  // Draw the chosen building, or the first two that were found.
  const chosenBuilding = pageNumber(search.building);
  const ids = one(search.building) ? [chosenBuilding] : [...new Set(list.items.map((x) => x.building.id))].slice(0, 2);
  const buildings = (await Promise.all(ids.map((id) => api.building(id).catch(() => null)))).filter((x) => x !== null);
  const homeId = pageNumber(search.home);
  const building = one(search.home) ? buildings.find((x) => x.units.some((unit) => unit.id === homeId)) : undefined;
  const home = building?.units.find((unit) => unit.id === homeId && unit.tenant_name);

  return (
    <div className="shell">
      <Night locale={locale}>
        <div className="skyline">
          <p className="night-title">{t.pick}</p>
          <Towers buildings={buildings} locale={locale} renderHome={(unit) =>
            unit.tenant_name && (
              <Link key={unit.id} className="window lived" aria-current={unit.id === home?.id ? "true" : undefined}
                aria-label={`${unit.number}, ${unit.tenant_name}`} scroll={false}
                href={address(path, { building: buildings.find((x) => x.units.includes(unit))?.id, home: unit.id })}>
                {unit.number}
              </Link>
            )} />
        </div>
        <p className="night-foot">{t.pickHelp}</p>
      </Night>
      <main>
        <Nav locale={locale} me={me} />
        <DemoNote t={all} me={me} />
        <h1>{t.title}</h1>
        {home && building ? (
          <>
            <div className="chosen">
              <span className="window">{home.number}</span>
              <p><strong><bdi>{home.tenant_name}</bdi></strong><span className="quiet">{nameOf(building, locale)}</span></p>
              <Link href={path}>{t.change}</Link>
            </div>
            <Form action={createTicket} locale={locale} submit={t.submit} busy={t.saving} className="fields">
              <input type="hidden" name="unit_id" value={home.id} />
              <label htmlFor="text">{t.message}</label>
              <textarea id="text" name="text" required minLength={5} maxLength={2000} rows={7} dir="auto" aria-describedby="hint" />
              <p id="hint" className="quiet">{t.hint}</p>
            </Form>
          </>
        ) : (
          <>
            <form className="search" action={path}>
              <input type="search" name="q" defaultValue={q} placeholder={t.findHelp} aria-label={t.find} maxLength={100} />
              <button className="button">{all.search}</button>
            </form>
            {list.items.length === 0 ? <p>{t.none}</p> : (
              <ul className="ticket-list">
                {list.items.map((unit) => (
                  <li key={unit.id}>
                    <Link className="home-row" href={address(path, { building: unit.building.id, home: unit.id })}>
                      <span className="window">{unit.number}</span>
                      <strong><bdi>{unit.tenant_name}</bdi></strong>
                      <span className="quiet">{nameOf(unit.building, locale)}</span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
            <Pager locale={locale} path={path} keep={{ q }} list={list} />
          </>
        )}
      </main>
    </div>
  );
}

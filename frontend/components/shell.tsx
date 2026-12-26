"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { signOut } from "@/lib/actions";
import { Live } from "./live";
import { dictionaries, type Locale } from "@/lib/i18n";
import type { Me } from "@/lib/types";

/** Opens the same page in the other language. A full page load resets the reading direction. */
export function LanguageSwitch({ locale }: { locale: Locale }) {
  const other = locale === "en" ? "ar" : "en";
  const path = usePathname().replace(/^\/(en|ar)/, `/${other}`);
  return <a className="language" href={path} lang={other} hrefLang={other}>{dictionaries[locale].nav.otherLanguage}</a>;
}

/** Page links for this person's role. On small screens the same element becomes a bar at the bottom. */
export function Nav({ locale, me }: { locale: Locale; me: Me }) {
  const t = dictionaries[locale].nav;
  const path = usePathname();
  const link = (page: string, label: string, className?: string) => {
    const href = `/${locale}${page}`;
    return <Link className={className} href={href} aria-current={path === href ? "page" : undefined}>{label}</Link>;
  };
  const can = (permission: Me["permissions"][number]) => me.permissions.includes(permission);

  return (
    <nav className="nav" aria-label={t.label}>
      <Live url="/live" />
      <span className="with-badge">
        {link("", t.board)}
        {me.new_messages > 0 && <span className="badge" title={dictionaries[locale].newMessage}>{me.new_messages}</span>}
      </span>
      {can("see_history") && link("/history", t.history, "wide-only")}
      {can("see_costs") && link("/costs", t.costs, "wide-only")}
      <LanguageSwitch locale={locale} />
      <details className="menu" onBlur={(event) => {
        // Close when the focus leaves the menu, for example after a click elsewhere.
        if (!event.currentTarget.contains(event.relatedTarget)) event.currentTarget.open = false;
      }}>
        <summary><bdi>{me.name}</bdi></summary>
        <div className="menu-list" tabIndex={-1}>
          <p className="quiet">{dictionaries[locale].role[me.role]}</p>
          {can("see_history") && link("/history", t.history, "small-only")}
          {can("see_costs") && link("/costs", t.costs, "small-only")}
          {can("import_data") && link("/import", t.import)}
          {can("manage_staff") && link("/staff", t.staff)}
          {link("/account", t.account)}
          <form action={signOut}>
            <input type="hidden" name="locale" value={locale} />
            <button>{t.signOut}</button>
          </form>
        </div>
      </details>
      <Link className="button primary" href={`/${locale}/new`}>{t.new}</Link>
    </nav>
  );
}

/** The dark panel. Beside the page on wide screens, on top of it on small ones. */
export function Night({ locale, children, narrow = false }: { locale: Locale; children: ReactNode; narrow?: boolean }) {
  return (
    <aside className={narrow ? "night narrow-night" : "night"}>
      <div className="night-bar">
        <Link className="brand" href={`/${locale}`}>{dictionaries[locale].appName}</Link>
        <LanguageSwitch locale={locale} />
      </div>
      {children}
    </aside>
  );
}

/** Pages without a building: the dark panel lies across the top. */
export function Office({ locale, me, title, help, extra, children }: {
  locale: Locale; me: Me; title: ReactNode; help?: string; extra?: ReactNode; children: ReactNode;
}) {
  return (
    <div className="stacked">
      <Night locale={locale}>
        <Nav locale={locale} me={me} />
        <div className="heading">
          <h1>{title}</h1>
          {extra}
          {help && <p>{help}</p>}
        </div>
      </Night>
      <main>{children}</main>
    </div>
  );
}

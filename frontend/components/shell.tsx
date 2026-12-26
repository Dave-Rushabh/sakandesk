"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { dictionaries, type Locale } from "@/lib/i18n";

/** Opens the same page in the other language. A full page load resets the reading direction. */
function LanguageSwitch({ locale }: { locale: Locale }) {
  const other = locale === "en" ? "ar" : "en";
  const path = usePathname().replace(/^\/(en|ar)/, `/${other}`);
  return <a className="language" href={path} lang={other} hrefLang={other}>{dictionaries[locale].nav.otherLanguage}</a>;
}

/** Page links. On small screens the same element becomes a bar at the bottom. */
export function Nav({ locale }: { locale: Locale }) {
  const t = dictionaries[locale].nav;
  const path = usePathname();
  const current = (href: string) => (path === href ? ("page" as const) : undefined);
  return (
    <nav className="nav" aria-label={t.label}>
      <Link href={`/${locale}`} aria-current={current(`/${locale}`)}>{t.board}</Link>
      <Link href={`/${locale}/costs`} aria-current={current(`/${locale}/costs`)}>{t.costs}</Link>
      <LanguageSwitch locale={locale} />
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

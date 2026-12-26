import "@fontsource-variable/readex-pro/wght.css";
import "../globals.css";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { LanguageSwitch } from "@/components/language-switch";
import { dictionaries, direction, isLocale } from "@/lib/i18n";

export const dynamic = "force-dynamic"; // Every page shows live data.

export async function generateMetadata({ params }: LayoutProps<"/[locale]">): Promise<Metadata> {
  const { locale } = await params;
  return { title: dictionaries[isLocale(locale) ? locale : "en"].appName };
}

export default async function Layout({ children, params }: LayoutProps<"/[locale]">) {
  const { locale } = await params;
  if (!isLocale(locale)) notFound();
  const t = dictionaries[locale];
  return (
    // dir="rtl" mirrors the whole layout, because globals.css uses start/end, not left/right.
    <html lang={locale} dir={direction(locale)}>
      <body>
        <header className="top">
          <Link className="brand" href={`/${locale}`}>{t.appName}</Link>
          <nav aria-label={t.nav.label}>
            <Link href={`/${locale}`}>{t.nav.board}</Link>
            <Link href={`/${locale}/costs`}>{t.nav.costs}</Link>
          </nav>
          <LanguageSwitch to={locale === "en" ? "ar" : "en"} label={t.nav.otherLanguage} />
          <Link className="button primary" href={`/${locale}/new`}>{t.nav.new}</Link>
        </header>
        <main>{children}</main>
      </body>
    </html>
  );
}

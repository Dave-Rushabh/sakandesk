import "@fontsource-variable/readex-pro/wght.css";
import "../globals.css";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { dictionaries, direction, isLocale } from "@/lib/i18n";

export const dynamic = "force-dynamic"; // Every page shows live data.

export async function generateMetadata({ params }: LayoutProps<"/[locale]">): Promise<Metadata> {
  const { locale } = await params;
  return { title: dictionaries[isLocale(locale) ? locale : "en"].appName };
}

export default async function Layout({ children, params }: LayoutProps<"/[locale]">) {
  const { locale } = await params;
  if (!isLocale(locale)) notFound();
  return (
    // dir="rtl" mirrors the whole layout, because globals.css uses start/end, not left/right.
    <html lang={locale} dir={direction(locale)}>
      <body>{children}</body>
    </html>
  );
}

"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { dictionaries } from "@/lib/i18n";

export default function NotFound() {
  const locale = useParams().locale === "ar" ? "ar" : "en";
  const t = dictionaries[locale].errors;
  return (
    <main className="message">
      <h1>{t.notFound}</h1>
      <Link className="button primary" href={`/${locale}`}>{t.home}</Link>
    </main>
  );
}

"use client";
import { useParams } from "next/navigation";
import { dictionaries } from "@/lib/i18n";

export default function ErrorPage() {
  const t = dictionaries[useParams().locale === "ar" ? "ar" : "en"].errors;
  return (
    <main className="message">
      <h1>{t.title}</h1>
      <p>{t.offline}</p>
      <button className="button primary" onClick={() => window.location.reload()}>{t.retry}</button>
    </main>
  );
}

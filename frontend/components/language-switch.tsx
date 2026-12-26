"use client";
import { usePathname } from "next/navigation";

/** Opens the same page in the other language. A full page load resets the reading direction. */
export function LanguageSwitch({ to, label }: { to: "en" | "ar"; label: string }) {
  const path = usePathname().replace(/^\/(en|ar)/, `/${to}`);
  return <a className="language" href={path} lang={to} hrefLang={to}>{label}</a>;
}

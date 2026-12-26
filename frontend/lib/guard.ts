import "server-only";
import { notFound, redirect } from "next/navigation";
import { cache } from "react";
import { api, ApiError } from "./api";
import { dictionaries, isLocale, type Locale } from "./i18n";
import type { Me, Permission } from "./types";

const loadMe = cache(() => api.me());

/**
 * Every staff page starts with this. It decides what to show; the API checks the same
 * permission again for every request, so hiding a button is never the only protection.
 */
export async function signedIn(value: string, permission: Permission = "handle_requests") {
  if (!isLocale(value)) notFound();
  const locale: Locale = value;
  let me: Me;
  try {
    me = await loadMe();
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) redirect(`/${locale}/sign-in`);
    throw error;
  }
  if (me.must_change_password) redirect(`/${locale}/account`);
  if (!me.permissions.includes(permission)) redirect(`/${locale}`);
  return { locale, me, t: dictionaries[locale] };
}

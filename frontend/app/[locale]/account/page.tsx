import { notFound, redirect } from "next/navigation";
import { Form } from "@/components/form";
import { Night } from "@/components/shell";
import { changePassword } from "@/lib/actions";
import { api, ApiError } from "@/lib/api";
import { dictionaries, isLocale } from "@/lib/i18n";
import type { Me } from "@/lib/types";

// Doesn't use signedIn(), which sends new people here until they have chosen a password.
export default async function Account({ params }: PageProps<"/[locale]/account">) {
  const { locale } = await params;
  if (!isLocale(locale)) notFound();
  const t = dictionaries[locale].account;
  let me: Me;
  try {
    me = await api.me();
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) redirect(`/${locale}/sign-in`);
    throw error;
  }
  return (
    <div className="stacked">
      <Night locale={locale}><div className="heading"><h1>{t.title}</h1><p><bdi>{me.name}</bdi></p></div></Night>
      <main>
        {me.must_change_password && <p className="demo-note">{t.first}</p>}
        <Form action={changePassword} locale={locale} submit={t.submit} busy={t.busy} className="fields">
          <label htmlFor="current">{t.current}</label>
          <input id="current" name="current_password" type="password" autoComplete="current-password" required maxLength={128} dir="ltr" />
          <label htmlFor="next">{t.next}</label>
          <input id="next" name="new_password" type="password" autoComplete="new-password" required minLength={12} maxLength={128} dir="ltr" aria-describedby="hint" />
          <p id="hint" className="quiet">{t.hint}</p>
        </Form>
      </main>
    </div>
  );
}

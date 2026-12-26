import { notFound } from "next/navigation";
import { PublicDemoNote } from "@/components/demo-note";
import { Form } from "@/components/form";
import { Night } from "@/components/shell";
import { Towers } from "@/components/towers";
import { signIn } from "@/lib/actions";
import { api } from "@/lib/api";
import { dictionaries, isLocale } from "@/lib/i18n";
import type { UnitView, Urgency } from "@/lib/types";

// A drawing for the sign-in page. It never shows real homes to someone who isn't signed in.
const units: UnitView[] = Array.from({ length: 36 }, (_, i) => ({ id: i, floor: Math.floor(i / 4), number: "", tenant_name: null }));
const lights: Record<number, Urgency> = { 28: "low", 21: "emergency", 19: "high", 10: "normal" };

export default async function SignIn({ params }: PageProps<"/[locale]/sign-in">) {
  const { locale } = await params;
  if (!isLocale(locale)) notFound();
  const { signIn: t, role } = dictionaries[locale];
  const accounts = await api.demoAccounts();
  return (
    <div className="shell">
      <Night locale={locale}>
        <div className="skyline single" aria-hidden="true">
          <Towers buildings={[{ id: 1, name_en: "", name_ar: "", units, lit: [] }]} locale={locale} captions={false}
            renderHome={(home) => lights[home.id] && <span key={home.id} className="window lit" data-urgency={lights[home.id]} />} />
        </div>
      </Night>
      <main className="centred">
        <h1>{t.title}</h1>
        <PublicDemoNote t={dictionaries[locale]} />
        <Form action={signIn} locale={locale} submit={t.submit} busy={t.busy} className="fields">
          <label htmlFor="email">{t.email}</label>
          <input id="email" name="email" type="email" autoComplete="username" required maxLength={254} dir="ltr" />
          <label htmlFor="password">{t.password}</label>
          <input id="password" name="password" type="password" autoComplete="current-password" required maxLength={128} dir="ltr" />
        </Form>
        {accounts.length > 0 && (
          <section className="demo-accounts">
            <h2>{t.demo}</h2>
            {accounts.map((account) => (
              <Form key={account.email} action={signIn} locale={locale} submit={`${account.name}: ${role[account.role]}`} busy={t.busy} primary={false}>
                <input type="hidden" name="email" value={account.email} />
                <input type="hidden" name="password" value={account.password} />
              </Form>
            ))}
          </section>
        )}
      </main>
    </div>
  );
}

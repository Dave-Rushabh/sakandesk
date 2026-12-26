import { Form } from "@/components/form";
import { Office } from "@/components/shell";
import { addStaff, updateStaff } from "@/lib/actions";
import { api } from "@/lib/api";
import { signedIn } from "@/lib/guard";
import type { Role } from "@/lib/types";

const roles: Role[] = ["agent", "manager", "admin"];

export default async function StaffPage({ params }: PageProps<"/[locale]/staff">) {
  const { locale, me, t: all } = await signedIn((await params).locale, "manage_staff");
  const t = all.staff;
  const people = await api.staff();
  const options = roles.map((role) => <option key={role} value={role}>{all.role[role]}</option>);
  return (
    <Office locale={locale} me={me} title={t.title}>
      <dl className="roles">
        {roles.map((role) => <div key={role}><dt>{all.role[role]}</dt><dd>{t.can[role]}</dd></div>)}
      </dl>
      <h2>{t.add}</h2>
      <Form action={addStaff} locale={locale} submit={t.submit} busy={t.busy} done={t.added} className="row-form">
        <label>{t.name}<input name="name" required minLength={2} maxLength={80} autoComplete="off" /></label>
        <label>{all.signIn.email}<input name="email" type="email" required maxLength={254} autoComplete="off" dir="ltr" /></label>
        <label>{t.temporary}<input name="temporary_password" required minLength={12} maxLength={128} autoComplete="off" dir="ltr" /></label>
        <label>{t.role}<select name="role">{options}</select></label>
      </Form>
      <h2>{t.people}</h2>
      <ul className="people">
        {people.map((person) => (
          <li key={person.id} className={person.is_active ? undefined : "switched-off"}>
            <div>
              <strong><bdi>{person.name}</bdi> {person.id === me.id && t.you}</strong>
              <span className="quiet" dir="ltr">{person.email}</span>
            </div>
            <span>{person.is_active ? t.active : t.off}</span>
            {person.id === me.id ? <span>{all.role[person.role]}</span> : (
              <>
                {/* The key makes React rebuild the list when the saved role changes. */}
                <Form action={updateStaff} locale={locale} submit={t.saveRole} busy={t.saving} done={t.saved} primary={false} className="inline-form">
                  <input type="hidden" name="id" value={person.id} />
                  <select key={person.role} name="role" defaultValue={person.role} aria-label={`${t.role}: ${person.name}`}>{options}</select>
                </Form>
                <Form action={updateStaff} locale={locale} submit={person.is_active ? t.switchOff : t.switchOn} busy={t.saving} primary={false}>
                  <input type="hidden" name="id" value={person.id} />
                  <input type="hidden" name="is_active" value={String(!person.is_active)} />
                </Form>
                <details>
                  <summary>{t.reset}</summary>
                  <Form action={updateStaff} locale={locale} submit={t.reset} busy={t.saving} done={t.saved} primary={false} className="inline-form">
                    <input type="hidden" name="id" value={person.id} />
                    <input name="temporary_password" required minLength={12} maxLength={128} autoComplete="off" dir="ltr" aria-label={`${t.temporary}: ${person.name}`} />
                  </Form>
                </details>
              </>
            )}
          </li>
        ))}
      </ul>
    </Office>
  );
}

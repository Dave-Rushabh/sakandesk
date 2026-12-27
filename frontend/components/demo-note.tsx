import type { Dictionary } from "@/lib/i18n";
import type { Me } from "@/lib/types";

/** For a public demo website: on the two pages where a visitor starts, sign-in and the tenant's form. */
export function PublicDemoNote({ t }: { t: Dictionary }) {
  return process.env.ENVIRONMENT === "demo" ? <p className="demo-note">{t.publicDemo}</p> : null;
}

/** For the team: simple rules are answering, not Claude. */
export function DemoNote({ t, me }: { t: Dictionary; me: Me }) {
  return me.demo_mode ? <p className="demo-note">{t.demo}</p> : null;
}

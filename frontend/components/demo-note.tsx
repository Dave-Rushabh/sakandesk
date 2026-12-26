import type { Dictionary } from "@/lib/i18n";
import type { Me } from "@/lib/types";

/** Shown on a public demo website, also to visitors who haven't signed in. */
export function PublicDemoNote({ t }: { t: Dictionary }) {
  return process.env.ENVIRONMENT === "demo" ? <p className="demo-note">{t.publicDemo}</p> : null;
}

export function DemoNote({ t, me }: { t: Dictionary; me: Me }) {
  return <><PublicDemoNote t={t} />{me.demo_mode && <p className="demo-note">{t.demo}</p>}</>;
}

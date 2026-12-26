import type { Dictionary } from "@/lib/i18n";
import type { Me } from "@/lib/types";

export function DemoNote({ t, me }: { t: Dictionary; me: Me }) {
  return me.demo_mode ? <p className="demo-note">{t.demo}</p> : null;
}

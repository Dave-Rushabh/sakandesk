import { api } from "@/lib/api";
import type { Dictionary } from "@/lib/i18n";

export async function DemoNote({ t }: { t: Dictionary }) {
  const { demo_mode } = await api.costs();
  return demo_mode ? <p className="demo-note">{t.demo}</p> : null;
}

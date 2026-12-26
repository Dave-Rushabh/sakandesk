import { fill, type Dictionary } from "@/lib/i18n";
import type { HistoryEvent, Role } from "@/lib/types";

/** Turn one history entry into words: who, and what. */
export function describe({ action, actor, details }: HistoryEvent, t: Dictionary) {
  const { detail, actions, tenant, automatic } = t.history;
  const values = { ...details, role: t.role[details.role as Role] };
  let what = actions[action];
  if (action === "data_imported") what = fill(detail.imported, values);
  if (action === "staff_added") what = fill(detail.added, values);
  if (action === "password_reset") what = fill(detail.reset, values);
  if (action === "staff_changed" && "role" in details) what = fill(detail.role, values);
  if (action === "staff_changed" && "is_active" in details) what = fill(details.is_active ? detail.on : detail.off, values);
  if (action === "sign_in_failed" && details.paused) what = detail.paused;
  return { who: actor ?? (action === "request_received" || action === "message_received" ? tenant : automatic), what };
}

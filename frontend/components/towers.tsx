import Link from "next/link";
import type { Dictionary, Locale } from "@/lib/i18n";
import type { Ticket, UnitWithTenant } from "@/lib/types";

const order = { emergency: 0, high: 1, normal: 2, low: 3 };
export const rank = (ticket: Ticket) => (ticket.urgency ? order[ticket.urgency] : -1);

/** The real buildings, drawn floor by floor. Each home with an open request is a lit window. */
export function Towers({ units, tickets, locale, t }: {
  units: UnitWithTenant[]; tickets: Ticket[]; locale: Locale; t: Dictionary;
}) {
  // One window can have several requests. Show the most urgent one.
  const byUnit = new Map<number, Ticket>();
  for (const ticket of [...tickets].sort((a, b) => rank(b) - rank(a))) byUnit.set(ticket.unit.id, ticket);
  const buildings = [...new Map(units.map((unit) => [unit.building.id, unit.building])).values()];

  return (
    <div className="towers">
      {buildings.map((building) => {
        const floors = Map.groupBy(units.filter((u) => u.building.id === building.id), (u) => u.floor);
        return (
          <figure className="tower" key={building.id}>
            <div className="facade">
              {[...floors].sort(([a], [b]) => b - a).map(([floor, homes]) => (
                <div className="floor" key={floor}>
                  {homes.map((home) => {
                    const ticket = byUnit.get(home.id);
                    if (!ticket) return <span className="window" key={home.id} />;
                    const urgency = ticket.urgency ? t.urgency[ticket.urgency] : t.notSorted;
                    return (
                      <Link
                        key={home.id}
                        className="window lit"
                        data-urgency={ticket.urgency ?? "none"}
                        href={`/${locale}/tickets/${ticket.id}`}
                        aria-label={`${t.board.unit} ${home.number}, ${urgency}`}
                      >
                        {home.number}
                      </Link>
                    );
                  })}
                </div>
              ))}
              <div className="entrance" />
            </div>
            <figcaption>{locale === "ar" ? building.name_ar : building.name_en}</figcaption>
          </figure>
        );
      })}
    </div>
  );
}

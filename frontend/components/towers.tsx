import type { ReactNode } from "react";
import type { Locale } from "@/lib/i18n";
import type { UnitWithTenant } from "@/lib/types";

/** The real buildings, drawn floor by floor. `renderHome` decides what each window shows. */
export function Towers({ units, locale, renderHome, captions = true }: {
  units: UnitWithTenant[]; locale: Locale; captions?: boolean;
  renderHome: (home: UnitWithTenant) => ReactNode;
}) {
  const buildings = [...new Map(units.map((unit) => [unit.building.id, unit.building])).values()];
  return (
    <div className="towers">
      {buildings.map((building) => {
        const floors = Map.groupBy(units.filter((u) => u.building.id === building.id), (u) => u.floor);
        return (
          // Every second building has a curved roof, so they are easy to tell apart.
          <figure className={building.id % 2 ? "tower curved" : "tower"} key={building.id}>
            <div className="facade">
              {[...floors].sort(([a], [b]) => b - a).map(([floor, homes]) => (
                <div className="floor" key={floor}>
                  {homes.map((home) => renderHome(home) || <span className="window" key={home.id} />)}
                </div>
              ))}
              <div className="entrance" />
            </div>
            {captions && <figcaption>{locale === "ar" ? building.name_ar : building.name_en}</figcaption>}
          </figure>
        );
      })}
    </div>
  );
}

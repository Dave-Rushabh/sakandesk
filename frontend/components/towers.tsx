import type { ReactNode } from "react";
import { dictionaries, fill, nameOf, type Locale } from "@/lib/i18n";
import type { BuildingView, UnitView } from "@/lib/types";

const FLOORS = 9;
const HOMES = 4;

/**
 * Choose what fits in the drawing. A small building is shown whole. For a tall one, floors with
 * something to show come first, and the rest is filled up from the bottom.
 */
function whatFits(units: UnitView[], matters: (home: UnitView) => unknown) {
  const pick = <T,>(items: T[], room: number, important: (item: T) => unknown) =>
    items.length <= room ? items : items.toSorted((a, b) => Number(!important(a)) - Number(!important(b))).slice(0, room);
  const all = [...Map.groupBy(units, (home) => home.floor)].sort(([a], [b]) => a - b);
  const shown = pick(all, FLOORS, ([, homes]) => homes.some(matters)).sort(([a], [b]) => b - a);
  return {
    total: all.length,
    wide: all.some(([, homes]) => homes.length > HOMES),
    floors: shown.map(([floor, homes]) => ({
      floor, homes: pick(homes, HOMES, matters).sort((a, b) => a.number.localeCompare(b.number, "en", { numeric: true })),
    })),
  };
}

/** The real buildings, drawn floor by floor. `renderHome` decides what each window shows. */
export function Towers({ buildings, locale, renderHome, captions = true }: {
  buildings: BuildingView[]; locale: Locale; captions?: boolean; renderHome: (home: UnitView) => ReactNode;
}) {
  return (
    <div className="towers">
      {buildings.map((building) => {
        const { floors, total, wide } = whatFits(building.units, renderHome);
        return (
          // Every second building has a curved roof, so they are easy to tell apart.
          <figure className={building.id % 2 ? "tower curved" : "tower"} key={building.id}>
            <div className="facade">
              {floors.map(({ floor, homes }) => (
                <div className="floor" key={floor}>
                  {homes.map((home) => renderHome(home) || <span className="window" key={home.id} />)}
                </div>
              ))}
              <div className="entrance" />
            </div>
            {captions && (
              <figcaption>
                {nameOf(building, locale)}
                {total > FLOORS
                  ? <span>{fill(dictionaries[locale].board.more, { shown: FLOORS, total })}</span>
                  : wide && <span>{dictionaries[locale].board.part}</span>}
              </figcaption>
            )}
          </figure>
        );
      })}
    </div>
  );
}

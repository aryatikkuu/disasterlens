// The Department of Meteorology's warnings in force now, for the maps. The feed has no past
// warnings, so the maps draw them only when the slider is at the latest time.

import type { MapArea } from "../components/RiverMap";
import type { MetWarning } from "./types";

const CREDIT = 'Weather warnings: <a href="https://was.meteo.gov.lk">Department of Meteorology, Sri Lanka</a>';

/** Each warning's area as a dashed outline in its colour. */
export function metAreas(warnings: MetWarning[]): MapArea[] {
  return warnings.flatMap((warning) => warning.geometry ? [{
    id: `met-${warning.id}`,
    geometry: warning.geometry,
    colour: warning.colour,
    label: warning.headline.en,
    credit: CREDIT,
    outline: true,
  }] : []);
}

/** One legend entry per kind of warning, e.g. "Heavy Rain, Amber Warning (dashed)". */
export function metLegend(warnings: MetWarning[]) {
  const entries = new Map(warnings.map((warning) => [
    `${warning.event}, ${warning.label.split(" (")[0]} (dashed)`, warning.colour,
  ]));
  return [...entries].map(([label, colour]) => ({ label, colour }));
}

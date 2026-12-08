// Which areas may flood in the next 3 days. An estimate, always in purple, so it is never mistaken for a warning.

import type { Geometry } from "geojson";
import type { Words } from "./language";
import type { MapLayer } from "./map";
import type { FloodRisk, Outlook, Severity, Text } from "./types";

const MEANINGS: Text[] = ["A flood is unlikely", "A flood is possible", "A flood is much more likely"]; // by rank
export const CREDIT = 'Areas: <a href="https://www.geoboundaries.org">geoBoundaries</a>';

/** The areas that may flood, the most at risk first. */
export const mayFlood = (outlook: Outlook) => outlook.areas.filter(({ risk }) => risk.rank > 0);

/** Every area in its risk's colour. */
export function riskLayer(
  areas: FloodRisk[], outlines: Record<string, Geometry> | null, risks: Severity[], { t, nameOf }: Words,
): MapLayer {
  return {
    areas: outlines ? areas.map(({ area, risk, rain_mm }) => ({
      id: `risk-${area.name}-${risk.key}`,
      geometry: outlines[area.name],
      colour: risk.colour,
      credit: CREDIT,
      label: `${nameOf(area)}: ${t(risk.label)} (${t("{mm} mm", { mm: Math.round(rain_mm) })})`,
      tile: true,
    })) : [],
    scale: risks.map(({ rank, label, colour }) => ({ label: t(label), meaning: t(MEANINGS[rank]), colour })),
  };
}

// The rain forecast in words and colours. Its blues are not the warning levels' colours, so a forecast is
// never mistaken for a warning.

import type { Words } from "./language";
import type { MapLayer } from "./map";
import type { Point, Text, TownRain } from "./types";

/** How much rain in 24 hours, from the least. The last two start where the server's heavy rain does. */
export const RAIN_AMOUNTS: { from: number; range: string; label: Text; colour: string }[] = [
  { from: 0, range: "0–10", label: "Little or no rain", colour: "#5c9bd1" },
  { from: 10, range: "10–75", label: "Some rain", colour: "#1769c2" },
  { from: 75, range: "75–100", label: "Fairly heavy rain", colour: "#0d3c8c" },
  { from: 100, range: "100+", label: "Heavy rain", colour: "#311b92" },
];

/** Which of RAIN_AMOUNTS this much rain is. */
export const amountOf = (mm: number) => RAIN_AMOUNTS.findLastIndex(({ from }) => mm >= from);

/** The rain in each district's main town. Tapping one picks that town. */
export function rainLayer(rain: TownRain[], { t, nameOf }: Words, onPick?: (point: Point) => void): MapLayer {
  return {
    markers: rain.map(({ place, mm }) => ({
      id: `rain-${place.name}`,
      lat: place.lat,
      lon: place.lon,
      colour: RAIN_AMOUNTS[amountOf(mm)].colour,
      number: Math.round(mm),
      label: `${nameOf(place)}: ${t("{mm} mm", { mm: Math.round(mm) })}`,
      onClick: onPick && (() => onPick(place)),
    })),
    scale: RAIN_AMOUNTS.map(({ range, label, colour }) => ({ label: t(label), meaning: t("{mm} mm", { mm: range }), colour })),
  };
}

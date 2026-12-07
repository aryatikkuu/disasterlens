// The rain forecast on the map: the millimetres in each district's main town, darker for more rain. Its
// blues are not the warning levels' colours, so a forecast is never mistaken for a warning.

import type { MapMarker } from "../components/RiverMap";
import type { LegendItem } from "../components/ui";
import type { Words } from "./language";
import type { Point, Text, TownRain } from "./types";

/** How much rain, from the least. The last two start where the server's heavy rain does. */
const AMOUNTS: { from: number; range: string; label: Text; colour: string }[] = [
  { from: 0, range: "0–10", label: "Little or no rain", colour: "#5c9bd1" },
  { from: 10, range: "10–75", label: "Some rain", colour: "#1769c2" },
  { from: 75, range: "75–100", label: "Fairly heavy rain", colour: "#0d3c8c" },
  { from: 100, range: "100+", label: "Heavy rain", colour: "#311b92" },
];

/** Each town's rain. Tapping one picks that town. */
export function rainMarkers(rain: TownRain[], { t, nameOf }: Words, onPick: (point: Point) => void): MapMarker[] {
  return rain.map(({ place, mm }) => ({
    id: `rain-${place.name}`,
    lat: place.lat,
    lon: place.lon,
    colour: AMOUNTS.findLast(({ from }) => mm >= from)!.colour,
    number: Math.round(mm),
    label: `${nameOf(place)}: ${t("{mm} mm", { mm: Math.round(mm) })}`,
    onClick: () => onPick(place),
  }));
}

export function rainLegend(t: Words["t"]): LegendItem[] {
  return AMOUNTS.map(({ range, label, colour }) => ({ label: `${t(label)} · ${t("{mm} mm", { mm: range })}`, colour }));
}

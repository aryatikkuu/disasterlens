// The Department of Meteorology's warnings for the maps: the ones in force now, and saved ones
// for the slider. The Department keeps no history, so ours starts when the collect job first ran.

import { useEffect } from "react";
import type { MapArea } from "../components/RiverMap";
import type { LegendItem } from "../components/ui";
import { api } from "./api";
import { useAction, useLoad } from "./hooks";
import type { Words } from "./language";
import type { Info, MetWarning, Text } from "./types";

const CREDIT = 'Weather warnings: <a href="https://was.meteo.gov.lk">Department of Meteorology, Sri Lanka</a>';

const LEVELS: Record<MetWarning["level"], Text> = { yellow: "Yellow", amber: "Amber", red: "Red" };

/** The warnings in force now, and the ones to draw at the slider's `time` (null for now).
 *  The saved ones are loaded only once the slider moves back, as they can be large. */
export function useMetWarnings(time: number | null) {
  const now = useLoad(api.metWarnings).result ?? [];
  const { result: past, run: loadPast } = useAction(api.metHistory);
  const needPast = time !== null && past === null;
  useEffect(() => {
    if (needPast) loadPast();
  }, [needPast, loadPast]);

  const shown = time === null ? now : (past ?? []).filter((warning) => warning.starts <= time && time < warning.until);
  return { now, shown };
}

/** The map's warning areas and legend entries. Only warnings that matter for the hazard (heavy
 *  rain for floods) are drawn, as a pale wash in their colour; the panel lists every warning. */
export function metOnMap(warnings: MetWarning[], info: Info | null, t: Words["t"]) {
  const drawn = warnings.filter((warning) => warning.geometry && info?.hazard.met_events.includes(warning.event));
  const areas: MapArea[] = drawn.map((warning) => ({
    id: `met-${warning.id}`,
    geometry: warning.geometry!,
    colour: warning.colour,
    credit: CREDIT,
  }));
  const legend = new Map<string, LegendItem>(drawn.map((warning) => {
    const label = t("{event} warning, {level} (Met Department)", { event: warning.event, level: LEVELS[warning.level] });
    return [label, { label, colour: warning.colour, area: true }];
  }));
  return { areas, legend: [...legend.values()] };
}

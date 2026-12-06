// The Department of Meteorology's warnings for the maps: the ones in force now, and saved ones
// for the slider. The Department keeps no history, so ours starts when the collect job first ran.

import { useEffect } from "react";
import type { MapArea } from "../components/RiverMap";
import { api } from "./api";
import { useAction, useLoad } from "./hooks";
import type { MetWarning } from "./types";

const CREDIT = 'Weather warnings: <a href="https://was.meteo.gov.lk">Department of Meteorology, Sri Lanka</a>';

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

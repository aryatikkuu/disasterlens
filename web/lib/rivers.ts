// River data for the map and charts: the 30-day history, each gauge at a chosen time,
// and the land past floods reached on rivers that are high.

import { useMemo } from "react";
import type { MapArea, MapMarker } from "../components/RiverMap";
import { api } from "./api";
import { formatTime } from "./format";
import { useLoad } from "./hooks";
import type { FloodArea, GaugeHistory, GaugeStatus, HistoryPoint, Info, Severity } from "./types";

/** Shading for a past flood area on a river that is not high at the chosen time. */
export const PAST_FLOOD = { label: "Where past floods reached", colour: "#5c6bc0" };

/** Load the gauges and their 30-day history, plus every time step the slider can show. */
export function useRivers() {
  const gauges = useLoad(api.gauges);
  const history = useLoad(api.history);
  const times = useMemo(
    () => [...new Set((history.result ?? []).flatMap((h) => h.points.map(([time]) => time)))].sort((a, b) => a - b),
    [history.result],
  );
  return { gauges: gauges.result ?? [], history: history.result ?? [], times, error: gauges.error || history.error };
}

/** The gauge's last reading at or before `time`. */
export function pointAt(history: GaugeHistory | undefined, time: number): HistoryPoint | undefined {
  return history?.points.findLast(([pointTime]) => pointTime <= time);
}

/** The warning level for a rank sent by the API (-1 means no published levels). */
export function severityOf(info: Info | null, rank: number): Severity | undefined {
  return rank < 0 ? info?.hazard.unknown : info?.hazard.levels[rank];
}

/** Each gauge with its last reading at or before `time`; gauges with no reading yet are left out. */
function gaugesAt(gauges: GaugeStatus[], history: GaugeHistory[], time: number) {
  const byId = new Map(history.map((h) => [h.gauge_id, h]));
  return gauges.flatMap(({ gauge }) => {
    const point = pointAt(byId.get(gauge.id), time);
    return point ? [{ gauge, point }] : [];
  });
}

/** One map marker per gauge, coloured by its warning level at `time`. */
export function gaugeMarkers(
  gauges: GaugeStatus[], history: GaugeHistory[], info: Info | null, time: number,
): MapMarker[] {
  return gaugesAt(gauges, history, time).flatMap(({ gauge, point }) => {
    const severity = severityOf(info, point[2]);
    if (!severity) return [];
    return [{
      id: `gauge-${gauge.id}`,
      lat: gauge.lat,
      lon: gauge.lon,
      colour: severity.colour,
      label: `${gauge.name} (${gauge.basin}): ${severity.label}, level ${point[1]} at ${formatTime(point[0])}`,
    }];
  });
}

/** The official past-flood areas of every river with a gauge above normal at `time`, coloured by
 *  that river's highest gauge. `alsoBasin` adds one more river (the picked place's) in a calm colour.
 *  They show where the water reached last time, not a forecast. */
export function floodShapes(
  areas: FloodArea[], gauges: GaugeStatus[], history: GaugeHistory[], info: Info | null, time: number,
  alsoBasin?: string,
): MapArea[] {
  const highest = new Map<string, number>();
  for (const { gauge, point } of gaugesAt(gauges, history, time)) {
    highest.set(gauge.basin, Math.max(highest.get(gauge.basin) ?? -1, point[2]));
  }
  return areas.flatMap((area) => {
    const rank = highest.get(area.basin) ?? -1;
    const shading = rank > 0 ? severityOf(info, rank) : area.basin === alsoBasin ? PAST_FLOOD : undefined;
    if (!shading) return [];
    return [{
      id: `flood-${area.name}`,
      geometry: area.geometry,
      colour: shading.colour,
      label: `${area.name}: land the water reached (official flood map)`,
    }];
  });
}

// River data for the map and charts: the 30-day history, and each gauge at a chosen time.

import { useMemo } from "react";
import type { MapMarker } from "../components/RiverMap";
import { api } from "./api";
import { formatTime } from "./format";
import { useLoad } from "./hooks";
import type { GaugeHistory, GaugeStatus, HistoryPoint, Info, Severity } from "./types";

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
export function gaugesAt(gauges: GaugeStatus[], history: GaugeHistory[], time: number) {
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

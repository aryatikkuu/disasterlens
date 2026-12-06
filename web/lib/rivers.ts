// River data for the map and charts: the 30-day history, and each gauge at a chosen time.

import { useMemo } from "react";
import type { MapMarker } from "../components/RiverMap";
import type { LegendItem } from "../components/ui";
import { api } from "./api";
import { useLoad } from "./hooks";
import type { Words } from "./language";
import type { GaugeHistory, GaugeStatus, HistoryPoint, Info, Severity, Text } from "./types";

const KNOWN = 48 * 3600; // after this long without a reading, a river's level is not known

/** Load the gauges and their 30-day history, plus every time step the slider can show. */
export function useRivers() {
  const gauges = useLoad(api.gauges);
  const history = useLoad(api.history);
  const times = useMemo(
    () => [...new Set((history.result ?? []).flatMap((h) => h.points.map(([time]) => time)))].sort((a, b) => a - b),
    [history.result],
  );
  return {
    gauges: gauges.result ?? [],
    loaded: gauges.result !== null, // false until the first answer, so an empty list is not read as "all normal"
    history: history.result ?? [],
    times,
    error: gauges.error || history.error,
  };
}

/** The gauge's last reading at or before `time`, with rank -1 if it is too old to count. */
function pointAt(history: GaugeHistory | undefined, time: number): HistoryPoint | undefined {
  const point = history?.points.findLast(([pointTime]) => pointTime <= time);
  return point && time - point[0] > KNOWN ? [point[0], point[1], -1] : point;
}

/** The warning level for a rank (-1 means not known). */
function severityOf(info: Info | null, rank: number): Severity | undefined {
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

/** One map marker per gauge, coloured by its warning level at `time`. Rivers above normal get
 *  a big dot and their name beside it (once per river, highest gauge first); the rest stay small. */
export function gaugeMarkers(
  gauges: GaugeStatus[], history: GaugeHistory[], info: Info | null, time: number, t: Words["t"],
): MapMarker[] {
  const named = new Set<string>();
  return gaugesAt(gauges, history, time)
    .sort((a, b) => b.point[2] - a.point[2])
    .flatMap(({ gauge, point }) => {
      const severity = severityOf(info, point[2]);
      if (!severity) return [];
      const high = point[2] > 0;
      const level = t(severity.label);
      const tag = high && !named.has(gauge.basin) ? `${t(gauge.basin as Text)}: ${level}` : undefined;
      if (tag) named.add(gauge.basin);
      return [{
        id: `gauge-${gauge.id}`,
        lat: gauge.lat,
        lon: gauge.lon,
        colour: severity.colour,
        label: `${t("{river} at {gauge}", { river: gauge.basin, gauge: gauge.name })}: ${level}`,
        size: high ? 11 : 5,
        tag,
      }];
    });
}

/** The river levels in plain words, e.g. "Alert · Be ready", for the legend. */
export function riverLegend(info: Info, t: Words["t"]): LegendItem[] {
  const { levels, headlines, unknown } = info.hazard;
  return [
    ...levels.map((level) => ({ label: `${t(level.label)} · ${t(headlines[level.rank])}`, colour: level.colour })),
    { label: t("River level not known"), colour: unknown.colour },
  ];
}

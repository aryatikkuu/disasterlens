// River data for the map and charts: the 30-day history, and each gauge at a chosen time.

import { useMemo } from "react";
import type { MapMarker } from "../components/RiverMap";
import type { LegendItem } from "../components/ui";
import { api } from "./api";
import { useLoad } from "./hooks";
import type { Words } from "./language";
import type { Gauge, GaugeHistory, HistoryPoint, Info, Severity, Text } from "./types";

const MOST_NAMES = 8; // rivers named on the map at once, so it stays readable in a big flood
const KNOWN = 48 * 3600; // after this long without a reading, a river's level is not known

/** What the map shows of the rivers: the gauges and their levels over time, now or in a replay. */
export type RiverView = { gauges: { gauge: Gauge }[]; history: GaugeHistory[] };

/** Load the gauges and their 30-day history. */
export function useRivers() {
  const gauges = useLoad(api.gauges);
  const history = useLoad(api.history);
  return {
    gauges: gauges.result ?? [],
    loaded: gauges.result !== null, // false until the first answer, so an empty list is not read as "all normal"
    history: history.result ?? [],
    error: gauges.error || history.error,
  };
}

/** Every time step the slider can show, oldest first. */
export function useTimes(history: GaugeHistory[]): number[] {
  return useMemo(
    () => [...new Set(history.flatMap((h) => h.points.map(([time]) => time)))].sort((a, b) => a - b),
    [history],
  );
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
export function gaugesAt({ gauges, history }: RiverView, time: number) {
  const byId = new Map(history.map((h) => [h.gauge_id, h]));
  return gauges.flatMap(({ gauge }) => {
    const point = pointAt(byId.get(gauge.id), time);
    return point ? [{ gauge, point }] : [];
  });
}

/** One map marker per gauge, coloured by its warning level at `time`. Rivers above normal get
 *  a big dot and their name beside it (once per river, highest first); the rest stay small. */
export function gaugeMarkers(rivers: RiverView, info: Info | null, time: number, t: Words["t"]): MapMarker[] {
  const named = new Set<string>();
  return gaugesAt(rivers, time)
    .sort((a, b) => b.point[2] - a.point[2])
    .flatMap(({ gauge, point }) => {
      const severity = severityOf(info, point[2]);
      if (!severity) return [];
      const high = point[2] > 0;
      const level = t(severity.label);
      const tag = high && !named.has(gauge.basin) && named.size < MOST_NAMES ? `${t(gauge.basin as Text)}: ${level}` : undefined;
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

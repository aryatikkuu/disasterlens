// River data for the map and charts: the 30-day history, and each gauge at a chosen time.

import { useMemo, useState } from "react";
import { api } from "./api";
import { useLive } from "./hooks";
import type { Words } from "./language";
import type { MapLayer, MapMarker } from "./map";
import type { Gauge, GaugeHistory, GaugeStatus, HistoryPoint, Info, Outlook, Severity, Text } from "./types";

const MOST_NAMES = 8; // rivers named on the map at once, so it stays readable in a big flood
const KNOWN = 48 * 3600; // after this long without a reading, a river's level is not known
const NO_GAUGES: GaugeStatus[] = []; // always the same empty lists, so nothing is worked out again for them
const NO_HISTORY: GaugeHistory[] = [];

/** What the map shows of the rivers: the gauges and their levels over time, now or in a replay. */
export type RiverView = { gauges: { gauge: Gauge }[]; history: GaugeHistory[] };

/** The gauges, their 30-day history and the outlook for the next 24 hours. */
export function useRivers() {
  const gauges = useLive(api.gauges);
  const history = useLive(api.history);
  const outlook = useLive(api.outlook);
  return {
    gauges: gauges.result ?? NO_GAUGES,
    loaded: gauges.result !== null, // false until the first answer, so an empty list is not read as "all normal"
    history: history.result ?? NO_HISTORY,
    outlook: outlook.result,
    error: gauges.error || history.error,
  };
}

export type Rivers = ReturnType<typeof useRivers>;

/** Every time the map can show, oldest first, and the one it shows: the latest, until another is chosen. */
export function useTimeline(history: GaugeHistory[]) {
  const [chosen, setChosen] = useState<number | null>(null);
  const times = useMemo(
    () => [...new Set(history.flatMap((h) => h.points.map(([time]) => time)))].sort((a, b) => a - b),
    [history],
  );
  const last = times.length - 1;
  const index = chosen ?? last;
  return {
    times,
    index,
    time: times[index] ?? 0,
    isLatest: chosen === null,
    choose: (step: number) => setChosen(step === last ? null : step),
    showLatest: () => setChosen(null),
  };
}

export type Timeline = ReturnType<typeof useTimeline>;

/** The rivers that are high now, the worst first. */
export const highNow = (gauges: GaugeStatus[]) =>
  gauges.filter((status) => status.severity.rank > 0).sort((a, b) => b.severity.rank - a.severity.rank);

/** The rivers that may reach Alert level in the next 24 hours, likeliest first. */
export const mayRise = (outlook: Outlook | null) => (outlook?.rivers ?? []).filter((river) => river.chance.rank > 0);

/** The gauge's last reading at or before `time`, with rank -1 if it is too old to count. */
function pointAt(history: GaugeHistory | undefined, time: number): HistoryPoint | undefined {
  const point = history?.points.findLast(([pointTime]) => pointTime <= time);
  return point && time - point[0] > KNOWN ? [point[0], point[1], -1] : point;
}

/** The warning level for a rank (-1 means not known). */
function severityOf(info: Info, rank: number): Severity {
  return rank < 0 ? info.hazard.unknown : info.hazard.levels[rank];
}

/** Each gauge with its last reading at or before `time`; gauges with no reading yet are left out. */
export function gaugesAt({ gauges, history }: RiverView, time: number) {
  const byId = new Map(history.map((h) => [h.gauge_id, h]));
  return gauges.flatMap(({ gauge }) => {
    const point = pointAt(byId.get(gauge.id), time);
    return point ? [{ gauge, point }] : [];
  });
}

/** A gauge as a dot in its warning level's colour, big if the river is high. */
const riverMarker = (gauge: Gauge, severity: Severity, t: Words["t"]): MapMarker => ({
  id: `gauge-${gauge.id}`,
  lat: gauge.lat,
  lon: gauge.lon,
  colour: severity.colour,
  label: `${t("{river} at {gauge}", { river: gauge.basin, gauge: gauge.name })}: ${t(severity.label)}`,
  size: severity.rank > 0 ? 11 : 5,
});

/** Only the rivers that are high at `time`, for a map that is mostly about something else. */
export function highRiverLayer(rivers: RiverView, info: Info | null, time: number, t: Words["t"]): MapLayer {
  if (!info) return {};
  const high = gaugesAt(rivers, time).filter(({ point }) => point[2] > 0);
  const levels = info.hazard.levels.filter(({ rank }) => high.some(({ point }) => point[2] === rank));
  return {
    markers: high.map(({ gauge, point }) => riverMarker(gauge, severityOf(info, point[2]), t)),
    legend: levels.map(({ label, colour }) => ({ label: t("River now: {level}", { level: label }), colour })),
  };
}

/** One marker per gauge, coloured by its warning level at `time`. Rivers above normal get a big dot and
 *  their name beside it (once per river, highest first). Those that may rise, from an outlook if the map
 *  shows now, get their name too. The rest stay small. */
export function riverLayer(
  rivers: RiverView, info: Info | null, time: number, t: Words["t"], outlook: Outlook | null,
): MapLayer {
  if (!info) return {};
  const named = new Set<string>();
  const rising = new Set(mayRise(outlook).map(({ gauge }) => gauge.id));
  const gauges = gaugesAt(rivers, time);
  const markers = gauges
    .sort((a, b) => b.point[2] - a.point[2])
    .map(({ gauge, point }) => {
      const severity = severityOf(info, point[2]);
      const name = point[2] > 0 ? `${t(gauge.basin as Text)}: ${t(severity.label)}`
        : rising.has(gauge.id) ? `▲ ${t("{river}: may rise", { river: gauge.basin })}` : undefined;
      const tag = named.has(gauge.basin) || named.size >= MOST_NAMES ? undefined : name;
      if (tag) named.add(gauge.basin);
      return { ...riverMarker(gauge, severity, t), tag };
    })
    .reverse(); // the last is drawn on top, so a high river is never hidden under a lower one

  const { levels, headlines, unknown } = info.hazard;
  return {
    markers,
    scale: levels.map((level) => ({ label: t(level.label), meaning: t(headlines[level.rank]), colour: level.colour })),
    legend: [
      ...(gauges.some(({ point }) => point[2] < 0) ? [{ label: t("River level not known"), colour: unknown.colour }] : []),
      ...(rising.size > 0 ? [{ label: t("May reach Alert level in the next 24 hours"), icon: "rising" as const }] : []),
    ],
  };
}

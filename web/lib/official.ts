// The official landslide, flood and storm warnings, from the reports on the DMC's site.

import type { Geometry } from "geojson";
import { useMemo } from "react";
import { api } from "./api";
import { useLive } from "./hooks";
import { useWords, type Words } from "./language";
import type { MapLayer } from "./map";
import type { Info, OfficialWarning, Outlook, StormPoint, Text, WarningBoard } from "./types";

type Kind = OfficialWarning["kind"];
export type AreaNames = (name: string) => string;

const RED = 3; // the highest rank

/** The levels, the mildest first, and what each asks of people. */
const LEVELS: { rank: number; label: Text; meaning: Text }[] = [
  { rank: 1, label: "Yellow", meaning: "Watch out" },
  { rank: 2, label: "Amber", meaning: "Get ready" },
  { rank: RED, label: "Red", meaning: "Act now" },
];

export const levelOf = (rank: number): Text => LEVELS[rank - 1].label;

const TITLES: Record<Kind, Text> = {
  storm: "Storm warning: {level}", landslide: "Landslide warning: {level}", flood: "Flood warning: {level}",
};
/** Who each comes from. */
export const SOURCES: Record<Kind, Text> = {
  storm: "Department of Meteorology", landslide: "National Building Research Institute", flood: "Irrigation Department",
};

const DAY = 24 * 3600;
const MIDDLE = { lat: 7.8, lon: 80.8 }, NEAR = 7; // of Sri Lanka, and how many degrees away the map makes room for a storm
const AREA_CREDIT = 'Warnings: <a href="https://www.dmc.gov.lk">DMC Sri Lanka</a>';
const BLACK = "#0b0b0b";

const now = () => Date.now() / 1000;

/** The warnings, or null until the server has read them. */
export const useOfficialWarnings = () => useLive(api.officialWarnings).result;

/** Only landslide warnings are still shown after they have ended. */
export const hasEnded = (warning: OfficialWarning) => warning.until <= now();

export const titleOf = (warning: OfficialWarning, t: Words["t"]) =>
  hasEnded(warning) ? t("The landslide warning has ended") : t(TITLES[warning.kind], { level: levelOf(warning.rank) });

/** The one thing to do. */
export function adviceOf(warning: OfficialWarning): Text {
  if (hasEnded(warning)) return "There may be a new one. Call 117 before you go back.";
  if (warning.kind === "storm") return warning.rank === RED ? "Do not go to sea." : "Check before you go to sea.";
  return warning.kind === "landslide" ? "Stay away from steep slopes." : "Stay away from the river.";
}

/** The warnings, the most serious first. */
export const worstFirst = (warnings: OfficialWarning[]) =>
  [...warnings].sort((a, b) => Number(hasEnded(a)) - Number(hasEnded(b)) || b.rank - a.rank);

/** Gives an area's name in the reader's language, where the outlook has it. */
export function useAreaNames(outlook: Outlook | null): AreaNames {
  const { nameOf } = useWords();
  return useMemo(() => {
    const areas = new Map(outlook?.areas.map(({ area }) => [area.name, nameOf(area)]));
    return (name) => areas.get(name) ?? name;
  }, [outlook, nameOf]);
}

/** Every area with a warning in its worst level's colour, and the paths of the storms. */
export function warningLayer(
  board: WarningBoard | null, outlines: Record<string, Geometry> | null, names: AreaNames, info: Info | null,
  t: Words["t"],
): MapLayer {
  if (!board || !info) return {};
  const warnings = board.warnings.filter((warning) => !hasEnded(warning));
  const ranks = new Map<string, number>();
  const labels = new Map<string, string[]>();
  for (const warning of warnings) {
    for (const [name, rank] of Object.entries(warning.areas)) {
      ranks.set(name, Math.max(rank, ranks.get(name) ?? 0));
      labels.set(name, [...labels.get(name) ?? [], titleOf({ ...warning, rank }, t)]);
    }
  }
  const { levels } = info.hazard; // the same colours as the flood levels
  return {
    areas: outlines ? [...ranks].map(([name, rank]) => ({
      id: `warning-${name}-${rank}`,
      geometry: outlines[name],
      colour: levels[rank].colour,
      credit: AREA_CREDIT,
      label: `${names(name)}. ${labels.get(name)!.join(", ")}`,
      tile: true,
    })) : [],
    scale: LEVELS.map(({ rank, label, meaning }) => ({ label: t(label), meaning: t(meaning), colour: levels[rank].colour })),
  };
}

/** Where the storms are and where they are going, with the time beside where each is now, and then each day. */
export function stormLayer(board: WarningBoard | null, { t, time, day }: Words): MapLayer {
  const paths = (board?.warnings ?? []).map(({ path }) => stillToCome(path)).filter((path) => path.length > 0);
  return {
    lines: paths.map((path, i) => ({ id: `storm-${i}`, points: path, colour: BLACK })),
    markers: paths.flatMap((path, i) => path.map((point, step) => {
      const label = `${t("Storm")}, ${time(point.time)}`;
      const tag = step === 0 ? label : isDaily(path, step) ? day(point.time) : undefined;
      return { ...point, id: `storm-${i}-${point.time}`, colour: BLACK, size: step === 0 ? 12 : 6, label, tag };
    })),
    view: paths.flatMap((path) => path.filter((point) => point.time < now() + DAY && isNear(point))), // the next day's
    legend: paths.length > 0 ? [{ label: t("Where the storm is expected to go"), colour: BLACK }] : [],
  };
}

/** A storm's path from its latest known place on. */
const stillToCome = (path: StormPoint[]) => path.slice(Math.max(0, path.findLastIndex((point) => point.time <= now())));

const isNear = ({ lat, lon }: StormPoint) => Math.max(Math.abs(lat - MIDDLE.lat), Math.abs(lon - MIDDLE.lon)) < NEAR;

/** Whether a point on a path is the first in another whole day. */
const isDaily = (path: StormPoint[], step: number) => dayOf(path, step) > dayOf(path, step - 1);

const dayOf = (path: StormPoint[], step: number) => Math.floor((path[step].time - path[0].time) / DAY);

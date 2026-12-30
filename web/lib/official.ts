// The official landslide, flood and storm warnings, from the reports on the DMC's site.

import type { Geometry } from "geojson";
import { useMemo } from "react";
import { api } from "./api";
import { useLive } from "./hooks";
import { useWords, type Words } from "./language";
import type { MapArea, MapLayer, ScaleStep } from "./map";
import type { Info, OfficialWarning, Outlook, Text, WarningBoard } from "./types";

export type Kind = OfficialWarning["kind"];
export type AreaNames = (name: string) => string;

const RED = 3; // the highest rank
const ENDED = "#5a5a5a"; // a grey dark enough to stand out on the map

/** The levels, the mildest first, and what each asks of people. */
const LEVELS: { rank: number; label: Text; meaning: Text }[] = [
  { rank: 1, label: "Yellow", meaning: "Watch out" },
  { rank: 2, label: "Amber", meaning: "Get ready" },
  { rank: RED, label: "Red", meaning: "Act now" },
];

/** What each kind is called, alone and with its level, and who it comes from. */
export const KINDS: Record<Kind, { name: Text; title: Text; source: Text }> = {
  storm: { name: "Storm warning", title: "Storm warning: {level}", source: "Department of Meteorology" },
  landslide: { name: "Landslide warning", title: "Landslide warning: {level}", source: "National Building Research Institute" },
  flood: { name: "Flood warning", title: "Flood warning: {level}", source: "Irrigation Department" },
};

const CREDIT = 'Warnings: <a href="https://www.dmc.gov.lk">DMC Sri Lanka</a>';

const notRead = (board: WarningBoard | null) => !board?.checked;

/** The warnings, or null until they load. */
export const useOfficialWarnings = () => useLive(api.officialWarnings, notRead).result;

/** Only landslide warnings are still shown after they have ended. */
export const hasEnded = (warning: OfficialWarning) => warning.until <= Date.now() / 1000;

export const levelOf = (rank: number): Text => LEVELS[rank - 1].label;

export const titleOf = (warning: OfficialWarning, t: Words["t"]) =>
  hasEnded(warning) ? t("The landslide warning has ended") : t(KINDS[warning.kind].title, { level: levelOf(warning.rank) });

/** The same colours as the flood levels, or grey once it has ended. */
export const colourOf = (warning: OfficialWarning, { hazard }: Info) =>
  hasEnded(warning) ? ENDED : hazard.levels[warning.rank].colour;

/** The one thing to do. */
export function adviceOf(warning: OfficialWarning): Text {
  if (hasEnded(warning)) return "There may be a new one. Call 117 before you go back.";
  if (warning.kind === "storm") return warning.rank === RED ? "Do not go to sea." : "Check before you go to sea.";
  return warning.kind === "landslide" ? "Stay away from steep slopes." : "Stay away from the river.";
}

/** The warnings, the most serious first. */
export const worstFirst = (warnings: OfficialWarning[]) =>
  [...warnings].sort((a, b) => Number(hasEnded(a)) - Number(hasEnded(b)) || b.rank - a.rank);

/** The warnings of one kind. */
export const ofKind = (board: WarningBoard | null, kind: Kind) =>
  (board?.warnings ?? []).filter((warning) => warning.kind === kind);

/** Gives an area's name in the reader's language, where the outlook has it. */
export function useAreaNames(outlook: Outlook | null): AreaNames {
  const { nameOf } = useWords();
  return useMemo(() => {
    const areas = new Map(outlook?.areas.map(({ area }) => [area.name, nameOf(area)]));
    return (name) => areas.get(name) ?? name;
  }, [outlook, nameOf]);
}

/** What the maps of warnings are drawn from. */
export type Drawing = {
  board: WarningBoard;
  info: Info;
  outlines: Record<string, Geometry> | null; // of the areas
  names: AreaNames;
  words: Words;
};

/** The areas with each level of landslide warning, or where it has just ended. */
export function landslideLayer(drawing: Drawing): MapLayer {
  const { board, info, words: { t } } = drawing;
  const inForce = ofKind(board, "landslide").some((warning) => !hasEnded(warning));
  return {
    areas: warnedAreas("landslide", drawing),
    scale: !inForce ? summaryOf("landslide", drawing) : LEVELS.map(({ rank, label, meaning }) => ({
      label: t(label), meaning: t(meaning), colour: info.hazard.levels[rank].colour,
    })),
  };
}

/** The areas with each level of flood warning. */
export function floodWarningLayer(drawing: Drawing): MapLayer {
  const { board, info, words: { t } } = drawing;
  return {
    areas: warnedAreas("flood", drawing),
    legend: worstFirst(ofKind(board, "flood"))
      .filter(({ rank }, i, all) => rank !== all[i - 1]?.rank) // each level once
      .map((warning) => ({ label: titleOf(warning, t), colour: colourOf(warning, info), area: true })),
  };
}

/** Every area with one kind of warning, in its worst level's colour. */
function warnedAreas(kind: Kind, { board, info, outlines, names, words: { t } }: Drawing): MapArea[] {
  if (!outlines) return [];
  const worst = new Map<string, OfficialWarning>();
  for (const warning of ofKind(board, kind)) {
    for (const [name, rank] of Object.entries(warning.areas)) {
      if (rank > (worst.get(name)?.rank ?? 0)) worst.set(name, { ...warning, rank });
    }
  }
  return [...worst].map(([name, warning]) => {
    const colour = colourOf(warning, info);
    const label = `${names(name)}. ${titleOf(warning, t)}`;
    return { id: `${kind}-${name}-${colour}`, geometry: outlines[name], colour, credit: CREDIT, label, tile: true };
  });
}

export const DELAYED: Text = "New warnings can take up to 3 hours to show here. Call 117 to ask.";
const NONE = { storm: "No storm warning now", landslide: "No landslide warning now" } as const;

/** The warnings of one kind as blocks of colour, each with what to do, or that there are none. */
export function summaryOf(kind: keyof typeof NONE, { board, info, words: { t } }: Drawing): ScaleStep[] {
  const { levels, unknown } = info.hazard;
  const warnings = worstFirst(ofKind(board, kind));
  if (warnings.length > 0) {
    return warnings.map((warning) => ({
      label: titleOf(warning, t), meaning: t(adviceOf(warning)), colour: colourOf(warning, info),
    }));
  }
  if (board.checked && board.unread.length === 0) {
    return [{ label: t(NONE[kind]), meaning: board.delayed ? t(DELAYED) : "", colour: levels[0].colour }];
  }
  const meaning = t("We can't check for landslide, flood and storm warnings right now. Call 117 to ask.");
  return [{ label: t(unknown.label), meaning, colour: unknown.colour }];
}

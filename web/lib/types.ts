// The records the API sends, mirroring backend/app/models.py.

import type { Geometry } from "geojson";
import type translations from "./translations.json";

export type Language = "en" | "si" | "ta";

/** A piece of English text that has a Sinhala and a Tamil translation. */
export type Text = keyof typeof translations;

/** A sentence with gaps, e.g. "There is no river gauge within {km} km.", and what fills them. */
export type Phrase = { text: Text; values: Record<string, string | number> };

export type Point = { lat: number; lon: number };

export type Severity = { rank: number; key: string; label: Text; colour: string };

export type Info = {
  hazard: {
    levels: Severity[];
    headlines: Text[]; // what each level means, e.g. "Be ready"
    met_events: string[]; // the Met warnings that matter for this hazard, e.g. "Heavy Rain"
    unknown: Severity;
  };
  risks: Severity[]; // how likely an area is to flood, from low to high
  hotlines: { number: string; name: Text }[];
};

export type Gauge = {
  id: string;
  name: string;
  basin: string;
  lat: number;
  lon: number;
  steps: number[] | null;
  district: string | null;
};

export type GaugeStatus = {
  gauge: Gauge;
  time: number;
  level: number;
  severity: Severity;
  trend: Text; // "rising", "falling" or "not changing"
  fresh: boolean; // read lately enough to show there is no danger now
};

export type HistoryPoint = [time: number, level: number, rank: number];
export type GaugeHistory = { gauge_id: string; points: HistoryPoint[] };

/** How likely a river is to reach Alert level in the next 24 hours. An estimate, not an official warning. */
export type RiverOutlook = {
  gauge: Gauge;
  rain_mm: number; // the rain forecast at the gauge for the next 24 hours
  chance: Severity; // "Low", "Possible" or "Likely"
  text: Phrase; // the same in a sentence
};

/** How likely an area is to flood in the next 3 days. An estimate, not an official warning. */
export type FloodRisk = {
  area: Place;
  risk: Severity; // "Low risk", "Medium risk" or "High risk"
  rain_mm: number; // the rain forecast there for the next 3 days
  rain_steps: number[]; // how much rain makes the risk medium, then high
};

/** What may come: the rain and the rivers that may rise in the next 24 hours, and the areas that may flood in
 *  the next 3 days. */
export type Outlook = {
  rain: TownRain[];
  rivers: RiverOutlook[]; // every river at a normal level, the likeliest to rise first
  tested: Phrase[]; // how often that was right about the past
  areas: FloodRisk[]; // every area, the most at risk first
  areas_tested: Phrase[];
};

/** A past flood's real river readings, to watch on the map. */
export type Replay = {
  gauges: Gauge[];
  history: GaugeHistory[];
  reached: Record<string, (number | null)[]>; // gauge id -> when it first reached each of its warning levels
  facts: Phrase[];
};

export type Place = Point & {
  name: string;
  names: Partial<Record<Language, string>>; // its Sinhala and Tamil names, where known
  near: boolean; // the point is only near the town or village it is named after
  district: string | null;
};
export type HelpPlace = Point & { kind: Text; name: string; distance_km: number; phone: string | null };
/** The rain forecast for a district's main town, in the next 24 hours. */
export type TownRain = { place: Place; mm: number };
export type Rain = { next_24h_mm: number; next_72h_mm: number; severity: Severity };

/** Land a past flood reached, from an official flood map. Not a forecast. */
export type FloodArea = { basin: string; year: number; name: string; geometry: Geometry };

/** A see-through picture of a modelled 1-in-100-year flood, and where it sits. Not official. */
export type ModelledFlood = { south: number; west: number; north: number; east: number; image: string };

export type WarningText = {
  level: string;
  districts: string[];
  en: string;
  si: string;
  ta: string;
  si_back: string;
  ta_back: string;
};

/** A weather warning from the Department of Meteorology, in its own words in three languages. */
export type MetWarning = {
  id: string;
  event: string; // e.g. "Heavy Rain"
  level: "yellow" | "amber" | "red";
  rank: number;
  label: string; // e.g. "Amber Warning (Be Prepared)"
  colour: string;
  headline: Record<Language, string>;
  description: Record<Language, string>;
  starts: number;
  until: number;
  districts: string[];
  divisions: string[];
  unplaced: string[]; // named DS divisions not found on the map
  geometry: Geometry | null;
};

/** Where a storm was, or is expected to be. */
export type StormPoint = Point & { time: number };

/** A landslide, flood or storm warning, read from an official report on the DMC's site. */
export type OfficialWarning = {
  kind: "landslide" | "flood" | "storm";
  rank: number; // 1 for yellow, 2 for amber, 3 for red: the highest anywhere, or the level at one place
  until: number;
  url: string; // the report
  areas: Record<string, number>; // each DS division it is for, and its level there; none for a storm
  unplaced: string[]; // named DS divisions not found on the map
  river: string; // a flood's
  text: string; // what the report says about a storm, in English
  path: StormPoint[]; // a storm's
};

/** The official warnings on the DMC's site. */
export type WarningBoard = {
  warnings: OfficialWarning[];
  unread: DmcReport[]; // reports the app could not read, so people are sent to them
  checked: boolean; // false when they were not read lately, so there may be more
  delayed: boolean; // true when read from a copy of the DMC's site, which can be a few hours behind
};

/** Written by the AI and, once published, approved by an officer. */
export type PublicWarning = {
  id: string;
  kind: "warning" | "answer"; // an answer is to what people are asking
  status: "draft" | "published";
  text: WarningText;
  source: string;
  unknown_numbers: string[] | null; // numbers in the AI's draft but not in its source; null if not checked
  drafted_at: number;
  approved_by: string | null;
  approved_at: number | null;
};

export type PlaceStatus = {
  place: Place;
  severity: Severity;
  headline: Text; // what the level means, e.g. "Be ready"
  reasons: Phrase[];
  advice: Text[]; // a few short steps
  gauge: GaugeStatus | null; // the nearest, if it is near enough to say something about this place
  gauge_distance_km: number | null;
  rain: Rain | null;
  outlook: RiverOutlook | null; // null if the river near here is already high, or can't be estimated
  flood_risk: FloodRisk | null; // null if it can't be estimated
  warnings: PublicWarning[]; // warnings and answers approved by a DMC officer in this app
  official: OfficialWarning[]; // from the reports on the DMC's site, each with its level here
  official_checked: boolean; // false when those could not be read lately, so there may be more
  met_warnings: MetWarning[]; // from the Department of Meteorology
  met_checked: boolean; // false when its warnings could not be read lately, so there may be more
};

export type PhotoCheck = {
  shows_flooding: boolean;
  water_depth: string;
  people_in_danger: boolean;
  summary: string;
};

export type Report = Point & {
  id: string;
  time: number;
  text: string;
  sos: boolean;
  people: number | null;
  photo: string | null;
  check: PhotoCheck | null;
  seen_at: number | null; // when an officer marked it as seen
};

/** One thing many people are asking, and what they wrote. */
export type Topic = { question: string; messages: string[] };

export type RumourVerdict = { verdict: string; explanation: string; based_on: string[] };
export type Household = {
  people: number;
  children: number;
  elderly: number;
  medicines: boolean;
  mobility_needs: boolean;
  pets: boolean;
};
export type FamilyPlan = { do_now: string[]; pack: string[]; leave_when: string };

export type DmcReport = { title: string; kind: string; published: string; url: string };
export type AuditEntry = {
  id: string;
  time: number;
  kind: string;
  model: string;
  source: string;
  prompt: string;
  output: string;
};

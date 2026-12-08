// What can be drawn on the map. Each kind of data (rivers, rain, floods, warnings, help) makes its own
// layer, so something new is a new layer, and the map itself never has to change.

import type { Geometry } from "geojson";
import type { IconName } from "./icons";
import type { Point } from "./types";

export type MapMarker = Point & {
  id: string;
  label: string; // shown on hover
  colour?: string;
  tag?: string; // a short label always shown beside it, for the markers that matter
  side?: "right" | "bottom"; // the side of it the tag is on, instead of wherever there is room
  icon?: IconName; // drawn instead of a dot: small and plain or, with a colour, as a big round sign
  number?: number; // written inside the marker, e.g. millimetres of rain
  size?: number;
  onClick?: () => void;
};

export type MapArea = {
  id: string;
  geometry: Geometry;
  colour: string;
  credit: string; // who the area comes from, shown in the map's corner
  label?: string; // shown on hover; areas without one are a pale background, e.g. a warning area
  tile?: boolean; // one of many side by side that cover the map
  solid?: boolean; // hides the map under it
};

/** A line through points, with its label in the middle: a path, which is thick and dashed, or a distance. */
export type MapLine = { id: string; points: Point[]; colour: string; credit: string; path?: boolean; label?: string };

/** A see-through picture laid over the map, e.g. a flood model. */
export type MapImage = {
  id: string;
  url: string;
  bounds: [[number, number], [number, number]]; // [[south, west], [north, east]]
};

/** One step of a scale, from least to most: a warning level, a risk or an amount of rain. */
export type ScaleStep = { label: string; meaning: string; colour: string };

/** What any other mark means: a dot, a shaded area or an icon, in plain words. */
export type LegendItem = { label: string; colour?: string; area?: boolean; icon?: IconName };

export type MapLayer = {
  markers?: MapMarker[];
  areas?: MapArea[];
  images?: MapImage[];
  lines?: MapLine[];
  view?: Point[]; // what to make room for, besides Sri Lanka
  atSea?: boolean; // it has its own land, so all the rest is blue sea
  scale?: ScaleStep[];
  legend?: LegendItem[];
};

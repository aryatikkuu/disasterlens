// Where a storm is, how far away, and where it is going, all from the Department of Meteorology's forecast path.

import type { MapLayer } from "./map";
import { CREDIT } from "./met";
import { colourOf, type Drawing, ofKind, summaryOf } from "./official";
import { CREDIT as AREA_CREDIT } from "./risk";
import type { OfficialWarning, Point, StormPoint } from "./types";

const DAY = 24 * 3600;
const MIDDLE = { lat: 7.8, lon: 80.8 }, NEAR = 7; // of Sri Lanka, and how many degrees away the map makes room for a storm
const KM_PER_DEGREE = 111;
const TAG_ROOM = 1; // how many degrees under a point its tag needs
const BLACK = "#0b0b0b", WHITE = "#ffffff";

const now = () => Date.now() / 1000;

/** How far the storm is from a place now, to the nearest 10 km, or null if its path doesn't say. */
export function stormKm({ path }: OfficialWarning, place: Point): number | null {
  const storm = stormAt(path, now());
  if (!storm) return null;
  const across = (storm.lon - place.lon) * Math.cos(place.lat * Math.PI / 180); // close enough, this near the equator
  return Math.round(Math.hypot(storm.lat - place.lat, across) * KM_PER_DEGREE / 10) * 10;
}

/** Sri Lanka in plain white, in a blue sea. */
export function islandLayer({ outlines, names }: Drawing): MapLayer {
  return {
    atSea: true,
    areas: Object.entries(outlines ?? {}).map(([name, geometry]) => ({
      id: `island-${name}`, geometry, colour: WHITE, credit: AREA_CREDIT, label: names(name), tile: true, solid: true,
    })),
  };
}

/** Each storm now as a big sign, how far it is from the picked place, and where it will be each day after. */
export function stormLayer(drawing: Drawing, picked?: Point | null): MapLayer {
  const { board, info, words: { t, day } } = drawing;
  const storms = ofKind(board, "storm").flatMap((warning) => {
    const here = stormAt(warning.path, now());
    return here ? [{ warning, here, days: nextDays(warning.path) }] : [];
  });
  return {
    lines: storms.flatMap(({ warning, here }) => [
      ...(picked ? [{
        id: "storm-distance", points: [picked, here], colour: WHITE, credit: CREDIT,
        label: t("{km} km", { km: stormKm(warning, picked)! }),
      }] : []),
      { id: "storm-path", points: [here, ...warning.path.filter(({ time }) => time > here.time)], colour: WHITE, credit: CREDIT, path: true },
    ]),
    markers: storms.flatMap(({ warning, here, days }) => [
      { ...here, id: "storm-now", icon: "storm" as const, colour: colourOf(warning, info), label: "", tag: t("Storm now"), side: "right" as const },
      ...days.map((point, i) => ({
        ...point, id: `storm-day-${i}`, colour: BLACK, label: "", tag: i === 0 ? t("Tomorrow") : day(point.time), side: "bottom" as const,
      })),
    ]),
    view: storms.flatMap(({ here, days }) => [here, ...days.slice(0, 1)]).filter(isNear)
      .map(({ lat, lon }) => ({ lat: lat - TAG_ROOM, lon })),
    scale: summaryOf("storm", drawing),
  };
}

/** Where a storm is expected to be at a time, between the points on its path, or null once the path has ended. */
function stormAt(path: StormPoint[], time: number): StormPoint | null {
  const next = path.findIndex((point) => point.time >= time);
  if (next < 0) return null;
  const to = path[next], from = path[next - 1] ?? to;
  const part = (time - from.time) / (to.time - from.time || 1);
  const between = (start: number, end: number) => start + (end - start) * part;
  return { time, lat: between(from.lat, to.lat), lon: between(from.lon, to.lon) };
}

/** Where a storm is expected to be at this time tomorrow, and each day after that. */
function nextDays(path: StormPoint[]): StormPoint[] {
  const days: StormPoint[] = [];
  let point = stormAt(path, now() + DAY);
  while (point) {
    days.push(point);
    point = stormAt(path, point.time + DAY);
  }
  return days;
}

const isNear = ({ lat, lon }: Point) => Math.max(Math.abs(lat - MIDDLE.lat), Math.abs(lon - MIDDLE.lon)) < NEAR;

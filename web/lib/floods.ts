// Where floods reach, for the map: official past-flood maps first, and a flood model for rivers
// without one. Both are drawn for rivers above normal at the slider's time, and for the picked
// place's river. Neither is a forecast.

import { useEffect, useRef, useState } from "react";
import type { MapArea, MapImage } from "../components/RiverMap";
import { api } from "./api";
import { useLoad } from "./hooks";
import { gaugesAt, severityOf, type useRivers } from "./rivers";
import type { FloodArea, Info, ModelledFlood, Point } from "./types";

export const PAST_FLOOD = { label: "Flooded before", colour: "#5c6bc0" };
export const MODELLED_FLOOD = { label: "Worst case (estimate)", colour: "#26c6da" };
const CREDIT = "Past flood maps: Irrigation Department, Sri Lanka";

type Picked = { point: Point; basin?: string } | null;

/** The flood areas and model pictures to draw at `time`. */
export function useFloods(rivers: ReturnType<typeof useRivers>, info: Info | null, time: number, picked: Picked = null) {
  const official = useLoad(api.floodAreas).result;
  const high = gaugesAt(rivers.gauges, rivers.history, time).filter(({ point }) => point[2] > 0);
  const highest = new Map<string, number>(); // each river's highest warning level
  for (const { gauge, point } of high) highest.set(gauge.basin, Math.max(highest.get(gauge.basin) ?? 0, point[2]));

  const mapped = new Set((official ?? []).map((area) => area.basin));
  const unmapped = (basin?: string) => official !== null && !!basin && !mapped.has(basin);
  const modelAround = [
    ...high.filter(({ gauge }) => unmapped(gauge.basin)).map(({ gauge }) => ({ lat: gauge.lat, lon: gauge.lon })),
    ...(picked && unmapped(picked.basin) ? [picked.point] : []),
  ];
  const images = useModelPictures(modelAround);
  return { areas: officialAreas(official ?? [], highest, info, picked?.basin), images };
}

/** Official past-flood areas: rivers above normal in their warning colour, and the picked
 *  place's river in a calm colour. */
function officialAreas(
  areas: FloodArea[], highest: Map<string, number>, info: Info | null, pickedBasin?: string,
): MapArea[] {
  return areas.flatMap((area) => {
    const rank = highest.get(area.basin);
    const shading = rank ? severityOf(info, rank) : area.basin === pickedBasin ? PAST_FLOOD : undefined;
    if (!shading) return [];
    return [{
      id: `flood-${area.name}`,
      geometry: area.geometry,
      colour: shading.colour,
      label: `Flooded in ${area.year} (${area.basin})`,
      credit: CREDIT,
    }];
  });
}

/** The flood model's picture around each point, asked for once per point. */
function useModelPictures(points: Point[]): MapImage[] {
  const [pictures, setPictures] = useState<Record<string, ModelledFlood>>({});
  const asked = useRef(new Set<string>());
  const keys = points.map(({ lat, lon }) => `${lat},${lon}`);
  const wanted = keys.join("|");

  useEffect(() => {
    for (const key of wanted ? wanted.split("|") : []) {
      if (asked.current.has(key)) continue;
      asked.current.add(key);
      const [lat, lon] = key.split(",").map(Number);
      api.floodModel({ lat, lon }).then(
        (picture) => setPictures((old) => ({ ...old, [key]: picture })),
        () => asked.current.delete(key), // ask again next time
      );
    }
  }, [wanted]);

  return keys.flatMap((key) => {
    const picture = pictures[key];
    if (!picture) return [];
    return [{ id: `model-${key}`, url: picture.image, bounds: [[picture.south, picture.west], [picture.north, picture.east]] }];
  });
}

// Where floods reach, for the map: official past-flood maps first, and a flood model for rivers
// without one. Both are drawn for rivers above normal at the slider's time, and for the picked
// place's river. Neither is a forecast.

import { useEffect, useRef, useState } from "react";
import type { MapArea, MapImage } from "../components/RiverMap";
import type { LegendItem } from "../components/ui";
import { api } from "./api";
import { useLoad } from "./hooks";
import { useWords, type Words } from "./language";
import { gaugesAt, type useRivers } from "./rivers";
import type { FloodArea, ModelledFlood, Point } from "./types";

const PAST_COLOUR = "#1e88e5";
const MODEL_COLOUR = "#4fc3f7";
const CREDIT = "Past flood maps: Irrigation Department, Sri Lanka";

type Picked = { point: Point; basin?: string } | null;

/** The flood areas and model pictures to draw at `time`, and their legend entries. */
export function useFloods(rivers: ReturnType<typeof useRivers>, time: number, picked: Picked = null) {
  const { t } = useWords();
  const official = useLoad(api.floodAreas).result;
  const high = gaugesAt(rivers.gauges, rivers.history, time).filter(({ point }) => point[2] > 0);
  const shown = new Set([...high.map(({ gauge }) => gauge.basin), ...(picked?.basin ? [picked.basin] : [])]);

  const mapped = new Set((official ?? []).map((area) => area.basin));
  const unmapped = (basin?: string) => official !== null && !!basin && !mapped.has(basin);
  const modelAround = [
    ...high.filter(({ gauge }) => unmapped(gauge.basin)).map(({ gauge }) => ({ lat: gauge.lat, lon: gauge.lon })),
    ...(picked && unmapped(picked.basin) ? [picked.point] : []),
  ];
  const images = useModelPictures(modelAround);
  const areas = officialAreas(official ?? [], shown, t);
  const legend: LegendItem[] = [];
  if (areas.length) legend.push({ label: t("Land that flooded before"), colour: PAST_COLOUR, area: true });
  if (images.length) legend.push({ label: t("Could flood in a very big flood (estimate)"), colour: MODEL_COLOUR, area: true });
  return { areas, images, legend };
}

/** Official past-flood areas of the rivers to show, all in one water colour. */
function officialAreas(areas: FloodArea[], shown: Set<string>, t: Words["t"]): MapArea[] {
  return areas.filter((area) => shown.has(area.basin)).map((area) => ({
    id: `flood-${area.name}`,
    geometry: area.geometry,
    colour: PAST_COLOUR,
    label: t("Flooded in {year} ({river})", { year: area.year, river: area.basin }),
    credit: CREDIT,
  }));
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

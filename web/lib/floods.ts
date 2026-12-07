// Where floods reach, for the map: official past-flood maps first, and a flood model for rivers
// without one. Both are drawn for rivers above normal at the map's time, and for the picked
// place's river. Neither is a forecast.

import { useEffect, useRef, useState } from "react";
import { api } from "./api";
import { useLoad } from "./hooks";
import { useWords } from "./language";
import type { MapImage, MapLayer } from "./map";
import { gaugesAt, type RiverView } from "./rivers";
import type { ModelledFlood, Point } from "./types";

const PAST_COLOUR = "#1e88e5";
const MODEL_COLOUR = "#4fc3f7";
const CREDIT = "Past flood maps: Irrigation Department, Sri Lanka";

/** The flood areas and model pictures to draw at `time`, all in one water colour. */
export function useFloodLayer(rivers: RiverView, time: number, picked?: Point | null, basin?: string): MapLayer {
  const { t } = useWords();
  const official = useLoad(api.floodAreas).result;
  const high = gaugesAt(rivers, time).filter(({ point }) => point[2] > 0).map(({ gauge }) => gauge);
  const shown = new Set([...high.map((gauge) => gauge.basin), basin]);

  const mapped = new Set(official?.map((area) => area.basin));
  const unmapped = (river?: string) => official !== null && !!river && !mapped.has(river);
  const images = useModelPictures([
    ...high.filter((gauge) => unmapped(gauge.basin)),
    ...(picked && unmapped(basin) ? [picked] : []),
  ]);
  const areas = (official ?? []).filter((area) => shown.has(area.basin)).map((area) => ({
    id: `flood-${area.name}`,
    geometry: area.geometry,
    colour: PAST_COLOUR,
    label: t("Flooded in {year} ({river})", { year: area.year, river: area.basin }),
    credit: CREDIT,
  }));
  return {
    areas,
    images,
    legend: [
      ...(areas.length ? [{ label: t("Land that flooded before"), colour: PAST_COLOUR, area: true }] : []),
      ...(images.length ? [{ label: t("Could flood in a very big flood (estimate)"), colour: MODEL_COLOUR, area: true }] : []),
    ],
  };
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

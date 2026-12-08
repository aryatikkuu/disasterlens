"use client";
// The map with everything around it, for citizens and officers: the switch between the rivers, floods, landslides,
// storms and rain, what the marks mean, and the slider to look back.

import dynamic from "next/dynamic";
import { type ReactNode, useMemo } from "react";
import { api } from "../lib/api";
import { useFloodLayer } from "../lib/floods";
import { useLoad } from "../lib/hooks";
import { useWords } from "../lib/language";
import type { MapLayer } from "../lib/map";
import { metLayer } from "../lib/met";
import { floodWarningLayer, landslideLayer, ofKind, useAreaNames } from "../lib/official";
import { rainLayer } from "../lib/rain";
import { riskLayer } from "../lib/risk";
import { highRiverLayer, riverLayer, type RiverView, type Timeline } from "../lib/rivers";
import { islandLayer, stormLayer } from "../lib/storm";
import type { Info, MetWarning, Outlook, Point, Text, WarningBoard } from "../lib/types";
import Icon from "./Icon";
import TimeSlider from "./TimeSlider";
import { inColour, RainCredit, Tabs } from "./ui";

export const loadMap = () => import("./RiverMap");
const RiverMap = dynamic(loadMap, { ssr: false, loading: () => <div className="map-box"><div className="map" /></div> });

export const MAP_ID = "map";
const MAPS = { river: "Rivers", flood: "Floods", landslide: "Landslides", storm: "Storm", rain: "Rain" } as const;
export type MapName = keyof typeof MAPS; // each is also the name of its icon

const CAPTIONS: Record<MapName, Text> = {
  river: "River levels", flood: "Where it may flood", landslide: "Landslide warnings",
  storm: "Where the storm is expected to go", rain: "Rain in the next 24 hours",
};

type Props = {
  info: Info | null;
  rivers: RiverView;
  timeline: Timeline;
  met: MetWarning[];
  board: WarningBoard | null; // null when the map shows the past, like the outlook
  outlook: Outlook | null;
  wanted: MapName; // what it shows, if there is anything to show
  onWant: (map: MapName) => void;
  extra: MapLayer; // what only this screen shows
  picked?: Point | null;
  basin?: string; // the picked place's river
  replaying?: boolean;
  onPick?: (point: Point) => void;
  children?: ReactNode; // more buttons beside the slider
};

export default function MapPanel({
  info, rivers, timeline, met, board, outlook, wanted, onWant, extra, picked, basin, replaying = false, onPick, children,
}: Props) {
  const words = useWords();
  const { t } = words;
  const missing = (map: MapName) => map !== "river" && !(map === "landslide" || map === "storm" ? board : outlook);
  const map = missing(wanted) ? "river" : wanted;
  const outlines = useLoad(api.areas).result;
  const floods = useFloodLayer(rivers, timeline.time, picked, basin);
  const metAreas = metLayer(met, info, t);
  const names = useAreaNames(outlook);
  const drawing = useMemo(() => board && info && { board, info, outlines, names, words }, [board, info, outlines, names, words]);
  const landslides = useMemo(() => (drawing ? landslideLayer(drawing) : {}), [drawing]);
  const floodWarnings = useMemo(() => (drawing ? floodWarningLayer(drawing) : {}), [drawing]);
  const island = useMemo(() => (drawing ? islandLayer(drawing) : {}), [drawing]);
  const storms = useMemo(() => (drawing ? stormLayer(drawing, picked) : {}), [drawing, picked]);
  const risks = useMemo(() => { // there are hundreds of areas, so they are drawn again only when they change
    const warned = new Set(ofKind(board, "flood").flatMap(({ areas }) => Object.keys(areas))); // a warning beats an estimate
    const estimated = (outlook?.areas ?? []).filter(({ area }) => !warned.has(area.name));
    return riskLayer(estimated, outlines, info?.risks ?? [], words);
  }, [board, outlook, outlines, info, words]);
  const layers = {
    river: () => [riverLayer(rivers, info, timeline.time, t, outlook), floods, metAreas, extra],
    flood: () => [risks, floodWarnings, highRiverLayer(rivers, info, timeline.time, t)],
    landslide: () => [landslides],
    storm: () => [island, storms],
    rain: () => [rainLayer(outlook?.rain ?? [], words, onPick), metAreas],
  }[map]();

  return (
    <section className="map-panel" id={MAP_ID}>
      <Tabs tabs={MAPS} active={map} onChange={onWant} disabled={missing} before={(name) => <Icon name={name} />} />
      <h2 className="caption">{t(CAPTIONS[map])}</h2>
      <RiverMap layers={layers} wide={map !== "river"} picked={picked} onPick={onPick} />
      <Legend layers={layers} />
      {(map === "flood" || map === "rain") && <RainCredit />}
      <details className="past" open={replaying || undefined}>
        <summary>{t("See past days")}</summary>
        <div className="row">
          <TimeSlider key={String(replaying)} replay={replaying} timeline={timeline} />
          {children}
        </div>
      </details>
    </section>
  );
}

/** What each mark on the map means, in plain words: the scale as blocks of colour, then everything else. */
function Legend({ layers }: { layers: MapLayer[] }) {
  const scale = layers.flatMap((layer) => layer.scale ?? []);
  const items = layers.flatMap((layer) => layer.legend ?? []);
  return (
    <>
      <ul className="scale">
        {scale.map(({ label, meaning, colour }) => (
          <li key={label} style={inColour(colour)}><strong>{label}</strong> {meaning}</li>
        ))}
      </ul>
      {items.length > 0 && (
        <ul className="legend">
          {items.map(({ label, colour, area, icon }) => (
            <li key={label}>
              {icon ? <Icon name={icon} /> : <i className={area ? "area" : undefined} style={{ background: colour }} />} {label}
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

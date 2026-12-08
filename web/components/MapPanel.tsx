"use client";
// The map with everything around it, for citizens and officers: the switch between the rivers, the official
// warnings, the areas that may flood and the rain, what the marks mean, and the slider to look back.

import dynamic from "next/dynamic";
import { type ReactNode, useMemo, useState } from "react";
import { api } from "../lib/api";
import { useFloodLayer } from "../lib/floods";
import { useLoad } from "../lib/hooks";
import { useWords } from "../lib/language";
import type { MapLayer } from "../lib/map";
import { metLayer } from "../lib/met";
import { stormLayer, useAreaNames, warningLayer } from "../lib/official";
import { rainLayer } from "../lib/rain";
import { riskLayer } from "../lib/risk";
import { highRiverLayer, riverLayer, type RiverView, type Timeline } from "../lib/rivers";
import type { Info, MetWarning, Outlook, Point, WarningBoard } from "../lib/types";
import Icon from "./Icon";
import TimeSlider from "./TimeSlider";
import { inColour, RainCredit, Tabs } from "./ui";

export const loadMap = () => import("./RiverMap");
const RiverMap = dynamic(loadMap, { ssr: false, loading: () => <div className="map-box"><div className="map" /></div> });

export const MAP_ID = "map";
const MAPS = {
  rivers: "River levels", warnings: "Warnings now", areas: "Where it may flood", rain: "Rain in the next 24 hours",
} as const;
export type MapName = keyof typeof MAPS;

type Props = {
  info: Info | null;
  rivers: RiverView;
  timeline: Timeline;
  met: MetWarning[];
  board: WarningBoard | null; // null when the map shows the past, like the outlook
  outlook: Outlook | null;
  first?: MapName; // what it shows until another is chosen
  extra: MapLayer; // what only this screen shows
  picked?: Point | null;
  basin?: string; // the picked place's river
  replaying?: boolean;
  onPick?: (point: Point) => void;
  children?: ReactNode; // more buttons beside the slider
};

export default function MapPanel({
  info, rivers, timeline, met, board, outlook, first = "rivers", extra, picked, basin, replaying = false, onPick, children,
}: Props) {
  const words = useWords();
  const { t } = words;
  const [chosen, choose] = useState<MapName | null>(null);
  const missing = (map: MapName) => map !== "rivers" && !(map === "warnings" ? board : outlook);
  const wanted = chosen ?? first;
  const map = missing(wanted) ? "rivers" : wanted;
  const outlines = useLoad(api.areas).result;
  const floods = useFloodLayer(rivers, timeline.time, picked, basin);
  const metAreas = metLayer(met, info, t);
  const names = useAreaNames(outlook);
  const warned = useMemo(() => warningLayer(board, outlines, names, info, t), [board, outlines, names, info, t]);
  const storms = useMemo(() => stormLayer(board, words), [board, words]);
  const risks = useMemo( // there are hundreds of areas, so they are drawn again only when they change
    () => riskLayer(outlook?.areas ?? [], outlines, info?.risks ?? [], words), [outlook, outlines, info, words],
  );
  const layers = {
    rivers: () => [riverLayer(rivers, info, timeline.time, t, outlook), floods, metAreas, extra],
    warnings: () => [warned, metAreas, storms],
    areas: () => [risks, highRiverLayer(rivers, info, timeline.time, t)],
    rain: () => [rainLayer(outlook?.rain ?? [], words, onPick), metAreas],
  }[map]();

  return (
    <section className="map-panel" id={MAP_ID}>
      <Tabs tabs={MAPS} active={map} onChange={choose} disabled={missing} />
      <RiverMap layers={layers} wide={map !== "rivers"} picked={picked} onPick={onPick} />
      <Legend layers={layers} />
      {(map === "areas" || map === "rain") && <RainCredit />}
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

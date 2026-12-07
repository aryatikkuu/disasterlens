"use client";
// The map with everything around it, for citizens and officers: the switch between the rivers, the areas that
// may flood and the rain, what the marks mean, and the slider to look back.

import dynamic from "next/dynamic";
import { type ReactNode, useMemo, useState } from "react";
import { api } from "../lib/api";
import { useFloodLayer } from "../lib/floods";
import { useLoad } from "../lib/hooks";
import { useWords } from "../lib/language";
import type { MapLayer } from "../lib/map";
import { metLayer } from "../lib/met";
import { rainLayer } from "../lib/rain";
import { riskLayer } from "../lib/risk";
import { highRiverLayer, riverLayer, type RiverView, type Timeline } from "../lib/rivers";
import type { Info, MetWarning, Outlook, Point } from "../lib/types";
import Icon from "./Icon";
import TimeSlider from "./TimeSlider";
import { inColour, RainCredit, Tabs } from "./ui";

export const loadMap = () => import("./RiverMap");
const RiverMap = dynamic(loadMap, { ssr: false, loading: () => <div className="map-box"><div className="map" /></div> });

export const MAP_ID = "map";
const MAPS = { rivers: "River levels", areas: "Where it may flood", rain: "Rain in the next 24 hours" } as const;

type Props = {
  info: Info | null;
  rivers: RiverView;
  timeline: Timeline;
  met: MetWarning[];
  outlook: Outlook | null; // null when the map shows the past
  first?: keyof typeof MAPS; // what it shows to begin with
  extra: MapLayer; // what only this screen shows
  picked?: Point | null;
  basin?: string; // the picked place's river
  replaying?: boolean;
  onPick?: (point: Point) => void;
  children?: ReactNode; // more buttons beside the slider
};

export default function MapPanel({
  info, rivers, timeline, met, outlook, first = "rivers", extra, picked, basin, replaying = false, onPick, children,
}: Props) {
  const words = useWords();
  const { t } = words;
  const [chosen, choose] = useState(first);
  const map = outlook ? chosen : "rivers";
  const outlines = useLoad(api.areas).result;
  const floods = useFloodLayer(rivers, timeline.time, picked, basin);
  const warnings = metLayer(met, info, t);
  const risks = useMemo( // there are hundreds of areas, so they are drawn again only when they change
    () => riskLayer(outlook?.areas ?? [], outlines, info?.risks ?? [], words), [outlook, outlines, info, words],
  );
  const layers = {
    rivers: () => [riverLayer(rivers, info, timeline.time, t, outlook), floods, warnings, extra],
    areas: () => [risks, highRiverLayer(rivers, info, timeline.time, t)],
    rain: () => [rainLayer(outlook?.rain ?? [], words, onPick), warnings],
  }[map]();

  return (
    <section className="map-panel" id={MAP_ID}>
      <Tabs tabs={MAPS} active={map} onChange={choose} disabled={!outlook} />
      <RiverMap layers={layers} wide={map !== "rivers"} picked={picked} onPick={onPick} />
      <Legend layers={layers} />
      {map !== "rivers" && <RainCredit />}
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

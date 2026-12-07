"use client";
// The map with everything around it, for citizens and officers: the switch between rivers and rain, what
// the marks mean, and the slider to look back.

import dynamic from "next/dynamic";
import { type ReactNode, useState } from "react";
import { useFloodLayer } from "../lib/floods";
import { useWords } from "../lib/language";
import type { MapLayer } from "../lib/map";
import { metLayer } from "../lib/met";
import { rainLayer } from "../lib/rain";
import { riverLayer, type RiverView, type Timeline } from "../lib/rivers";
import type { Info, MetWarning, Outlook, Point } from "../lib/types";
import Icon from "./Icon";
import TimeSlider from "./TimeSlider";
import { inColour, RainCredit, Tabs } from "./ui";

const RiverMap = dynamic(() => import("./RiverMap"), { ssr: false });

export const MAP_ID = "map";
const MAPS = { rivers: "River levels", rain: "Rain in the next 24 hours" } as const;

type Props = {
  info: Info | null;
  rivers: RiverView;
  timeline: Timeline;
  met: MetWarning[];
  outlook: Outlook | null; // null when the map shows the past
  extra: MapLayer; // what only this screen shows
  picked?: Point | null;
  basin?: string; // the picked place's river
  replaying?: boolean;
  onPick?: (point: Point) => void;
  children?: ReactNode; // more buttons beside the slider
};

export default function MapPanel({
  info, rivers, timeline, met, outlook, extra, picked, basin, replaying = false, onPick, children,
}: Props) {
  const words = useWords();
  const { t } = words;
  const [map, setMap] = useState<keyof typeof MAPS>("rivers");
  const rain = outlook?.rain ?? [];
  const showRain = map === "rain" && rain.length > 0;
  const floods = useFloodLayer(rivers, timeline.time, picked, basin);
  const warnings = metLayer(met, info, t);
  const layers = showRain
    ? [rainLayer(rain, words, onPick), warnings]
    : [riverLayer(rivers, info, timeline.time, t, outlook), floods, warnings, extra];

  return (
    <section className="map-panel" id={MAP_ID}>
      {rain.length > 0 && <Tabs tabs={MAPS} active={map} onChange={setMap} />}
      <RiverMap layers={layers} picked={picked} onPick={onPick} />
      <Legend layers={layers} />
      {showRain && <RainCredit />}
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

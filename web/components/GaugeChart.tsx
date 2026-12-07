"use client";
// One gauge's level over time, with its warning levels drawn across.
// Hover to read any point; the dotted line marks the time chosen on the map slider.

import { useState } from "react";
import { useWords } from "../lib/language";
import type { HistoryPoint, Severity, Text } from "../lib/types";

const WIDTH = 360;
const HEIGHT = 180;
const PAD = { top: 12, right: 100, bottom: 22, left: 34 };
const INK = "#0b0b0b";
const MUTED = "#5a5a5a";

type Props = {
  points: HistoryPoint[];
  steps: number[] | null; // the level where each warning level starts
  levels: Severity[]; // levels[i + 1] starts at steps[i]
  marker?: number; // the slider's time
  caption?: Text;
};

const LAST_30_DAYS = "River level over the last 30 days. Touch the line to read it.";

export default function GaugeChart({ points, steps, levels, marker, caption = LAST_30_DAYS }: Props) {
  const words = useWords();
  const [hover, setHover] = useState<HistoryPoint | null>(null);
  if (points.length < 2) return <p className="muted">{words.t("Not enough readings to draw a chart.")}</p>;

  const times = points.map(([time]) => time);
  const values = [...points.map(([, level]) => level), ...(steps ?? [])];
  const [t0, t1] = [Math.min(...times), Math.max(...times)];
  const [v0, v1] = [Math.min(...values), Math.max(...values)];
  const x = (time: number) => PAD.left + ((time - t0) / (t1 - t0)) * (WIDTH - PAD.left - PAD.right);
  const y = (level: number) => HEIGHT - PAD.bottom - ((level - v0) / (v1 - v0 || 1)) * (HEIGHT - PAD.top - PAD.bottom);
  const line = points.map(([time, level]) => `${x(time)},${y(level)}`).join(" ");

  /** Snap the crosshair to the reading nearest the pointer. */
  const onMove = (event: React.PointerEvent<SVGSVGElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    const time = t0 + ((event.clientX - box.left) / box.width * WIDTH - PAD.left) / (WIDTH - PAD.left - PAD.right) * (t1 - t0);
    setHover(points.reduce((best, point) => (Math.abs(point[0] - time) < Math.abs(best[0] - time) ? point : best)));
  };

  return (
    <figure className="chart">
      <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} onPointerMove={onMove} onPointerLeave={() => setHover(null)}>
        {/* time axis: first and last day */}
        <line x1={PAD.left} x2={WIDTH - PAD.right} y1={HEIGHT - PAD.bottom} y2={HEIGHT - PAD.bottom} stroke="#d9d9d9" />
        {[t0, t1].map((time) => (
          <text key={time} x={x(time)} y={HEIGHT - 6} fontSize="10" fill={MUTED} textAnchor={time === t0 ? "start" : "end"}>
            {words.day(time)}
          </text>
        ))}
        {/* level axis: lowest and highest */}
        {[v0, v1].map((level) => (
          <text key={level} x={PAD.left - 4} y={y(level) + 3} fontSize="10" fill={MUTED} textAnchor="end">
            {level.toFixed(1)}
          </text>
        ))}
        {/* warning levels, each labelled so colour is never the only clue */}
        {steps?.map((step, i) => (
          <g key={step}>
            <line x1={PAD.left} x2={WIDTH - PAD.right} y1={y(step)} y2={y(step)} stroke={levels[i + 1]?.colour} strokeDasharray="4 3" />
            <text x={WIDTH - PAD.right + 4} y={y(step) + 3} fontSize="10" fontWeight="700" fill={INK}>
              {levels[i + 1] && words.t(levels[i + 1].label)} {step}
            </text>
          </g>
        ))}
        {marker && marker >= t0 && (
          <line x1={x(marker)} x2={x(marker)} y1={PAD.top} y2={HEIGHT - PAD.bottom} stroke={MUTED} strokeDasharray="2 2" />
        )}
        <polyline points={line} fill="none" stroke={INK} strokeWidth="2.5" strokeLinejoin="round" />
        {hover && (
          <g>
            <line x1={x(hover[0])} x2={x(hover[0])} y1={PAD.top} y2={HEIGHT - PAD.bottom} stroke={MUTED} />
            <circle cx={x(hover[0])} cy={y(hover[1])} r="4" fill={INK} stroke="#fff" strokeWidth="2" />
          </g>
        )}
      </svg>
      <figcaption className="muted">
        {hover
          ? words.t("{time}: highest level {level}", { time: words.time(hover[0]), level: hover[1] })
          : words.t(caption)}
      </figcaption>
    </figure>
  );
}

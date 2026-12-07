"use client";
// How much water there is, against the lines where each level starts: a river and its warning levels, or the
// rain on its way and how much of it brings floods.

import type { CSSProperties } from "react";
import { useWords } from "../../lib/language";
import type { Severity } from "../../lib/types";

// How far up the picture each thing is, in percent. The warning levels are always the same distance apart, so
// every picture looks alike and the words never overlap.
const LOWEST = 10, FIRST_STEP = 42, STEP = 22, TOP = 96;

type Props = {
  label: string; // what the water is
  level: number;
  lowest: number; // the least it can be, or has been lately
  steps: number[]; // where each level starts
  levels: Severity[]; // levels[i + 1] starts at steps[i]
};

export default function WaterLevel({ label, level, lowest, steps, levels }: Props) {
  const { t } = useWords();
  const lines = steps.map((_, i) => FIRST_STEP + i * STEP);
  const water = heightOf(level, [lowest, ...steps], [LOWEST, ...lines]);
  return (
    <div className="river">
      <div className="water" style={at(water)}><strong>{label}</strong></div>
      {lines.map((line, i) => (
        <div key={line} className="line" style={{ ...at(line), color: levels[i + 1].colour }}>
          <strong>{t(levels[i + 1].label)}</strong>
        </div>
      ))}
    </div>
  );
}

const at = (height: number) => ({ "--at": `${height}%` }) as CSSProperties;

/** How high to draw a level, given some levels and how high each of them is drawn. */
function heightOf(level: number, levels: number[], heights: number[]): number {
  if (level <= levels[0]) return heights[0];
  const above = levels.findIndex((next) => next > level);
  if (above === -1) return TOP;
  const way = (level - levels[above - 1]) / (levels[above] - levels[above - 1]);
  return heights[above - 1] + way * (heights[above] - heights[above - 1]);
}

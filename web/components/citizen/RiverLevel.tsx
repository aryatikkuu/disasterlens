"use client";
// How high the river is, as water against the lines where each warning level starts.

import type { CSSProperties } from "react";
import { useWords } from "../../lib/language";
import type { Severity } from "../../lib/types";

// How far up the picture each thing is, in percent. The warning levels are always the same distance apart, so
// every river looks alike and the words never overlap.
const LOWEST = 10, FIRST_STEP = 42, STEP = 22, TOP = 96;

type Props = {
  level: number;
  lowest: number; // the lowest it has been lately
  steps: number[]; // the level where each warning level starts
  levels: Severity[]; // levels[i + 1] starts at steps[i]
};

export default function RiverLevel({ level, lowest, steps, levels }: Props) {
  const { t } = useWords();
  const lines = steps.map((_, i) => FIRST_STEP + i * STEP);
  const water = heightOf(level, [lowest, ...steps], [LOWEST, ...lines]);
  return (
    <div className="river">
      <div className="water" style={at(water)}><strong>{t("Water now")}</strong></div>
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

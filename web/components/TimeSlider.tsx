"use client";
// Drag back through the last 30 days, or press play to watch the rivers change. A replay of a past
// flood has no "now": it starts by itself and is played more slowly.

import { type ReactNode, useEffect, useState } from "react";
import { useWords } from "../lib/language";

type Props = {
  times: number[];
  index: number;
  onChange: (index: number) => void;
  replay?: boolean;
  children?: ReactNode; // more buttons
};

const STEP_MS = 150;
const REPLAY_STEP_MS = 350;

export default function TimeSlider({ times, index, onChange, replay = false, children }: Props) {
  const { t, time } = useWords();
  const [playing, setPlaying] = useState(replay);
  const last = times.length - 1;

  useEffect(() => {
    if (!playing) return;
    if (index >= last) {
      setPlaying(false);
      return;
    }
    const timer = setTimeout(() => onChange(index + 1), replay ? REPLAY_STEP_MS : STEP_MS);
    return () => clearTimeout(timer);
  }, [playing, index, last, onChange, replay]);

  if (times.length === 0) return null;

  const play = () => {
    if (index >= last) onChange(0);
    setPlaying(!playing);
  };

  const isNow = index === last && !replay;
  return (
    <div className="slider">
      <button onClick={play}>{playing ? t("Pause") : t(replay ? "Play" : "Play 30 days")}</button>
      <input
        type="range"
        min={0}
        max={last}
        value={index}
        onChange={(event) => onChange(Number(event.target.value))}
        aria-label={t("Time")}
      />
      <span className="slider-time">{isNow ? t("Now") : time(times[index])}</span>
      {!isNow && !replay && <button onClick={() => onChange(last)}>{t("Back to now")}</button>}
      {children}
    </div>
  );
}

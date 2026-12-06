"use client";
// Drag back through the last 30 days, or press play to watch the rivers change.

import { useEffect, useState } from "react";
import { useWords } from "../lib/language";

type Props = { times: number[]; index: number; onChange: (index: number) => void };

const STEP_MS = 150;

export default function TimeSlider({ times, index, onChange }: Props) {
  const { t, time } = useWords();
  const [playing, setPlaying] = useState(false);
  const last = times.length - 1;

  useEffect(() => {
    if (!playing) return;
    if (index >= last) {
      setPlaying(false);
      return;
    }
    const timer = setTimeout(() => onChange(index + 1), STEP_MS);
    return () => clearTimeout(timer);
  }, [playing, index, last, onChange]);

  if (times.length === 0) return null;

  const play = () => {
    if (index >= last) onChange(0);
    setPlaying(!playing);
  };

  return (
    <div className="slider">
      <button onClick={play}>{playing ? t("Pause") : t("Play 30 days")}</button>
      <input
        type="range"
        min={0}
        max={last}
        value={index}
        onChange={(event) => onChange(Number(event.target.value))}
        aria-label={t("Time")}
      />
      <span className="slider-time">{index === last ? t("Now") : time(times[index])}</span>
      {index !== last && <button onClick={() => onChange(last)}>{t("Back to now")}</button>}
    </div>
  );
}

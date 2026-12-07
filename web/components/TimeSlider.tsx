"use client";
// Drag back through the last 30 days, or press play to watch the rivers change. A replay of a past
// flood has no "now": it starts by itself and is played more slowly.

import { useEffect, useState } from "react";
import { useWords } from "../lib/language";
import type { Timeline } from "../lib/rivers";

const STEP_MS = 150;
const REPLAY_STEP_MS = 350;

export default function TimeSlider({ timeline, replay }: { timeline: Timeline; replay: boolean }) {
  const { t, time } = useWords();
  const [playing, setPlaying] = useState(replay);
  const { times, index, choose, showLatest } = timeline;
  const last = times.length - 1;

  useEffect(() => {
    if (!playing) return;
    if (index >= last) {
      setPlaying(false);
      return;
    }
    const timer = setTimeout(() => choose(index + 1), replay ? REPLAY_STEP_MS : STEP_MS);
    return () => clearTimeout(timer);
  }, [playing, index, last, choose, replay]);

  if (times.length === 0) return null;

  const play = () => {
    if (index >= last) choose(0);
    setPlaying(!playing);
  };

  const isNow = timeline.isLatest && !replay;
  return (
    <>
      <button onClick={play}>{playing ? t("Pause") : t(replay ? "Play" : "Play 30 days")}</button>
      <input
        type="range"
        min={0}
        max={last}
        value={index}
        onChange={(event) => choose(Number(event.target.value))}
        aria-label={t("Time")}
      />
      <strong className="time">{isNow ? t("Now") : time(times[index])}</strong>
      {!isNow && !replay && <button onClick={showLatest}>{t("Back to now")}</button>}
    </>
  );
}

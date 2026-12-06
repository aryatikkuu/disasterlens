"use client";
// The replay of Cyclone Ditwah: what happened and, for the picked place, when the app would have warned it.

import { useWords } from "../../lib/language";
import type { Info, PlaceStatus, Replay } from "../../lib/types";
import GaugeChart from "../GaugeChart";
import { Badge } from "../ui";

const NEAR_KM = 40; // a gauge further away than this says too little about a place

type Props = { replay: Replay; place: PlaceStatus | null; info: Info; sliderTime: number };

export default function ReplayPanel({ replay, place, info, sliderTime }: Props) {
  const { t } = useWords();
  return (
    <div className="stack">
      <h2>{t("Cyclone Ditwah, November 2025")}</h2>
      <ul>{replay.facts.map((fact) => <li key={t(fact)}>{t(fact)}</li>)}</ul>
      {place
        ? <PlaceReplay replay={replay} place={place} info={info} sliderTime={sliderTime} />
        : <p>{t("Tap a place on the map to see when this app would have warned it.")}</p>}
      <p className="muted">
        {t("From the river levels published at the time, with today's warning levels. Rain and official warnings from then are not shown.")}
      </p>
    </div>
  );
}

/** When the river gauge nearest the place reached each level, and what the app would have said. */
function PlaceReplay({ replay, place, info, sliderTime }: Props & { place: PlaceStatus }) {
  const { t, nameOf, time } = useWords();
  const id = place.gauge?.gauge.id;
  const gauge = replay.gauges.find((gauge) => gauge.id === id);
  const points = replay.history.find((history) => history.gauge_id === id)?.points;
  const { levels, headlines } = info.hazard;
  const km = place.gauge_distance_km ?? Infinity;
  if (!gauge || !points || km > NEAR_KM) return <p>{t("There are no river readings from then near this place.")}</p>;

  const reached = replay.reached[gauge.id].flatMap((when, i) => (when ? [{ when, rank: i + 1 }] : []));
  return (
    <section className="stack">
      <h3>{t("What this app would have said in {place}", { place: nameOf(place.place) })}</h3>
      {reached.length === 0 && <p>{t("The river near here stayed at a normal level.")}</p>}
      {reached.map(({ when, rank }) => (
        <p key={rank} className="headline" style={{ borderColor: levels[rank].colour }}>
          {time(when)} <Badge severity={levels[rank]} /> {t(headlines[rank])}
        </p>
      ))}
      <GaugeChart points={points} steps={gauge.steps} levels={levels} marker={sliderTime}
        caption="River level during the cyclone. Touch the line to read it." />
      <p className="muted">{t("{river} at {gauge}", { river: gauge.basin, gauge: gauge.name })}, {t("{km} km", { km })}</p>
    </section>
  );
}

"use client";
// The replay of Cyclone Ditwah: what happened and, for the picked place, when the app would have warned it.

import { useWords } from "../../lib/language";
import type { Info, PlaceStatus, Replay } from "../../lib/types";
import GaugeChart from "../GaugeChart";
import Sign from "../Sign";
import { inColour, Section } from "../ui";

type Props = { replay: Replay; place: PlaceStatus | null; info: Info; time: number; onEnd: () => void };

export default function ReplayPanel({ replay, place, info, time, onEnd }: Props) {
  const { t, nameOf } = useWords();
  return (
    <>
      <Sign title={t("Cyclone Ditwah, November 2025")}>
        <p className="level">{t("This already happened. It is not happening now.")}</p>
        <div className="row"><button onClick={onEnd}>{t("Back to now")}</button></div>
      </Sign>
      <Section title={t("What happened")}>
        <ul className="list steps">{replay.facts.map((fact) => <li key={t(fact)}>{t(fact)}</li>)}</ul>
      </Section>
      {place ? (
        <Section title={t("What this app would have said in {place}", { place: nameOf(place.place) })}>
          <PlaceReplay replay={replay} place={place} info={info} time={time} />
        </Section>
      ) : <p className="section">{t("Tap a place on the map to see when this app would have warned it.")}</p>}
      <p className="muted section">
        {t("From the river levels published at the time, with today's warning levels. Rain and official warnings from then are not shown.")}
      </p>
    </>
  );
}

/** When the river gauge nearest the place reached each level, and what the app would have said. */
function PlaceReplay({ replay, place, info, time }: Omit<Props, "onEnd"> & { place: PlaceStatus }) {
  const words = useWords();
  const { t } = words;
  const id = place.gauge?.gauge.id;
  const gauge = replay.gauges.find((gauge) => gauge.id === id);
  const points = replay.history.find((history) => history.gauge_id === id)?.points;
  const { levels, headlines } = info.hazard;
  if (!gauge || !points) return <p>{t("There are no river readings from then near this place.")}</p>;

  const reached = replay.reached[gauge.id].flatMap((when, i) => (when ? [{ when, level: levels[i + 1] }] : []));
  return (
    <>
      {reached.length === 0 && <p>{t("The river near here stayed at a normal level.")}</p>}
      {reached.map(({ when, level }) => (
        <p key={level.rank} className="said" style={inColour(level.colour)}>
          <strong>{t(headlines[level.rank])}</strong> {t(level.label)}, {words.time(when)}
        </p>
      ))}
      <GaugeChart points={points} steps={gauge.steps} levels={levels} marker={time}
        caption="River level during the cyclone. Touch the line to read it." />
      <p className="muted">
        {t("{river} at {gauge}", { river: gauge.basin, gauge: gauge.name })}, {t("{km} km", { km: place.gauge_distance_km ?? 0 })}
      </p>
    </>
  );
}

"use client";
// What someone must know about their place, the most important first: what the level means, any official
// warning, what to do, the rain and the river.

import { useWords } from "../../lib/language";
import type { GaugeHistory, Info, PlaceStatus, PublicWarning } from "../../lib/types";
import GaugeChart from "../GaugeChart";
import { MAP_ID } from "../MapPanel";
import MetWarningList from "../MetWarningList";
import Sign from "../Sign";
import { Badge, GoTo, RainCredit, Section } from "../ui";
import ListenButton from "./ListenButton";
import { ASK_ID } from "./PlaceMore";
import RainAmount from "./RainAmount";
import RiverLevel from "./RiverLevel";

const MOST_SPOKEN = 1500; // letters the server reads aloud at once

type Props = { status: PlaceStatus; history: GaugeHistory[]; info: Info };

export default function PlaceNow({ status, history, info }: Props) {
  const { language, t, nameOf } = useWords();
  const { place, rain, outlook, met_warnings: met } = status;
  const warnings = status.warnings.filter((item) => item.kind === "warning");
  const answers = status.warnings.filter((item) => item.kind === "answer");
  const placeName = place.near ? t("Near {place}", { place: nameOf(place) }) : nameOf(place);
  const heavyRainWarning = met.some((warning) => info.hazard.met_events.includes(warning.event))
    && t("An official heavy rain warning is in force here, so it may rain more than this.");
  const spoken = [
    `${placeName}. ${t(status.headline)}.`,
    ...status.advice.map((step) => t(step)),
    rain && t("Rain: {day} mm in the next day, {days} mm in the next 3 days.", {
      day: Math.round(rain.next_24h_mm), days: Math.round(rain.next_72h_mm),
    }),
    rain && heavyRainWarning,
    outlook && `${t("Next 24 hours")}: ${t(outlook.text)}`,
    ...met.map((warning) => warning.headline[language]),
    ...status.warnings.map((warning) => warning.text[language] || warning.text.en),
  ].filter(Boolean).join("\n").slice(0, MOST_SPOKEN);

  return (
    <>
      <Sign colour={status.severity.colour} title={t(status.headline)} above={
        <><strong>{placeName}</strong> {place.district && t("{district} District", { district: place.district })}</>
      }>
        {status.severity.rank >= 0 && <p className="level">{t(status.severity.label)}</p>}
        <div className="row">
          <ListenButton key={spoken} text={spoken} />
          <GoTo id={ASK_ID}>{t("Ask a question")}</GoTo>
          <GoTo id={MAP_ID} className="on-phones">{t("See the map")}</GoTo>
        </div>
      </Sign>

      <ApprovedList title={t("Official warning")} items={warnings} />
      <Section title={t("What to do")}>
        <ul className="list steps">{status.advice.map((step) => <li key={step}>{t(step)}</li>)}</ul>
      </Section>
      <ApprovedList title={t("Answers from officials")} items={answers} />
      {met.length > 0 && <Section title={t("Weather warnings now")}><MetWarningList warnings={met} /></Section>}

      {rain && (
        <Section title={t("Rain")}>
          <RainAmount rain={rain} />
          {heavyRainWarning && <p><strong>{heavyRainWarning}</strong></p>}
          <RainCredit />
        </Section>
      )}

      <River status={status} history={history} info={info} />
    </>
  );
}

/** The river near here: how high it is, which way it is going, and whether it may rise. */
function River({ status, history, info }: Props) {
  const { t, time } = useWords();
  const { gauge: reading, outlook } = status;
  if (!reading) return null;
  const { gauge, level } = reading;
  const points = history.find((item) => item.gauge_id === gauge.id)?.points ?? [];
  const { levels } = info.hazard;
  return (
    <Section title={t("{river} at {gauge}", { river: gauge.basin, gauge: gauge.name })}>
      {gauge.steps && reading.severity.rank >= 0 && (
        <RiverLevel level={level} lowest={Math.min(level, ...points.map(([, past]) => past))} steps={gauge.steps} levels={levels} />
      )}
      {outlook && (
        <>
          <p><Badge severity={outlook.chance} /> <strong>{t(outlook.text)}</strong></p>
          <p className="muted">
            {t("A computer estimate from how high the river is now and the rain forecast there ({mm} mm). It is not an official warning.", {
              mm: Math.round(outlook.rain_mm),
            })}
          </p>
        </>
      )}
      <details>
        <summary>{t("The last 30 days")}</summary>
        <p>
          {t("River gauge at {gauge}, {km} km away: level {level} at {time}, {trend}.", {
            gauge: gauge.name, km: status.gauge_distance_km ?? 0, level, time: time(reading.time), trend: reading.trend,
          })}
        </p>
        <GaugeChart points={points} steps={gauge.steps} levels={levels} />
      </details>
    </Section>
  );
}

/** The warnings or answers that an officer approved. */
function ApprovedList({ title, items }: { title: string; items: PublicWarning[] }) {
  const { language, t, time } = useWords();
  if (items.length === 0) return null;
  return (
    <Section title={title}>
      {items.map((item) => (
        <blockquote key={item.id}>
          <h3>{item.text[language] || item.text.en}</h3>
          <small>{t("From the DMC, {time}", { time: time(item.approved_at ?? 0) })}</small>
        </blockquote>
      ))}
    </Section>
  );
}

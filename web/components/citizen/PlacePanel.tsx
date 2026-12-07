"use client";
// The place the person picked, simplest first: what the level means, the rain, what to do, why,
// any official warning and nearby help. The numbers and the river chart sit in "details".

import { formatTrend } from "../../lib/format";
import { useWords } from "../../lib/language";
import type { GaugeHistory, HelpPlace, Info, PlaceStatus, PublicWarning, Text } from "../../lib/types";
import GaugeChart from "../GaugeChart";
import MetWarningList from "../MetWarningList";
import ListenButton from "./ListenButton";
import { Badge, Headline, RainCredit } from "../ui";

const MOST_SPOKEN = 1500; // letters the server reads aloud at once

type Props = {
  status: PlaceStatus;
  help: HelpPlace[] | null; // null while still loading
  history: GaugeHistory[];
  info: Info | null;
  sliderTime: number;
};

export default function PlacePanel({ status, help, history, info, sliderTime }: Props) {
  const { language, t, nameOf, time } = useWords();
  const { place, gauge, rain, outlook } = status;
  const warnings = status.warnings.filter((item) => item.kind === "warning");
  const answers = status.warnings.filter((item) => item.kind === "answer");
  const placeName = place.near ? t("Near {place}", { place: nameOf(place) }) : nameOf(place);
  const heavyRainWarning = status.met_warnings.some((warning) => info?.hazard.met_events.includes(warning.event));
  const rainWords = rain && [
    t("Rain: {day} mm in the next day, {days} mm in the next 3 days.", {
      day: Math.round(rain.next_24h_mm), days: Math.round(rain.next_72h_mm),
    }),
    ...(heavyRainWarning ? [t("An official heavy rain warning is in force here, so it may rain more than this.")] : []),
  ].join(" ");
  const spoken = [
    `${placeName}. ${t(status.headline)}.`,
    ...status.advice.map((step) => t(step)),
    ...(rainWords ? [rainWords] : []),
    ...(outlook ? [`${t("Next 24 hours")}: ${t(outlook.text)}`] : []),
    ...status.met_warnings.map((warning) => warning.headline[language]),
    ...status.warnings.map((warning) => warning.text[language] || warning.text.en),
  ].join("\n").slice(0, MOST_SPOKEN);
  const gaugeHistory = gauge && history.find((h) => h.gauge_id === gauge.gauge.id);

  return (
    <div className="stack">
      <div>
        <h2>{placeName}</h2>
        {place.district && <p className="muted">{t("{district} District", { district: place.district })}</p>}
      </div>

      <Headline severity={status.severity}>{t(status.headline)}</Headline>
      {rainWords && <p className="rain">🌧️ {rainWords}</p>}
      <ListenButton key={spoken} text={spoken} />

      <section>
        <h3>{t("What to do")}</h3>
        <ul>{status.advice.map((step) => <li key={step}>{t(step)}</li>)}</ul>
      </section>

      {outlook && (
        <section>
          <h3>{t("Next 24 hours")}</h3>
          <p><Badge severity={outlook.chance} /> {t(outlook.text)}</p>
          <p className="muted">
            {t("A computer estimate from how high the river is now and the rain forecast there ({mm} mm). It is not an official warning.", {
              mm: Math.round(outlook.rain_mm),
            })}
          </p>
        </section>
      )}

      <section>
        <h3>{t("Why")}</h3>
        <ul>{status.reasons.map((reason) => <li key={t(reason)}>{t(reason)}</li>)}</ul>
      </section>

      {warnings.length + status.met_warnings.length === 0 ? (
        <p className="muted">
          {t(status.met_checked ? "No official warning here right now." : "Official weather warnings can't be checked right now.")}
        </p>
      ) : (
        <section>
          <h3>{t("Official warning")}</h3>
          <MetWarningList warnings={status.met_warnings} />
          {warnings.map((warning) => <Approved key={warning.id} item={warning} />)}
        </section>
      )}

      {answers.length > 0 && (
        <section>
          <h3>{t("Answers from officials")}</h3>
          {answers.map((answer) => <Approved key={answer.id} item={answer} />)}
        </section>
      )}

      <section>
        <h3>{t("Help nearby")}</h3>
        {help === null && <p className="muted">{t("Finding hospitals and police nearby…")}</p>}
        {help?.length === 0 && <p className="muted">{t("Could not find them now. Use the emergency numbers below.")}</p>}
        <ul>
          {help?.map((place) => (
            <li key={`${place.name}-${place.lat}`}>
              {t(place.kind)}: {t(place.name as Text)}, {t("{km} km", { km: place.distance_km })}
              {place.phone && <> · <a href={`tel:${place.phone}`}>{place.phone}</a></>}
            </li>
          ))}
        </ul>
      </section>

      <details>
        <summary>{t("River and rain details")}</summary>
        {gauge && (
          <>
            <p>
              {t("River gauge at {gauge}, {km} km away: level {level} at {time}, {trend}.", {
                gauge: gauge.gauge.name, km: status.gauge_distance_km ?? 0, level: gauge.level,
                time: time(gauge.time), trend: formatTrend(gauge.rise_per_hour),
              })}
            </p>
            {gaugeHistory && info && (
              <GaugeChart points={gaugeHistory.points} steps={gauge.gauge.steps} levels={info.hazard.levels} marker={sliderTime} />
            )}
          </>
        )}
        {rain && <RainCredit />}
      </details>
    </div>
  );
}

/** A warning or answer that an officer approved. */
function Approved({ item }: { item: PublicWarning }) {
  const { language, t, time } = useWords();
  return (
    <blockquote className={item.kind}>
      <p>{item.text[language] || item.text.en}</p>
      <small className="muted">{t("From the DMC, {time}", { time: time(item.approved_at ?? 0) })}</small>
    </blockquote>
  );
}

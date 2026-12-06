"use client";
// The place the person picked, simplest first: what the level means, what to do, why,
// any official warning and nearby help. The numbers and the river chart sit in "details".

import { formatTime, formatTrend } from "../../lib/format";
import type { GaugeHistory, HelpPlace, Info, Language, PlaceStatus } from "../../lib/types";
import GaugeChart from "../GaugeChart";
import MetWarningList from "../MetWarningList";
import { Badge } from "../ui";

type Props = {
  status: PlaceStatus;
  help: HelpPlace[] | null; // null while still loading
  history: GaugeHistory[];
  info: Info | null;
  language: Language;
  sliderTime: number;
};

export default function PlacePanel({ status, help, history, info, language, sliderTime }: Props) {
  const { place, gauge, rain } = status;
  const gaugeHistory = gauge && history.find((h) => h.gauge_id === gauge.gauge.id);

  return (
    <div className="stack">
      <div>
        <h2>{place.name}</h2>
        {place.district && <p className="muted">{place.district} District</p>}
      </div>

      <p className="headline" style={{ borderColor: status.severity.colour }}>
        <Badge severity={status.severity} /> {status.headline}
      </p>

      <section>
        <h3>What to do</h3>
        <ul>{status.advice.map((step) => <li key={step}>{step}</li>)}</ul>
      </section>

      <section>
        <h3>Why</h3>
        <ul>{status.reasons.map((reason) => <li key={reason}>{reason}</li>)}</ul>
      </section>

      {status.warnings.length + status.met_warnings.length === 0 ? (
        <p className="muted">
          {status.met_checked ? "No official warning here right now." : "Official weather warnings can't be checked right now."}
        </p>
      ) : (
        <section>
          <h3>Official warning</h3>
          <MetWarningList warnings={status.met_warnings} language={language} />
          {status.warnings.map((warning) => (
            <blockquote key={warning.id}>
              <p>{warning.text[language] || warning.text.en}</p>
              <small className="muted">
                From the DMC, {warning.approved_at && formatTime(warning.approved_at)}
              </small>
            </blockquote>
          ))}
        </section>
      )}

      <section>
        <h3>Help nearby</h3>
        {help === null && <p className="muted">Finding hospitals and police nearby…</p>}
        {help?.length === 0 && <p className="muted">Could not find them now. Use the emergency numbers below.</p>}
        <ul>
          {help?.map((place) => (
            <li key={`${place.name}-${place.lat}`}>
              {place.kind}: {place.name}, {place.distance_km} km
              {place.phone && <> · <a href={`tel:${place.phone}`}>{place.phone}</a></>}
            </li>
          ))}
        </ul>
      </section>

      <details>
        <summary>River and rain details</summary>
        {gauge && (
          <>
            <p>
              River gauge at {gauge.gauge.name}, {status.gauge_distance_km} km away: level {gauge.level} at{" "}
              {formatTime(gauge.time)}, {formatTrend(gauge.rise_per_hour)}.
            </p>
            {gaugeHistory && info && (
              <GaugeChart points={gaugeHistory.points} steps={gauge.gauge.steps} levels={info.hazard.levels} marker={sliderTime} />
            )}
          </>
        )}
        {rain && (
          <p>
            Rain: {rain.next_24h_mm} mm in the next day, {rain.next_72h_mm} mm in the next 3 days, added up from{" "}
            <a href="https://www.met.no/en">MET Norway</a>&apos;s forecast (
            <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>).
          </p>
        )}
      </details>
    </div>
  );
}

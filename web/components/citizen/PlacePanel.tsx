"use client";
// The status of the place the person picked: level, reasons, warnings, the river chart and help.

import { formatTime, formatTrend } from "../../lib/format";
import type { GaugeHistory, HelpPlace, Info, Language, PlaceStatus } from "../../lib/types";
import GaugeChart from "../GaugeChart";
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
        <Badge severity={status.severity} />
      </div>

      <ul>{status.reasons.map((reason) => <li key={reason}>{reason}</li>)}</ul>
      <p className="advice">{status.advice}</p>

      <section>
        <h3>Official warnings</h3>
        {status.warnings.length === 0 && <p className="muted">No official warning for this area right now.</p>}
        {status.warnings.map((warning) => (
          <blockquote key={warning.id}>
            <p>{warning.text[language] || warning.text.en}</p>
            <small className="muted">
              Approved by {warning.approved_by} at {warning.approved_at && formatTime(warning.approved_at)}
            </small>
          </blockquote>
        ))}
      </section>

      {gauge && (
        <section>
          <h3>{gauge.gauge.name} river gauge, {status.gauge_distance_km} km away</h3>
          <p className="muted">
            Level {gauge.level} at {formatTime(gauge.time)}, {formatTrend(gauge.rise_per_hour)}.
          </p>
          {gaugeHistory && info && (
            <GaugeChart points={gaugeHistory.points} steps={gauge.gauge.steps} levels={info.hazard.levels} marker={sliderTime} />
          )}
        </section>
      )}

      {rain && (
        <section>
          <h3>Rain forecast</h3>
          <p>
            {rain.next_24h_mm} mm in the next 24 hours, {rain.next_72h_mm} mm in 3 days. <Badge severity={rain.severity} />
          </p>
        </section>
      )}

      <section>
        <h3>Nearest help</h3>
        {help === null && <p className="muted">Finding hospitals and police nearby…</p>}
        {help?.length === 0 && <p className="muted">Could not load nearby places. Use the emergency numbers below.</p>}
        <ul>
          {help?.map((place) => (
            <li key={`${place.name}-${place.lat}`}>
              {place.kind}: {place.name}, {place.distance_km} km
              {place.phone && <> · <a href={`tel:${place.phone}`}>{place.phone}</a></>}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

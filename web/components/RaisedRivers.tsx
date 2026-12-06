"use client";
// The rivers that are high right now, worst first. Shown to citizens and officers. With no
// readings yet (a new install loads them in a few minutes) it says so, instead of "all normal".

import { formatTrend } from "../lib/format";
import { useWords } from "../lib/language";
import type { GaugeStatus, Text } from "../lib/types";
import { Badge } from "./ui";

export default function RaisedRivers({ gauges, loaded }: { gauges: GaugeStatus[]; loaded: boolean }) {
  const { t, time } = useWords();
  const raised = gauges.filter((status) => status.severity.rank > 0).sort((a, b) => b.severity.rank - a.severity.rank);
  const silent = gauges.filter((status) => !status.fresh).map((status) => t(status.gauge.name as Text));
  const latest = Math.max(0, ...gauges.map((status) => status.time));
  return (
    <section>
      <h3>{t("Rivers that are high now")}</h3>
      {loaded && gauges.length === 0 && (
        <p className="muted">{t("No river readings yet, so river levels can't be shown. Check again in a few minutes.")}</p>
      )}
      {gauges.length > 0 && raised.length === 0 && (
        <p className="muted">
          {t("None of the rivers we can check were high at the latest readings ({time}).", { time: time(latest) })}
        </p>
      )}
      <ul>
        {raised.map((status) => (
          <li key={status.gauge.id}>
            <Badge severity={status.severity} />{" "}
            {t("{river} at {gauge}", { river: status.gauge.basin, gauge: status.gauge.name })}
            {status.gauge.district && ` (${t(status.gauge.district as Text)})`}, {t(formatTrend(status.rise_per_hour))}{" "}
            <span className="muted">· {t("level {level} at {time}", { level: status.level, time: time(status.time) })}</span>
          </li>
        ))}
      </ul>
      {silent.length > 0 && (
        <p className="muted">{t("No readings in the last 6 hours from: {names}.", { names: silent.join(", ") })}</p>
      )}
    </section>
  );
}

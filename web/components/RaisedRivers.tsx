"use client";
// The rivers that are high right now, worst first. Shown to citizens and officers. With no
// readings yet (a new install loads them in a few minutes) it says so, instead of "all normal".

import { useWords } from "../lib/language";
import { highNow, type Rivers } from "../lib/rivers";
import type { Text } from "../lib/types";
import { Badge, Section } from "./ui";

export default function RaisedRivers({ rivers: { gauges, loaded } }: { rivers: Rivers }) {
  const { t, time } = useWords();
  const high = highNow(gauges);
  const silent = gauges.filter((status) => !status.fresh).map((status) => t(status.gauge.name as Text));
  const latest = Math.max(0, ...gauges.map((status) => status.time));
  return (
    <Section title={t("Rivers that are high now")}>
      {loaded && gauges.length === 0 && (
        <p>{t("No river readings yet, so river levels can't be shown. Check again in a few minutes.")}</p>
      )}
      {gauges.length > 0 && high.length === 0 && (
        <p>{t("None of the rivers we can check were high at the latest readings ({time}).", { time: time(latest) })}</p>
      )}
      <ul className="list">
        {high.map(({ gauge, severity, trend, level, time: read }) => (
          <li key={gauge.id}>
            <Badge severity={severity} /> <strong>{t("{river} at {gauge}", { river: gauge.basin, gauge: gauge.name })}</strong>
            <p className="muted">
              {gauge.district && `${t(gauge.district as Text)}, `}{t(trend)}, {t("level {level} at {time}", { level, time: time(read) })}
            </p>
          </li>
        ))}
      </ul>
      {silent.length > 0 && (
        <p className="muted">{t("No readings in the last 6 hours from: {names}.", { names: silent.join(", ") })}</p>
      )}
    </Section>
  );
}

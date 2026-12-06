"use client";
// The rivers that are high right now, worst first. Shown to citizens and officers. With no
// readings yet (a new install loads them in a few minutes) it says so, instead of "all normal".

import { formatTime, formatTrend } from "../lib/format";
import type { GaugeStatus } from "../lib/types";
import { Badge } from "./ui";

export default function RaisedRivers({ gauges, loaded }: { gauges: GaugeStatus[]; loaded: boolean }) {
  const raised = gauges.filter((status) => status.severity.rank > 0).sort((a, b) => b.severity.rank - a.severity.rank);
  const latest = Math.max(0, ...gauges.map((status) => status.time));
  return (
    <section>
      <h3>Rivers that are high now</h3>
      {loaded && gauges.length === 0 && (
        <p className="muted">No river readings yet, so river levels can&apos;t be shown. Check again in a few minutes.</p>
      )}
      {gauges.length > 0 && raised.length === 0 && (
        <p className="muted">None. All rivers were at a normal level at the latest readings ({formatTime(latest)}).</p>
      )}
      <ul>
        {raised.map((status) => (
          <li key={status.gauge.id}>
            <Badge severity={status.severity} /> {status.gauge.basin} at {status.gauge.name}
            {status.gauge.district && ` (${status.gauge.district})`}, {formatTrend(status.rise_per_hour)}{" "}
            <span className="muted">· level {status.level} at {formatTime(status.time)}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}

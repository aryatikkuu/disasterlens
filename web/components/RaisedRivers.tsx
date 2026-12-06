"use client";
// The rivers that are high right now, worst first. Shown to citizens and officers.

import { formatTime, formatTrend } from "../lib/format";
import type { GaugeStatus } from "../lib/types";
import { Badge } from "./ui";

export default function RaisedRivers({ gauges }: { gauges: GaugeStatus[] }) {
  const raised = gauges.filter((status) => status.severity.rank > 0).sort((a, b) => b.severity.rank - a.severity.rank);
  return (
    <section>
      <h3>Rivers that are high now</h3>
      {raised.length === 0 && <p className="muted">None. All rivers are at a normal level.</p>}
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

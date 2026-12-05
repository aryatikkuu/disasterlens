"use client";
// Every AI answer from the last 3 days, with what it was based on.

import { api } from "../../lib/api";
import { formatTime } from "../../lib/format";
import { useLoad } from "../../lib/hooks";
import { Status } from "../ui";

export default function AuditList() {
  const audit = useLoad(api.officer.audit);
  return (
    <div className="stack">
      <Status busy={audit.busy} error={audit.error} />
      {audit.result?.length === 0 && <p className="muted">No AI answers yet.</p>}
      {audit.result?.map((entry) => (
        <details key={entry.id} className="card">
          <summary>
            {formatTime(entry.time)} · {entry.kind} · based on {entry.source}
          </summary>
          <p className="muted">Model: {entry.model}</p>
          <h3>Asked</h3>
          <pre>{entry.prompt}</pre>
          <h3>Answered</h3>
          <pre>{entry.output}</pre>
        </details>
      ))}
    </div>
  );
}

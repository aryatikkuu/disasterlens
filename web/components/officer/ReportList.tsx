"use client";
// Citizen reports, SOS calls first, with what the AI saw in each photo.

import { api } from "../../lib/api";
import { formatTime } from "../../lib/format";
import { useAction } from "../../lib/hooks";
import type { Report } from "../../lib/types";
import { Status } from "../ui";

export default function ReportList({ reports, onSeen }: { reports: Report[]; onSeen: () => void }) {
  const markSeen = useAction(async (id: string) => {
    await api.officer.markSeen(id);
    onSeen();
  });
  if (reports.length === 0) return <p className="muted">No reports in the last 48 hours.</p>;
  return (
    <div className="stack">
      <Status busy={false} error={markSeen.error} />
      {reports.map((report) => (
        <div key={report.id} className="card stack">
          <p>
            {report.sos && <span className="badge sos">SOS{report.people ? `: ${report.people} people` : ""}</span>}{" "}
            <span className="muted">{formatTime(report.time)} · </span>
            <a href={`https://www.google.com/maps?q=${report.lat},${report.lon}`} target="_blank" rel="noreferrer">Open location</a>
          </p>
          {report.text && <p>{report.text}</p>}
          {report.photo && <img src={report.photo} alt="Citizen photo" className="thumb" />}
          {report.check && (
            <p className="muted">
              AI estimate, please verify: {report.check.summary} Water depth: {report.check.water_depth}.
              {report.check.people_in_danger && " People may be in danger."}
            </p>
          )}
          {report.seen_at
            ? <p className="muted">Seen at {formatTime(report.seen_at)}. The sender has been told.</p>
            : <button disabled={markSeen.busy} onClick={() => markSeen.run(report.id)}>Tell the sender it has been seen</button>}
        </div>
      ))}
    </div>
  );
}

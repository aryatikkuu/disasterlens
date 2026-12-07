"use client";
// Draft warnings with Gemini, check and edit them (and answers to people's questions), then approve. Nothing
// reaches citizens before approval.

import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { formatTime } from "../../lib/format";
import { useAction, useLoad } from "../../lib/hooks";
import { LANGUAGES } from "../../lib/language";
import type { Language, PublicWarning, Severity } from "../../lib/types";
import { Status } from "../ui";

const REPORT_KINDS = { river: "River and flood", situation: "Situation", weather: "Weather", landslide: "Landslide" };

export default function DraftDesk({ levels }: { levels: Severity[] }) {
  const [kind, setKind] = useState("river");
  const [note, setNote] = useState("");
  const reports = useAction(api.officer.dmc);
  const warnings = useLoad(api.officer.warnings);
  const draft = useAction(async (source: "gauges" | "outlook" | "report", reportUrl?: string) => {
    await api.officer.draft({ source, report_url: reportUrl, note });
    await warnings.reload();
  });
  const loadReports = reports.run;

  useEffect(() => {
    loadReports(kind);
  }, [kind, loadReports]);

  return (
    <div className="stack">
      <h3>1. Draft</h3>
      <textarea value={note} onChange={(event) => setNote(event.target.value)} rows={2}
        placeholder="Optional note for the draft, e.g. 'Focus on Kalutara; schools are open as shelters'" />
      <button disabled={draft.busy} onClick={() => draft.run("gauges")}>Draft from the live river gauges</button>
      <button disabled={draft.busy} onClick={() => draft.run("outlook")}>Draft an early notice for rivers that may rise</button>
      <div className="row">
        <span>or from a DMC report:</span>
        <select value={kind} onChange={(event) => setKind(event.target.value)}>
          {Object.entries(REPORT_KINDS).map(([key, name]) => <option key={key} value={key}>{name}</option>)}
        </select>
      </div>
      <Status busy={reports.busy} error={reports.error} />
      <ul className="list sides">
        {reports.result?.slice(0, 5).map((report) => (
          <li key={report.url}>
            <a href={report.url} target="_blank" rel="noreferrer">{report.title}, {report.published}</a>
            <button disabled={draft.busy} onClick={() => draft.run("report", report.url)}>Draft from this</button>
          </li>
        ))}
      </ul>
      <Status busy={draft.busy} error={draft.error} />

      <h3>2. Check, edit and approve</h3>
      <Status busy={warnings.busy} error={warnings.error} />
      {warnings.result?.length === 0 && <p className="muted">No drafts yet.</p>}
      {warnings.result?.map((warning) => (
        <WarningEditor key={warning.id} warning={warning} levels={levels} onApproved={warnings.reload} />
      ))}
    </div>
  );
}

/** One warning: editable while a draft, read-only once published. */
function WarningEditor({ warning, levels, onApproved }: {
  warning: PublicWarning;
  levels: Severity[];
  onApproved: () => void;
}) {
  const [text, setText] = useState(warning.text);
  const [districts, setDistricts] = useState(warning.text.districts.join(", "));
  const [officer, setOfficer] = useState(() => localStorage.getItem("disasterlens-officer") ?? "");
  const approve = useAction(async () => {
    localStorage.setItem("disasterlens-officer", officer);
    const districtList = districts.split(",").map((name) => name.trim()).filter(Boolean);
    await api.officer.approve(warning.id, { officer, text: { ...text, districts: districtList } });
    onApproved();
  });
  const published = warning.status === "published";

  return (
    <div className="card stack">
      <p className="muted">
        {published ? `Published by ${warning.approved_by} at ${formatTime(warning.approved_at ?? 0)}` : `Draft ${warning.kind}`} · from{" "}
        {warning.source.startsWith("http") ? <a href={warning.source} target="_blank" rel="noreferrer">DMC report</a> : warning.source}
      </p>
      {!published && <NumberCheck unknown={warning.unknown_numbers} />}
      <label className="row">
        Level
        <select disabled={published} value={text.level} onChange={(event) => setText({ ...text, level: event.target.value })}>
          {levels.map((level) => <option key={level.key} value={level.key}>{level.label}</option>)}
        </select>
      </label>
      <label>
        Districts (empty means island-wide)
        <input disabled={published} value={districts} onChange={(event) => setDistricts(event.target.value)} />
      </label>
      {(Object.keys(LANGUAGES) as Language[]).map((language) => (
        <label key={language}>
          {LANGUAGES[language]}
          <textarea disabled={published} rows={3} value={text[language]}
            onChange={(event) => setText({ ...text, [language]: event.target.value })} />
          {language !== "en" && (
            <small className="muted">The AI's draft read back in English: {warning.text[`${language}_back`]}</small>
          )}
        </label>
      ))}
      {!published && (
        <div className="row">
          <input value={officer} onChange={(event) => setOfficer(event.target.value)} placeholder="Your name" />
          <button disabled={officer.trim().length < 2 || approve.busy} onClick={() => approve.run()}>Approve and publish</button>
        </div>
      )}
      <Status busy={approve.busy} error={approve.error} />
    </div>
  );
}

/** What the app's own check of the draft's numbers found. */
function NumberCheck({ unknown }: { unknown: string[] | null }) {
  if (unknown === null) return <p className="error">The app could not check the numbers. Compare them with the source.</p>;
  if (unknown.length > 0) return <p className="error">Check these numbers, as they are not in the source: {unknown.join(", ")}</p>;
  return <p className="muted">✓ Every number in the draft is in the source.</p>;
}

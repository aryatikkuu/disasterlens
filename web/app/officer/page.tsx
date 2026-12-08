"use client";
// The DMC officer console: the situation, AI drafts to approve, what people ask, their reports, and the AI log.

import { useCallback, useEffect, useState } from "react";
import FloodAreas from "../../components/FloodAreas";
import MapPanel, { type MapName } from "../../components/MapPanel";
import AuditList from "../../components/officer/AuditList";
import DraftDesk from "../../components/officer/DraftDesk";
import ReportList from "../../components/officer/ReportList";
import TopicList from "../../components/officer/TopicList";
import RaisedRivers from "../../components/RaisedRivers";
import RisingRivers from "../../components/RisingRivers";
import { Hotlines, Section, Status, Tabs, TopBar } from "../../components/ui";
import Warnings from "../../components/Warnings";
import { api, setOfficerKey } from "../../lib/api";
import { formatTime } from "../../lib/format";
import { useLoad } from "../../lib/hooks";
import type { MapLayer } from "../../lib/map";
import { useMetWarnings } from "../../lib/met";
import { useOfficialWarnings } from "../../lib/official";
import { useRivers, useTimeline } from "../../lib/rivers";
import type { Report } from "../../lib/types";

const TABS = { situation: "Situation", drafts: "Warnings", topics: "Questions", reports: "Citizen reports", audit: "AI log" };
const KEY = "disasterlens-officer-key";
const REPORT_COLOUR = "#6a1b9a";
const SOS_COLOUR = "#b71c1c";

export default function OfficerPage() {
  const [session, setSession] = useState(0); // bumped when the key changes, to reload everything
  const reload = useCallback(() => setSession((n) => n + 1), []);
  return (
    <div className="app">
      <TopBar>
        <span>Officer console</span>
        <KeyBar onSaved={reload} />
      </TopBar>
      <Console key={session} />
    </div>
  );
}

/** The shared officer key, kept for this browser tab only. */
function KeyBar({ onSaved }: { onSaved: () => void }) {
  const [key, setKey] = useState("");

  useEffect(() => {
    const saved = sessionStorage.getItem(KEY);
    if (saved) {
      setKey(saved);
      setOfficerKey(saved);
      onSaved();
    }
  }, [onSaved]);

  const save = () => {
    sessionStorage.setItem(KEY, key);
    setOfficerKey(key);
    onSaved();
  };

  return (
    <form className="row" onSubmit={(event) => { event.preventDefault(); save(); }}>
      <input type="password" value={key} onChange={(event) => setKey(event.target.value)} placeholder="Officer key" />
      <button>Use key</button>
    </form>
  );
}

function Console() {
  const info = useLoad(api.info).result;
  const rivers = useRivers();
  const loaded = useLoad(api.officer.reports);
  const reports = loaded.result ?? [];
  const timeline = useTimeline(rivers.history);
  const met = useMetWarnings(timeline.isLatest ? null : timeline.time);
  const board = useOfficialWarnings();
  const [tab, setTab] = useState<keyof typeof TABS>("situation");
  const [map, showMap] = useState<MapName>("river");

  return (
    <>
      <main className="split">
        <div className="now stack padded">
          <Tabs tabs={TABS} active={tab} onChange={setTab} />
          <Status error={rivers.error} />
          {tab === "situation" && (
            <div>
              <Warnings warnings={board?.warnings ?? []} met={met.now} board={board} info={info} forOfficers />
              <RaisedRivers rivers={rivers} />
              <FloodAreas outlook={rivers.outlook} />
              <RisingRivers outlook={rivers.outlook} />
              <Section title="Citizen reports">
                <p>
                  Last 48 hours: {reports.filter((report) => report.sos).length} SOS calls, {reports.length} citizen reports in all.
                </p>
              </Section>
            </div>
          )}
          {tab === "drafts" && info && <DraftDesk levels={info.hazard.levels} />}
          {tab === "topics" && <TopicList onDrafted={() => setTab("drafts")} />}
          {tab === "reports" && (
            <>
              <button onClick={() => loaded.reload()}>Refresh</button>
              <Status busy={loaded.busy} error={loaded.error} />
              <ReportList reports={reports} onSeen={loaded.reload} />
            </>
          )}
          {tab === "audit" && <AuditList />}
        </div>
        <MapPanel info={info} rivers={rivers} timeline={timeline} met={met.shown} board={timeline.isLatest ? board : null}
          outlook={timeline.isLatest ? rivers.outlook : null} wanted={map} onWant={showMap} extra={reportLayer(reports, () => setTab("reports"))} />
      </main>
      <Hotlines hotlines={info?.hotlines} />
    </>
  );
}

/** Citizen reports on the map; SOS calls bigger and darker. */
function reportLayer(reports: Report[], onClick: () => void): MapLayer {
  return {
    markers: reports.map((report) => ({
      id: `report-${report.id}`,
      lat: report.lat,
      lon: report.lon,
      colour: report.sos ? SOS_COLOUR : REPORT_COLOUR,
      size: report.sos ? 11 : 7,
      label: `${report.sos ? "SOS" : "Report"} at ${formatTime(report.time)}${report.text ? `: ${report.text}` : ""}`,
      onClick,
    })),
    legend: [{ label: "Citizen report", colour: REPORT_COLOUR }, { label: "SOS", colour: SOS_COLOUR }],
  };
}

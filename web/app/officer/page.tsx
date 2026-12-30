"use client";
// The DMC officer console: the situation, AI drafts to approve, what people ask, their reports, and the AI log.

import { useEffect, useState } from "react";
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
import { useAction, useLoad } from "../../lib/hooks";
import type { MapLayer } from "../../lib/map";
import { useMetWarnings } from "../../lib/met";
import { useOfficialWarnings } from "../../lib/official";
import { useRivers, useTimeline } from "../../lib/rivers";
import type { Report } from "../../lib/types";

const TABS = { situation: "Situation", drafts: "Warnings", topics: "Questions", reports: "Citizen reports", audit: "AI log" };
const KEY = "disasterlens-officer-key";
const NEEDED = "Officer key needed."; // what the server says to a wrong key
const CHECK_MS = 30_000; // how often new reports and SOS calls are looked for
const REPORT_COLOUR = "#6a1b9a";
const SOS_COLOUR = "#b71c1c";

export default function OfficerPage() {
  const [key, setKey] = useState("");
  const [tried, setTried] = useState(false); // whether a key was given, so an officer who has just come sees no error
  const signIn = useAction(checkKey);
  const { run, setResult } = signIn;

  useEffect(() => {
    const saved = sessionStorage.getItem(KEY) ?? "";
    setKey(saved);
    setTried(saved !== "");
    run(saved);
  }, [run]);

  const signOut = () => {
    sessionStorage.removeItem(KEY);
    setOfficerKey("");
    setKey("");
    setTried(false);
    setResult(null);
  };

  return (
    <div className="app">
      <TopBar>
        <span>Officer console</span>
        <a href="/">Public site</a>
        {signIn.result && key && <button onClick={signOut}>Sign out</button>}
      </TopBar>
      {signIn.result ? <Console /> : (
        <main className="padded">
          <form className="stack sign-in" onSubmit={(event) => { event.preventDefault(); setTried(true); run(key); }}>
            <h1>Officer sign in</h1>
            <p>This page is for Disaster Management Centre officers. Enter the officer key your administrator gave you.</p>
            <label>
              Officer key
              <input type="password" autoComplete="current-password" value={key} onChange={(event) => setKey(event.target.value)} />
            </label>
            <button className="main" disabled={!key || signIn.busy}>Sign in</button>
            <Status busy={signIn.busy} error={tried ? signIn.error.replace(NEEDED, "That key is not right. Check it and try again.") : ""} />
          </form>
        </main>
      )}
    </div>
  );
}

/** Ask the server whether the shared officer key is right, and keep it for this browser tab only. */
async function checkKey(key: string) {
  setOfficerKey(key);
  await api.officer.reports();
  sessionStorage.setItem(KEY, key);
  return true;
}

function Console() {
  const info = useLoad(api.info).result;
  const rivers = useRivers();
  const loaded = useLoad(api.officer.reports);
  const { reload } = loaded;
  const reports = loaded.result ?? [];
  const timeline = useTimeline(rivers.history);
  const met = useMetWarnings(timeline.isLatest ? null : timeline.time);
  const board = useOfficialWarnings();
  const [tab, setTab] = useState<keyof typeof TABS>("situation");
  const [map, showMap] = useState<MapName>("river");

  useEffect(() => {
    const timer = setInterval(reload, CHECK_MS);
    return () => clearInterval(timer);
  }, [reload]);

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
                <Status error={loaded.error} />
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
              <Status busy={loaded.busy && !loaded.result} error={loaded.error} />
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

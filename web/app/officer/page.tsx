"use client";
// The DMC officer console: the situation, AI drafts to approve, what people ask, their reports, and the AI log.

import dynamic from "next/dynamic";
import { useCallback, useEffect, useState } from "react";
import AuditList from "../../components/officer/AuditList";
import DraftDesk from "../../components/officer/DraftDesk";
import ReportList from "../../components/officer/ReportList";
import TopicList from "../../components/officer/TopicList";
import MetWarningList from "../../components/MetWarningList";
import RaisedRivers from "../../components/RaisedRivers";
import RisingRivers from "../../components/RisingRivers";
import type { MapMarker } from "../../components/RiverMap";
import TimeSlider from "../../components/TimeSlider";
import { Hotlines, Legend, Status, Tabs } from "../../components/ui";
import { api, setOfficerKey } from "../../lib/api";
import { formatTime } from "../../lib/format";
import { useLoad } from "../../lib/hooks";
import { useWords } from "../../lib/language";
import { useFloods } from "../../lib/floods";
import { metOnMap, useMetWarnings } from "../../lib/met";
import { gaugeMarkers, riverLegend, useRivers, useTimes } from "../../lib/rivers";
import type { Report } from "../../lib/types";

const RiverMap = dynamic(() => import("../../components/RiverMap"), { ssr: false });

const TABS = { situation: "Situation", drafts: "Warnings", topics: "Questions", reports: "Citizen reports", audit: "AI log" };
const KEY = "disasterlens-officer-key";
const REPORT_COLOUR = "#6a1b9a";
const SOS_COLOUR = "#b71c1c";

export default function OfficerPage() {
  const [session, setSession] = useState(0); // bumped when the key changes, to reload everything
  const reload = useCallback(() => setSession((n) => n + 1), []);
  return (
    <div className="app">
      <header className="topbar">
        <h1>DisasterLens · Officer console</h1>
        <KeyBar onSaved={reload} />
      </header>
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
  const { t } = useWords();
  const info = useLoad(api.info).result;
  const rivers = useRivers();
  const reports = useLoad(api.officer.reports);
  const [chosen, setChosen] = useState<number | null>(null);
  const [tab, setTab] = useState<keyof typeof TABS>("situation");

  const times = useTimes(rivers.history);
  const last = times.length - 1;
  const index = chosen ?? last;
  const time = times[index] ?? 0;
  const outlook = chosen === null ? rivers.outlook : null;
  const markers = [
    ...gaugeMarkers(rivers, info, time, t, outlook),
    ...reportMarkers(reports.result ?? [], () => setTab("reports")),
  ];
  const floods = useFloods(rivers, time);
  const met = useMetWarnings(chosen === null ? null : time);
  const metMap = metOnMap(met.shown, info, t);

  return (
    <>
      <main className="layout">
        <section className="map-area">
          <RiverMap markers={markers} areas={[...metMap.areas, ...floods.areas]} images={floods.images} />
          <TimeSlider times={times} index={index} onChange={(i) => setChosen(i === last ? null : i)} />
          {info && (
            <Legend items={[
              ...riverLegend(info, t, outlook), ...floods.legend, ...metMap.legend,
              { label: "Citizen report", colour: REPORT_COLOUR }, { label: "SOS", colour: SOS_COLOUR },
            ]} />
          )}
        </section>
        <aside className="panel wide">
          <Tabs tabs={TABS} active={tab} onChange={setTab} />
          <Status busy={false} error={rivers.error} />
          {tab === "situation" && (
            <div className="stack">
              <RaisedRivers gauges={rivers.gauges} loaded={rivers.loaded} />
              <RisingRivers outlook={rivers.outlook} />
              <h3>Weather warnings now</h3>
              {met.now.length === 0 && <p className="muted">The Department of Meteorology has no warnings out.</p>}
              <MetWarningList warnings={met.now} showAreas />
              <p className="muted">
                Last 48 hours: {(reports.result ?? []).filter((report) => report.sos).length} SOS calls,{" "}
                {reports.result?.length ?? 0} citizen reports in all.
              </p>
            </div>
          )}
          {tab === "drafts" && info && <DraftDesk levels={info.hazard.levels} />}
          {tab === "topics" && <TopicList onDrafted={() => setTab("drafts")} />}
          {tab === "reports" && (
            <>
              <button onClick={() => reports.reload()}>Refresh</button>
              <Status busy={reports.busy} error={reports.error} />
              <ReportList reports={reports.result ?? []} onSeen={reports.reload} />
            </>
          )}
          {tab === "audit" && <AuditList />}
        </aside>
      </main>
      <Hotlines hotlines={info?.hotlines} />
    </>
  );
}

/** Citizen reports on the map; SOS calls bigger and darker. */
function reportMarkers(reports: Report[], onClick: () => void): MapMarker[] {
  return reports.map((report) => ({
    id: `report-${report.id}`,
    lat: report.lat,
    lon: report.lon,
    colour: report.sos ? SOS_COLOUR : REPORT_COLOUR,
    size: report.sos ? 11 : 7,
    label: `${report.sos ? "SOS" : "Report"} at ${formatTime(report.time)}${report.text ? `: ${report.text}` : ""}`,
    onClick,
  }));
}

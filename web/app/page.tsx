"use client";
// The citizen app: a map of Sri Lanka's rivers, and everything about the place you pick.

import dynamic from "next/dynamic";
import { useState } from "react";
import AskBox from "../components/citizen/AskBox";
import FamilyPlanForm from "../components/citizen/FamilyPlanForm";
import PlacePanel from "../components/citizen/PlacePanel";
import PlaceSearch from "../components/citizen/PlaceSearch";
import ReportForm from "../components/citizen/ReportForm";
import RumourCheck from "../components/citizen/RumourCheck";
import type { MapMarker } from "../components/RiverMap";
import TimeSlider from "../components/TimeSlider";
import { Badge, Hotlines, Legend, Status, Tabs } from "../components/ui";
import { api } from "../lib/api";
import { formatTrend } from "../lib/format";
import { useAction, useLoad } from "../lib/hooks";
import { gaugeMarkers, useRivers } from "../lib/rivers";
import type { GaugeStatus, HelpPlace, Language, Point } from "../lib/types";

const RiverMap = dynamic(() => import("../components/RiverMap"), { ssr: false });

const TABS = { status: "My area", ask: "Ask", rumour: "Is it true?", report: "Report", plan: "Family plan" };
const LANGUAGES: Record<Language, string> = { en: "English", si: "සිංහල", ta: "தமிழ்" };
const HELP_COLOUR = "#1565c0";

export default function CitizenPage() {
  const info = useLoad(api.info).result;
  const rivers = useRivers();
  const [chosen, setChosen] = useState<number | null>(null); // a slider step, or null for now
  const [language, setLanguage] = useState<Language>("en");
  const [point, setPoint] = useState<Point | null>(null);
  const [tab, setTab] = useState<keyof typeof TABS>("status");
  const place = useAction(api.place);
  const help = useAction(api.help);

  const last = rivers.times.length - 1;
  const index = chosen ?? last;
  const time = rivers.times[index] ?? 0;
  const markers = [...gaugeMarkers(rivers.gauges, rivers.history, info, time), ...helpMarkers(help.result)];

  const pick = (picked: Point) => {
    setPoint(picked);
    setTab("status");
    help.setResult(null);
    place.run(picked);
    help.run(picked);
  };

  return (
    <div className="app">
      <header className="topbar">
        <h1>DisasterLens</h1>
        <PlaceSearch onPick={pick} />
        <select value={language} onChange={(event) => setLanguage(event.target.value as Language)} aria-label="Language">
          {Object.entries(LANGUAGES).map(([code, name]) => <option key={code} value={code}>{name}</option>)}
        </select>
      </header>

      <main className="layout">
        <section className="map-area">
          <RiverMap markers={markers} picked={point} onPick={pick} />
          <TimeSlider times={rivers.times} index={index} onChange={(i) => setChosen(i === last ? null : i)} />
          {info && (
            <Legend items={[...info.hazard.levels, info.hazard.unknown, { label: "Nearby help", colour: HELP_COLOUR }]} />
          )}
        </section>

        <aside className="panel">
          <Status busy={false} error={rivers.error} />
          {!point ? (
            <Overview rivers={rivers.gauges} />
          ) : (
            <>
              <Tabs tabs={TABS} active={tab} onChange={setTab} />
              {tab === "status" && (
                <>
                  <Status busy={place.busy} error={place.error} />
                  {place.result && (
                    <PlacePanel status={place.result} help={help.result} history={rivers.history} info={info} language={language} sliderTime={time} />
                  )}
                </>
              )}
              {tab === "ask" && <AskBox point={point} language={language} />}
              {tab === "rumour" && <RumourCheck point={point} language={language} />}
              {tab === "report" && <ReportForm point={point} />}
              {tab === "plan" && <FamilyPlanForm point={point} language={language} />}
            </>
          )}
        </aside>
      </main>

      <Hotlines hotlines={info?.hotlines} />
    </div>
  );
}

/** Before a place is picked: how to start, and which rivers are above normal now. */
function Overview({ rivers }: { rivers: GaugeStatus[] }) {
  const raised = rivers.filter((status) => status.severity.rank > 0).sort((a, b) => b.severity.rank - a.severity.rank);
  return (
    <div className="stack">
      <p>Tap your area on the map, search for it, or use your location.</p>
      <h3>Rivers above normal now</h3>
      {raised.length === 0 && <p className="muted">None. All river gauges are at normal level.</p>}
      <ul>
        {raised.map((status) => (
          <li key={status.gauge.id}>
            <Badge severity={status.severity} /> {status.gauge.name}, {status.gauge.basin} ({formatTrend(status.rise_per_hour)})
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Hospitals, police and fire stations near the picked place. */
function helpMarkers(places: HelpPlace[] | null): MapMarker[] {
  return (places ?? []).map((help) => ({
    id: `help-${help.name}-${help.lat}`,
    lat: help.lat,
    lon: help.lon,
    colour: HELP_COLOUR,
    size: 6,
    label: `${help.kind}: ${help.name} (${help.distance_km} km)`,
  }));
}

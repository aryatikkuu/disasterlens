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
import MetWarningList from "../components/MetWarningList";
import RaisedRivers from "../components/RaisedRivers";
import type { MapMarker } from "../components/RiverMap";
import TimeSlider from "../components/TimeSlider";
import { Hotlines, Legend, Status, Tabs } from "../components/ui";
import { api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { LANGUAGES } from "../lib/language";
import { MODELLED_FLOOD, PAST_FLOOD, useFloods } from "../lib/floods";
import { metAreas, metLegend } from "../lib/met";
import { gaugeMarkers, useRivers } from "../lib/rivers";
import type { HelpPlace, Language, Point } from "../lib/types";

const RiverMap = dynamic(() => import("../components/RiverMap"), { ssr: false });

const TABS = { status: "My area", ask: "Ask", rumour: "Is it true?", report: "Report", plan: "Family plan" };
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
  const met = useLoad(api.metWarnings).result ?? [];

  const last = rivers.times.length - 1;
  const index = chosen ?? last;
  const time = rivers.times[index] ?? 0;
  const markers = [...gaugeMarkers(rivers.gauges, rivers.history, info, time), ...helpMarkers(help.result)];
  const floods = useFloods(rivers, info, time, point && { point, basin: place.result?.gauge?.gauge.basin });
  const metNow = chosen === null ? met : []; // only warnings in force now are known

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
          <RiverMap markers={markers} areas={[...metAreas(metNow), ...floods.areas]} images={floods.images} picked={point} onPick={pick} />
          <TimeSlider times={rivers.times} index={index} onChange={(i) => setChosen(i === last ? null : i)} />
          {info && (
            <Legend items={[
              ...info.hazard.levels, info.hazard.unknown, PAST_FLOOD, MODELLED_FLOOD, ...metLegend(metNow),
              { label: "Nearby help", colour: HELP_COLOUR },
            ]} />
          )}
        </section>

        <aside className="panel">
          <Status busy={false} error={rivers.error} />
          {!point ? (
            <div className="stack">
              <p>Tap your area on the map, search for it, or use your location.</p>
              {met.length > 0 && (
                <section>
                  <h3>Weather warnings now</h3>
                  <MetWarningList warnings={met} language={language} />
                </section>
              )}
              <RaisedRivers gauges={rivers.gauges} />
            </div>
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

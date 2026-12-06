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
import { Hotlines, Legend, type LegendItem, Status, Tabs } from "../components/ui";
import { api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { LanguageProvider, LANGUAGES, useWords, type Words } from "../lib/language";
import { useFloods } from "../lib/floods";
import { metOnMap, useMetWarnings } from "../lib/met";
import { gaugeMarkers, riverLegend, useRivers } from "../lib/rivers";
import type { HelpPlace, Point, Text } from "../lib/types";

const RiverMap = dynamic(() => import("../components/RiverMap"), { ssr: false });

const TABS = { status: "My area", ask: "Ask", rumour: "Is it true?", report: "Report", plan: "Family plan" } as const;
const HELP_ICONS: Record<string, string> = { Hospital: "🏥", Police: "👮", "Fire station": "🚒" };
const OTHER_HELP = "➕";

export default function CitizenPage() {
  return <LanguageProvider><CitizenApp /></LanguageProvider>;
}

function CitizenApp() {
  const { language, choose, t } = useWords();
  const info = useLoad(api.info).result;
  const rivers = useRivers();
  const [chosen, setChosen] = useState<number | null>(null); // a slider step, or null for now
  const [point, setPoint] = useState<Point | null>(null);
  const [tab, setTab] = useState<keyof typeof TABS>("status");
  const place = useAction(api.place);
  const help = useAction(api.help);

  const last = rivers.times.length - 1;
  const index = chosen ?? last;
  const time = rivers.times[index] ?? 0;
  const markers = [...gaugeMarkers(rivers.gauges, rivers.history, info, time, t), ...helpMarkers(help.result, t)];
  const floods = useFloods(rivers, time, point && { point, basin: place.result?.gauge?.gauge.basin });
  const met = useMetWarnings(chosen === null ? null : time);
  const metMap = metOnMap(met.shown, info, t);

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
        <Tabs tabs={LANGUAGES} active={language} onChange={choose} />
        <PlaceSearch onPick={pick} />
      </header>

      <main className="layout">
        <section className="map-area">
          <RiverMap markers={markers} areas={[...metMap.areas, ...floods.areas]} images={floods.images} picked={point} onPick={pick} />
          <TimeSlider times={rivers.times} index={index} onChange={(i) => setChosen(i === last ? null : i)} />
          {info && (
            <Legend items={[...riverLegend(info, t), ...floods.legend, ...metMap.legend, ...helpLegend(help.result, t)]} />
          )}
        </section>

        <aside className="panel">
          <Status busy={false} error={rivers.error} />
          {!point ? (
            <div className="stack">
              <p>{t("Tap your area on the map, search for it, or use your location.")}</p>
              {met.now.length > 0 && (
                <section>
                  <h3>{t("Weather warnings now")}</h3>
                  <MetWarningList warnings={met.now} />
                </section>
              )}
              <RaisedRivers gauges={rivers.gauges} loaded={rivers.loaded} />
            </div>
          ) : (
            <>
              <Tabs tabs={TABS} active={tab} onChange={setTab} />
              {tab === "status" && (
                <>
                  <Status busy={place.busy} error={place.error} />
                  {place.result && (
                    <PlacePanel status={place.result} help={help.result} history={rivers.history} info={info} sliderTime={time} />
                  )}
                </>
              )}
              {tab === "ask" && <AskBox point={point} />}
              {tab === "rumour" && <RumourCheck point={point} />}
              {tab === "report" && <ReportForm point={point} />}
              {tab === "plan" && <FamilyPlanForm point={point} />}
            </>
          )}
        </aside>
      </main>

      <Hotlines hotlines={info?.hotlines} />
    </div>
  );
}

/** Hospitals, police and fire stations near the picked place, each as its own icon. */
function helpMarkers(places: HelpPlace[] | null, t: Words["t"]): MapMarker[] {
  return (places ?? []).map((help) => ({
    id: `help-${help.name}-${help.lat}`,
    lat: help.lat,
    lon: help.lon,
    colour: "",
    icon: HELP_ICONS[help.kind] ?? OTHER_HELP,
    label: `${t(help.kind)}: ${t(help.name as Text)} (${t("{km} km", { km: help.distance_km })})`,
  }));
}

/** One legend entry for each kind of help on the map. */
function helpLegend(places: HelpPlace[] | null, t: Words["t"]): LegendItem[] {
  const kinds = [...new Set((places ?? []).map((help) => help.kind))];
  return kinds.map((kind) => ({ label: t(kind), icon: HELP_ICONS[kind] ?? OTHER_HELP }));
}

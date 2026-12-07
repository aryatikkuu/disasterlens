"use client";
// The citizen app: a map of Sri Lanka's rivers, and everything about the place you pick.

import dynamic from "next/dynamic";
import { useState } from "react";
import AskBox from "../components/citizen/AskBox";
import FamilyPlanForm from "../components/citizen/FamilyPlanForm";
import PlacePanel from "../components/citizen/PlacePanel";
import PlaceSearch from "../components/citizen/PlaceSearch";
import ReplayPanel from "../components/citizen/ReplayPanel";
import ReportForm from "../components/citizen/ReportForm";
import RumourCheck from "../components/citizen/RumourCheck";
import MetWarningList from "../components/MetWarningList";
import RaisedRivers from "../components/RaisedRivers";
import RisingRivers from "../components/RisingRivers";
import type { MapMarker } from "../components/RiverMap";
import TimeSlider from "../components/TimeSlider";
import { Hotlines, Legend, type LegendItem, RainCredit, Status, Tabs } from "../components/ui";
import { api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { LanguageProvider, LANGUAGES, useWords, type Words } from "../lib/language";
import { useFloods } from "../lib/floods";
import { metOnMap, useMetWarnings } from "../lib/met";
import { rainLegend, rainMarkers } from "../lib/rain";
import { gaugeMarkers, type RiverView, riverLegend, useRivers, useTimes } from "../lib/rivers";
import type { HelpPlace, Point, Text } from "../lib/types";

const RiverMap = dynamic(() => import("../components/RiverMap"), { ssr: false });

const TABS = { status: "My area", ask: "Ask", rumour: "Is it true?", report: "Report", plan: "Family plan" } as const;
const MAPS = { rivers: "River levels", rain: "Rain in the next 24 hours" } as const;
const HELP_ICONS: Record<string, string> = { Hospital: "🏥", Police: "👮", "Fire station": "🚒" };
const OTHER_HELP = "➕";

export default function CitizenPage() {
  return <LanguageProvider><CitizenApp /></LanguageProvider>;
}

function CitizenApp() {
  const words = useWords();
  const { language, choose, t } = words;
  const info = useLoad(api.info).result;
  const rivers = useRivers();
  const replay = useAction(api.replay); // a past flood, while it is being replayed
  const [chosen, setChosen] = useState<number | null>(null); // a slider step, or null for now
  const [point, setPoint] = useState<Point | null>(null);
  const [tab, setTab] = useState<keyof typeof TABS>("status");
  const [map, setMap] = useState<keyof typeof MAPS>("rivers");
  const place = useAction(api.place);
  const help = useAction(api.help);

  const past = replay.result;
  const view: RiverView = past ? { gauges: past.gauges.map((gauge) => ({ gauge })), history: past.history } : rivers;
  const times = useTimes(view.history);
  const last = times.length - 1;
  const index = chosen ?? last;
  const time = times[index] ?? 0;
  const isNow = chosen === null && !past;
  const outlook = isNow ? rivers.outlook : null;
  const rain = outlook?.rain ?? []; // a forecast, so only when the map shows now
  const showRain = map === "rain" && rain.length > 0;
  const floods = useFloods(view, time, point && { point, basin: place.result?.gauge?.gauge.basin });
  const met = useMetWarnings(isNow ? null : time);
  const metMap = metOnMap(met.shown, info, t);

  const pick = (picked: Point) => {
    setPoint(picked);
    setTab("status");
    window.scrollTo({ top: 0 }); // on a phone, to the answer
    help.setResult(null);
    place.run(picked);
    help.run(picked);
  };

  const onMap = showRain ? {
    markers: rainMarkers(rain, words, pick),
    areas: metMap.areas,
    images: [],
    legend: [...rainLegend(t), ...metMap.legend],
  } : {
    markers: [...gaugeMarkers(view, info, time, t, outlook), ...helpMarkers(help.result, t)],
    areas: [...metMap.areas, ...floods.areas],
    images: floods.images,
    legend: [...(info ? riverLegend(info, t, outlook) : []), ...floods.legend, ...metMap.legend, ...helpLegend(help.result, t)],
  };

  const startReplay = async () => {
    if (await replay.run()) setChosen(0);
  };
  const endReplay = () => {
    replay.setResult(null);
    setChosen(null);
  };

  return (
    <div className="app">
      <header className="topbar">
        <h1>DisasterLens</h1>
        <Tabs tabs={LANGUAGES} active={language} onChange={choose} />
        <PlaceSearch onPick={pick} />
      </header>

      {past && (
        <div className="replay-banner" role="status">
          <strong>{t("Cyclone Ditwah, November 2025")}</strong>
          <span>{t("This already happened. It is not happening now.")}</span>
          <button onClick={endReplay}>{t("Back to now")}</button>
        </div>
      )}

      <main className={point && !past ? "layout picked" : "layout"}>
        <section className="map-area" id="map">
          {rain.length > 0 && <Tabs tabs={MAPS} active={map} onChange={setMap} />}
          <RiverMap markers={onMap.markers} areas={onMap.areas} images={onMap.images} picked={point} onPick={pick} />
          <TimeSlider key={past ? "replay" : "now"} replay={!!past} times={times} index={index}
            onChange={(i) => setChosen(i === last ? null : i)}>
            {!past && <button disabled={replay.busy} onClick={startReplay}>{t("Replay Cyclone Ditwah")}</button>}
          </TimeSlider>
          {info && <Legend items={onMap.legend} />}
          {showRain && <RainCredit />}
        </section>

        <aside className="panel">
          <Status busy={false} error={rivers.error || replay.error} />
          {past && info ? (
            <ReplayPanel replay={past} place={place.result} info={info} sliderTime={time} />
          ) : !point ? (
            <div className="stack">
              <p>{t("Tap your area on the map, search for it, or use your location.")}</p>
              {met.now.length > 0 && (
                <section>
                  <h3>{t("Weather warnings now")}</h3>
                  <MetWarningList warnings={met.now} />
                </section>
              )}
              <RaisedRivers gauges={rivers.gauges} loaded={rivers.loaded} />
              <RisingRivers outlook={rivers.outlook} />
            </div>
          ) : (
            <>
              <Tabs tabs={TABS} active={tab} onChange={setTab} />
              <a className="phone-only" href="#map">{t("See the map")} ↓</a>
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

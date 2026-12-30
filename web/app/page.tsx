"use client";
// The citizen app: first where you are, then everything about that place beside the map.

import { useEffect, useState } from "react";
import Country from "../components/citizen/Country";
import PlaceMore from "../components/citizen/PlaceMore";
import PlaceNow from "../components/citizen/PlaceNow";
import ReplayPanel from "../components/citizen/ReplayPanel";
import Welcome from "../components/citizen/Welcome";
import MapPanel, { loadMap, MAP_ID, type MapName } from "../components/MapPanel";
import Sign from "../components/Sign";
import { goTo, Hotlines, LanguageChoice, OfficerLink, Status, TopBar } from "../components/ui";
import { api } from "../lib/api";
import { helpLayer } from "../lib/help";
import { useAction, useLive } from "../lib/hooks";
import { LanguageProvider, useWords } from "../lib/language";
import { useMetWarnings } from "../lib/met";
import { ofKind, useOfficialWarnings } from "../lib/official";
import { type Rivers, useRivers, useTimeline } from "../lib/rivers";
import { choosePlace, rememberPlace, showPlace, useSpot } from "../lib/spot";
import type { Info, Point, WarningBoard } from "../lib/types";

export default function CitizenPage() {
  return <LanguageProvider><CitizenApp /></LanguageProvider>;
}

function CitizenApp() {
  const spot = useSpot();
  const info = useLive(api.info).result;
  const rivers = useRivers(); // asked for at once, like the warnings and the map, so they are there by the time a place is chosen
  const board = useOfficialWarnings();
  useEffect(() => void loadMap(), []);
  useEffect(() => {
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/emergency-sw.js").catch(() => console.warn("Offline guide unavailable"));
    }
  }, []);
  return (
    <div className="app">
      {spot ? <Main point={typeof spot === "string" ? null : spot} info={info} rivers={rivers} board={board} /> : <Welcome />}
      <Hotlines hotlines={info?.hotlines} />
    </div>
  );
}

/** A place (or, without one, the whole country) beside the map. */
function Main({ point, info, rivers, board }: { point: Point | null; info: Info | null; rivers: Rivers; board: WarningBoard | null }) {
  const { t } = useWords();
  const { status, waiting, error, help } = usePlace(point, rivers);
  const replay = useAction(api.replay); // a past flood, while it is being replayed
  const past = replay.result;
  const view = past ? { gauges: past.gauges.map((gauge) => ({ gauge })), history: past.history } : rivers;
  const timeline = useTimeline(view.history);
  const isNow = timeline.isLatest && !past;
  const met = useMetWarnings(isNow ? null : timeline.time);
  const [chosen, chooseMap] = useState<MapName | null>(null);
  const map = chosen ?? (ofKind(board, "storm").length > 0 ? "storm" : point ? "river" : "flood");

  const showMap = (name: MapName) => {
    chooseMap(name);
    goTo(MAP_ID);
  };
  const startReplay = async () => {
    if (await replay.run()) timeline.choose(0);
  };
  const endReplay = () => {
    replay.setResult(null);
    timeline.showLatest();
  };

  return (
    <>
      <TopBar>
        <button onClick={choosePlace}>{t(point ? "Change place" : "Find a place")}</button>
        <LanguageChoice />
      </TopBar>
      <main className={point || past ? "split" : "split overview"}>
        <div className={waiting ? "now waiting" : "now"}>
          <Status error={rivers.error || replay.error} />
          {past && info ? <ReplayPanel replay={past} place={status} info={info} time={timeline.time} onEnd={endReplay} />
            : !point ? <Sign title={t("Sri Lanka")}><p>{t("Tap your area on the map.")}</p></Sign>
            : status && info ? <PlaceNow status={status} board={board} history={rivers.history} info={info} floodsTested={rivers.outlook?.areas_tested ?? []} onMap={showMap} />
            : <Sign title={t("Working…")}><Status error={error} /></Sign>}
        </div>
        <MapPanel info={info} rivers={view} timeline={timeline} met={met.shown} board={isNow ? board : null}
          outlook={isNow ? rivers.outlook : null} wanted={map} onWant={chooseMap} extra={helpLayer(help, t)} picked={point} basin={status?.gauge?.gauge.basin}
          replaying={!!past} onPick={showPlace}>
          {!past && <button disabled={replay.busy} onClick={startReplay}>{t("Replay Cyclone Ditwah")}</button>}
        </MapPanel>
        {!past && (
          <div className={waiting ? "more waiting" : "more"}>
            {point ? <PlaceMore key={`${point.lat},${point.lon}`} point={point} status={status} help={help} /> : <Country rivers={rivers} board={board} met={met.now} info={info} />}
            <div className="section"><OfficerLink /></div>
          </div>
        )}
      </main>
    </>
  );
}

/** A place's status, and which place it is for. */
const statusOf = async (point: Point) => ({ point, status: await api.place(point) });

/** The place's status, asked for again whenever the rivers change, and the help near it. While a newly picked
 *  place loads, the last one's status stays (`waiting`), so the page doesn't jump. */
function usePlace(point: Point | null, { gauges }: Rivers) {
  const { result, error, run: askStatus } = useAction(statusOf);
  const { result: help, run: askHelp, setResult: setHelp } = useAction(api.help);
  const waiting = point !== null && result?.point !== point;

  useEffect(() => {
    setHelp(null);
    window.scrollTo({ top: 0 }); // on a phone, to the answer
    if (point) askHelp(point);
  }, [point, askHelp, setHelp]);

  useEffect(() => {
    if (point) askStatus(point);
  }, [point, gauges, askStatus]);

  useEffect(() => {
    if (result) rememberPlace(result.status.place);
  }, [result]);

  const status = point && result && !(waiting && error) ? result.status : null;
  return { status, waiting: waiting && status !== null, error, help: point && help };
}

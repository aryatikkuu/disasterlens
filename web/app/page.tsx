"use client";
// The citizen app: first where you are, then everything about that place beside the map.

import { useEffect } from "react";
import Country from "../components/citizen/Country";
import PlaceMore from "../components/citizen/PlaceMore";
import PlaceNow from "../components/citizen/PlaceNow";
import ReplayPanel from "../components/citizen/ReplayPanel";
import Welcome from "../components/citizen/Welcome";
import MapPanel from "../components/MapPanel";
import Sign from "../components/Sign";
import { Hotlines, LanguageChoice, Status, TopBar } from "../components/ui";
import { api } from "../lib/api";
import { helpLayer } from "../lib/help";
import { useAction, useLive } from "../lib/hooks";
import { LanguageProvider, useWords } from "../lib/language";
import { useMetWarnings } from "../lib/met";
import { type Rivers, useRivers, useTimeline } from "../lib/rivers";
import { choosePlace, rememberPlace, showPlace, useSpot } from "../lib/spot";
import type { Info, Point } from "../lib/types";

export default function CitizenPage() {
  return <LanguageProvider><CitizenApp /></LanguageProvider>;
}

function CitizenApp() {
  const spot = useSpot();
  const info = useLive(api.info).result;
  const rivers = useRivers(); // asked for at once, so it is there by the time a place is chosen
  return (
    <div className="app">
      {spot ? <Main point={typeof spot === "string" ? null : spot} info={info} rivers={rivers} /> : <Welcome />}
      <Hotlines hotlines={info?.hotlines} />
    </div>
  );
}

/** A place (or, without one, the whole country) beside the map. */
function Main({ point, info, rivers }: { point: Point | null; info: Info | null; rivers: Rivers }) {
  const { t } = useWords();
  const { place, help } = usePlace(point, rivers);
  const replay = useAction(api.replay); // a past flood, while it is being replayed
  const past = replay.result;
  const view = past ? { gauges: past.gauges.map((gauge) => ({ gauge })), history: past.history } : rivers;
  const timeline = useTimeline(view.history);
  const isNow = timeline.isLatest && !past;
  const met = useMetWarnings(isNow ? null : timeline.time);
  const status = point && place.result;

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
        <button onClick={choosePlace}>{t("Change place")}</button>
        <LanguageChoice />
      </TopBar>
      <main className="split">
        <div className="now">
          <Status error={rivers.error || replay.error} />
          {past && info ? <ReplayPanel replay={past} place={status} info={info} time={timeline.time} onEnd={endReplay} />
            : !point ? <Country rivers={rivers} warnings={met.now} />
            : status && info ? <PlaceNow status={status} history={rivers.history} info={info} />
            : <Sign title={t("Working…")}><Status error={place.error} /></Sign>}
        </div>
        <MapPanel info={info} rivers={view} timeline={timeline} met={met.shown} outlook={isNow ? rivers.outlook : null}
          extra={helpLayer(point && help.result, t)} picked={point} basin={status?.gauge?.gauge.basin}
          replaying={!!past} onPick={showPlace}>
          {!past && <button disabled={replay.busy} onClick={startReplay}>{t("Replay Cyclone Ditwah")}</button>}
        </MapPanel>
        {point && !past && <div className="more"><PlaceMore point={point} status={status} help={help.result} /></div>}
      </main>
    </>
  );
}

/** The place's status, asked for again whenever the rivers change, and the help near it. */
function usePlace(point: Point | null, { gauges }: Rivers) {
  const place = useAction(api.place);
  const help = useAction(api.help);
  const { run: askPlace, setResult: setPlace, result } = place;
  const { run: askHelp, setResult: setHelp } = help;

  useEffect(() => {
    setPlace(null);
    setHelp(null);
    window.scrollTo({ top: 0 }); // on a phone, to the answer
    if (point) askHelp(point);
  }, [point, askHelp, setPlace, setHelp]);

  useEffect(() => {
    if (point) askPlace(point);
  }, [point, gauges, askPlace]);

  useEffect(() => {
    if (result) rememberPlace(result.place);
  }, [result]);

  return { place, help };
}

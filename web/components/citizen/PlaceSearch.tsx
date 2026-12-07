"use client";
// Find a town or village by name, with suggestions while typing, or use the phone's location.

import { type FormEvent, useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useAction } from "../../lib/hooks";
import { useWords } from "../../lib/language";
import { lastPlace, showPlace } from "../../lib/spot";
import type { Place } from "../../lib/types";
import Icon from "../Icon";
import { Status } from "../ui";

const PAUSE_MS = 250; // how long to wait for the next letter before suggesting places
const SHORTEST = 2; // letters

export default function PlaceSearch() {
  const { t } = useWords();
  const [query, setQuery] = useState("");
  const [last, setLast] = useState<Place | null>(null);
  const found = useAction(async (name: string, typing: boolean) => ({
    places: await (typing ? api.suggest(name) : api.search(name)),
    typing,
  }));
  const here = useAction(findMe);
  const name = query.trim();
  const enough = name.length >= SHORTEST;
  const { run, result } = found;

  useEffect(() => setLast(lastPlace()), []);

  useEffect(() => {
    if (!enough) return;
    const timer = setTimeout(() => run(name, true), PAUSE_MS);
    return () => clearTimeout(timer);
  }, [name]); // only a new letter asks again

  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (enough) run(name, false);
  };

  return (
    <div className="search">
      <form onSubmit={submit}>
        <input type="search" value={query} onChange={(event) => setQuery(event.target.value)} enterKeyHint="search"
          autoComplete="off" placeholder={t("Your town or village")} aria-label={t("Your town or village")} />
      </form>
      {enough && result && (
        <ul className="places">
          {result.places.length === 0 && !result.typing && <li className="none">{t("No place found.")}</li>}
          {result.places.map((place) => <PlaceOption key={`${place.lat},${place.lon}`} place={place} />)}
        </ul>
      )}
      {!name && last && <ul className="places"><PlaceOption place={last} /></ul>}
      <Status error={found.error} />
      <button className="main" disabled={here.busy} onClick={() => here.run()}><Icon name="locate" /> {t("Use my location")}</button>
      <Status busy={here.busy} error={here.error} />
    </div>
  );
}

function PlaceOption({ place }: { place: Place }) {
  const { t, nameOf } = useWords();
  return (
    <li>
      <button onClick={() => showPlace(place)}>
        <strong>{nameOf(place)}</strong> {place.district && t("{district} District", { district: place.district })}
      </button>
    </li>
  );
}

/** Show the place where the phone is. */
async function findMe() {
  try {
    const { coords } = await new Promise<GeolocationPosition>((found, failed) =>
      navigator.geolocation.getCurrentPosition(found, failed, { timeout: 15_000 }));
    showPlace({ lat: coords.latitude, lon: coords.longitude });
  } catch {
    throw new Error("We couldn't find where you are. Type your town or village instead.");
  }
}

"use client";
// Find a town or village by name, or use the phone's location.

import { useState } from "react";
import { api } from "../../lib/api";
import { useAction } from "../../lib/hooks";
import { useWords } from "../../lib/language";
import type { Point } from "../../lib/types";

type Props = { onPick: (point: Point) => void };

export default function PlaceSearch({ onPick }: Props) {
  const { t, nameOf } = useWords();
  const [query, setQuery] = useState("");
  const search = useAction(api.search);

  const choose = (point: Point) => {
    search.setResult(null);
    onPick(point);
  };

  const locate = () =>
    navigator.geolocation.getCurrentPosition(({ coords }) => choose({ lat: coords.latitude, lon: coords.longitude }));

  return (
    <div className="search">
      <form className="row" onSubmit={(event) => { event.preventDefault(); search.run(query); }}>
        <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder={t("Search your town or village")} />
        <button disabled={query.trim().length < 2}>{t("Search")}</button>
        <button type="button" onClick={locate}>{t("Use my location")}</button>
      </form>
      {search.result && (
        <ul className="results">
          {search.result.length === 0 && <li className="muted">{t("No place found.")}</li>}
          {search.result.map((place) => (
            <li key={`${place.lat},${place.lon}`}>
              <button className="link" onClick={() => choose(place)}>
                {nameOf(place)}{place.district && `, ${t("{district} District", { district: place.district })}`}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

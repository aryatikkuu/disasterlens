"use client";
// The first screen: pick a language, then say where you are, or just look at the whole map.

import { useWords } from "../../lib/language";
import { showCountry, showPlace } from "../../lib/spot";
import Icon from "../Icon";
import LocateButton from "../LocateButton";
import { Brand, LanguageChoice, OfficerLink } from "../ui";
import PlaceSearch from "./PlaceSearch";

export default function Welcome() {
  const { t } = useWords();
  return (
    <main className="welcome">
      <div className="question">
        <div className="heading"><Brand /><OfficerLink /></div>
        <LanguageChoice />
        <h1 className="huge">{t("Where are you?")}</h1>
        <p className="lead">{t("We'll show you the flood danger and the rain there.")}</p>
        <div className="search">
          <PlaceSearch />
          <LocateButton onFound={showPlace} />
          <button onClick={showCountry}><Icon name="map" /> {t("See the map")}</button>
        </div>
      </div>
      <div className="sea"><img src="/sri-lanka.svg" alt="" /></div>
    </main>
  );
}

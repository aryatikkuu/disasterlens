"use client";
// The first screen: pick a language, then say where you are.

import { useWords } from "../../lib/language";
import { showCountry } from "../../lib/spot";
import { Brand, LanguageChoice } from "../ui";
import PlaceSearch from "./PlaceSearch";

export default function Welcome() {
  const { t } = useWords();
  return (
    <main className="welcome">
      <div className="question">
        <Brand />
        <LanguageChoice />
        <h1 className="huge">{t("Where are you?")}</h1>
        <p className="lead">{t("We'll show you the flood danger and the rain there.")}</p>
        <PlaceSearch />
        <button className="link" onClick={showCountry}>{t("See all of Sri Lanka")}</button>
      </div>
      <div className="sea"><img src="/sri-lanka.svg" alt="" /></div>
    </main>
  );
}

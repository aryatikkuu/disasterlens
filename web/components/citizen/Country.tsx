"use client";
// What to know about the whole country, beside its map, for someone who has not picked a place.

import { useWords } from "../../lib/language";
import type { Rivers } from "../../lib/rivers";
import type { MetWarning } from "../../lib/types";
import FloodAreas from "../FloodAreas";
import MetWarningList from "../MetWarningList";
import RaisedRivers from "../RaisedRivers";
import RisingRivers from "../RisingRivers";
import { Section } from "../ui";

const MOST_TOWNS = 5;

type Props = { rivers: Rivers; warnings: MetWarning[] };

export default function Country({ rivers, warnings }: Props) {
  const { t, nameOf } = useWords();
  const rainiest = [...(rivers.outlook?.rain ?? [])].sort((a, b) => b.mm - a.mm).slice(0, MOST_TOWNS);
  return (
    <>
      {warnings.length > 0 && <Section title={t("Weather warnings now")}><MetWarningList warnings={warnings} /></Section>}
      <FloodAreas outlook={rivers.outlook} />
      <RaisedRivers rivers={rivers} />
      <RisingRivers outlook={rivers.outlook} />
      {rainiest.length > 0 && (
        <Section title={t("Most rain in the next 24 hours")}>
          <ul className="list sides">
            {rainiest.map(({ place, mm }) => (
              <li key={place.name}><strong>{nameOf(place)}</strong> <strong>{t("{mm} mm", { mm: Math.round(mm) })}</strong></li>
            ))}
          </ul>
        </Section>
      )}
    </>
  );
}

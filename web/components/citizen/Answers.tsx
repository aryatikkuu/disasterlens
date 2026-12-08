"use client";
// Three questions everyone asks first, and the answers: is it flooding, could it flood, and is rain coming?

import { useWords } from "../../lib/language";
import { amountOf, RAIN_AMOUNTS } from "../../lib/rain";
import type { GaugeStatus, PlaceStatus, Severity, Text } from "../../lib/types";
import Fact from "./Fact";

const IN_FLOOD = 2; // the rank where a river has flooded

type Answer = { map: "river" | "flood" | "rain"; question: Text; answer: Text; colour: string };

/** The questions that can be answered about a place. An official heavy rain warning counts before the forecast. */
export function answersFor({ gauge, flood_risk: flood, rain }: PlaceStatus, rainWarning: boolean, unknown: Severity): Answer[] {
  const amount = rainWarning ? RAIN_AMOUNTS.at(-1) : rain && RAIN_AMOUNTS[amountOf(rain.next_24h_mm)];
  const flooding = isFlooding(gauge);
  return [
    {
      map: "river",
      question: "Is the river flooding now?",
      answer: flooding === null ? unknown.label : flooding ? "Yes" : "No",
      colour: flooding === null ? unknown.colour : gauge!.severity.colour,
    },
    ...(flood ? [{ map: "flood" as const, question: "Could it flood soon?" as const, answer: flood.risk.label, colour: flood.risk.colour }] : []),
    ...(amount ? [{ map: "rain" as const, question: "Is rain coming?" as const, answer: amount.label, colour: amount.colour }] : []),
  ];
}

/** Whether the river has flooded, or null if that isn't known. A silent gauge can only have been high. */
function isFlooding(gauge: GaugeStatus | null): boolean | null {
  if (!gauge || gauge.severity.rank < 0) return null;
  const flooding = gauge.severity.rank >= IN_FLOOD;
  return flooding || gauge.fresh ? flooding : null;
}

export default function Answers({ answers, onOpen }: { answers: Answer[]; onOpen: (map: Answer["map"]) => void }) {
  const { t } = useWords();
  return answers.map(({ map, question, answer, colour }) => (
    <Fact key={map} icon={map} title={t(question)} answer={t(answer)} colour={colour} onOpen={() => onOpen(map)} />
  ));
}

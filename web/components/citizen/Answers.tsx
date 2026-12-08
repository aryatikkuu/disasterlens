"use client";
// Three questions everyone asks first, and the answers: is it flooding, could it flood, and is rain coming?

import { useWords } from "../../lib/language";
import { amountOf, RAIN_AMOUNTS } from "../../lib/rain";
import type { GaugeStatus, PlaceStatus, Severity, Text } from "../../lib/types";
import { inColour } from "../ui";

const IN_FLOOD = 2; // the rank where a river has flooded

type Answer = { question: Text; answer: Text; colour: string };

/** The questions that can be answered about a place. An official heavy rain warning counts before the forecast. */
export function answersFor({ gauge, flood_risk: flood, rain }: PlaceStatus, rainWarning: boolean, unknown: Severity): Answer[] {
  const amount = rainWarning ? RAIN_AMOUNTS.at(-1) : rain && RAIN_AMOUNTS[amountOf(rain.next_24h_mm)];
  const flooding = isFlooding(gauge);
  return [
    {
      question: "Is the river flooding now?",
      answer: flooding === null ? unknown.label : flooding ? "Yes" : "No",
      colour: flooding === null ? unknown.colour : gauge!.severity.colour,
    },
    ...(flood ? [{ question: "Could it flood soon?" as const, answer: flood.risk.label, colour: flood.risk.colour }] : []),
    ...(amount ? [{ question: "Is rain coming?" as const, answer: amount.label, colour: amount.colour }] : []),
  ];
}

/** Whether the river has flooded, or null if that isn't known. A silent gauge can only have been high. */
function isFlooding(gauge: GaugeStatus | null): boolean | null {
  if (!gauge || gauge.severity.rank < 0) return null;
  const flooding = gauge.severity.rank >= IN_FLOOD;
  return flooding || gauge.fresh ? flooding : null;
}

export default function Answers({ answers }: { answers: Answer[] }) {
  const { t } = useWords();
  return (
    <ul className="answers">
      {answers.map(({ question, answer, colour }) => (
        <li key={question} className="pair">
          <span>{t(question)}</span>
          <strong style={inColour(colour)}>{t(answer)}</strong>
        </li>
      ))}
    </ul>
  );
}

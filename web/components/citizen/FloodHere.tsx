"use client";
// Whether a place may flood in the next 3 days: the rain on its way against how much has brought floods before.

import { useWords } from "../../lib/language";
import type { FloodRisk, Phrase, Severity } from "../../lib/types";
import HowSure from "../HowSure";
import { Badge, Section } from "../ui";
import WaterLevel from "./WaterLevel";

type Props = { flood: FloodRisk; risks: Severity[]; tested: Phrase[] };

export default function FloodHere({ flood: { area, risk, rain_mm, rain_steps }, risks, tested }: Props) {
  const { t, nameOf } = useWords();
  const fromRain = rain_steps.filter((step) => rain_mm >= step).length; // the risk's rank, from the rain alone
  return (
    <Section title={t("Could it flood here in the next 3 days?")}>
      <p className="amount"><Badge severity={risk} /></p>
      <WaterLevel label={t("Rain coming")} level={rain_mm} lowest={0} steps={rain_steps} levels={risks} />
      <p>
        {t("About {mm} mm of rain is coming in or around {area} in the next 3 days. Floods become more likely there from about {step} mm.", {
          mm: Math.round(rain_mm), area: nameOf(area), step: rain_steps[0],
        })}
      </p>
      {risk.rank > fromRain && <p><strong>{t("The risk is higher because there is already a warning or a high river here.")}</strong></p>}
      <HowSure tested={tested} />
    </Section>
  );
}

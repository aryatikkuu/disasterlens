"use client";
// The areas that may flood in the next 3 days, the most at risk first. Shown to citizens and officers. Always
// called an estimate, and left out when it could not be worked out.

import { useWords } from "../lib/language";
import { mayFlood } from "../lib/risk";
import type { Outlook } from "../lib/types";
import HowSure from "./HowSure";
import { Badge, Section } from "./ui";

const MOST = 6; // areas listed; the map shows the rest

export default function FloodAreas({ outlook }: { outlook: Outlook | null }) {
  const { t, nameOf } = useWords();
  if (!outlook?.areas.length) return null;
  const areas = mayFlood(outlook);
  const more = areas.length - MOST;
  return (
    <Section title={t("Areas that may flood in the next 3 days")}>
      {areas.length === 0 && <p>{t("Every area has a low risk.")}</p>}
      <ul className="list sides">
        {areas.slice(0, MOST).map(({ area, risk }) => (
          <li key={area.name}>
            <span><strong>{nameOf(area)}</strong> {area.district && t("{district} District", { district: area.district })}</span>
            <Badge severity={risk} />
          </li>
        ))}
      </ul>
      {more > 0 && <p><strong>{t("And {count} more areas. See them on the map.", { count: more })}</strong></p>}
      <HowSure tested={outlook.areas_tested} />
    </Section>
  );
}

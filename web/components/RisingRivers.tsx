"use client";
// The rivers that may reach Alert level in the next 24 hours, likeliest first. Shown to citizens and
// officers. Always called an estimate, and left out when it could not be worked out.

import { useWords } from "../lib/language";
import { mayRise } from "../lib/rivers";
import type { Outlook } from "../lib/types";
import { Badge, Section } from "./ui";

export default function RisingRivers({ outlook }: { outlook: Outlook | null }) {
  const { t } = useWords();
  if (!outlook?.rivers.length) return null;
  const rising = mayRise(outlook);
  return (
    <Section title={t("Rivers that may rise in the next 24 hours")}>
      {rising.length === 0 && <p>{t("None of the rivers we can check looks likely to reach Alert level.")}</p>}
      <ul className="list">
        {rising.map(({ gauge, chance, text }) => (
          <li key={gauge.id}><Badge severity={chance} /> <strong>{t(text)}</strong></li>
        ))}
      </ul>
      <p className="muted">{t("This is a computer estimate, not an official warning.")}</p>
      <details>
        <summary>{t("How sure is this?")}</summary>
        <ul>
          {outlook.tested.map((fact) => <li key={t(fact)}>{t(fact)}</li>)}
          <li>{t("It goes by the river's level now and the rain forecast, so it can't see sudden floods on streets or where there is no river gauge.")}</li>
        </ul>
      </details>
    </Section>
  );
}

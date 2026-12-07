"use client";
// How much rain is coming: in words, as bars like a phone's signal, and in millimetres.

import { useWords } from "../../lib/language";
import { amountOf, RAIN_AMOUNTS } from "../../lib/rain";
import type { Rain } from "../../lib/types";

export default function RainAmount({ rain }: { rain: Rain }) {
  const { t } = useWords();
  const amount = amountOf(rain.next_24h_mm);
  return (
    <div className="rain">
      <p className="amount">{t(RAIN_AMOUNTS[amount].label)}</p>
      <div className="bars" aria-hidden>
        {RAIN_AMOUNTS.map(({ colour }, i) => <i key={colour} style={i <= amount ? { background: colour } : undefined} />)}
      </div>
      <Figure mm={rain.next_24h_mm} when={t("Next 24 hours")} />
      <Figure mm={rain.next_72h_mm} when={t("Next 3 days")} />
    </div>
  );
}

function Figure({ mm, when }: { mm: number; when: string }) {
  const { t } = useWords();
  return <p className="figure"><strong>{t("{mm} mm", { mm: Math.round(mm) })}</strong> {when}</p>;
}

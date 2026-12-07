"use client";
// Check something heard on WhatsApp or Facebook against the official data.

import { useState } from "react";
import { api } from "../../lib/api";
import { useAction } from "../../lib/hooks";
import { useWords } from "../../lib/language";
import type { Point, Text } from "../../lib/types";
import { PrivacyNote, Status } from "../ui";
import ListenButton from "./ListenButton";

const VERDICTS: Record<string, Text> = {
  matches_official: "This matches what officials say",
  not_in_official_data: "Officials have not said this. Don't share it yet",
  contradicts_official: "Officials say something different",
  unclear: "We can't tell",
};

type Props = { point: Point };

export default function RumourCheck({ point }: Props) {
  const { language, t } = useWords();
  const [claim, setClaim] = useState("");
  const check = useAction(() => api.rumour({ ...point, claim, language }));

  return (
    <div className="stack">
      <textarea
        value={claim}
        onChange={(event) => setClaim(event.target.value)}
        placeholder={t("Paste or type what you heard, e.g. 'The Kelani Ganga will flood Kaduwela tonight'")}
        rows={3}
      />
      <button className="main" disabled={claim.trim().length < 3 || check.busy} onClick={() => check.run()}>{t("Check it")}</button>
      <PrivacyNote />
      <Status busy={check.busy} error={check.error} />
      {check.result && (
        <div className="stack">
          <h3>{t(VERDICTS[check.result.verdict] ?? VERDICTS.unclear)}</h3>
          <p>{check.result.explanation}</p>
          <div className="row"><ListenButton key={check.result.explanation} text={check.result.explanation} /></div>
          <ul className="muted">{check.result.based_on.map((fact) => <li key={fact}>{fact}</li>)}</ul>
        </div>
      )}
    </div>
  );
}

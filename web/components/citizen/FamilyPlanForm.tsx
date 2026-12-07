"use client";
// A household flood plan for the picked place. Kept on this phone only.

import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useAction } from "../../lib/hooks";
import { useWords } from "../../lib/language";
import type { FamilyPlan, Household, Point } from "../../lib/types";
import { PrivacyNote, Status } from "../ui";

const SAVED = "disasterlens-plan";
const COUNTS = { people: "People at home", children: "Children", elderly: "Elderly" } as const;
const NEEDS = { medicines: "Someone needs daily medicine", mobility_needs: "Someone cannot walk far", pets: "Pets" } as const;

type Props = { point: Point };

export default function FamilyPlanForm({ point }: Props) {
  const { language, t } = useWords();
  const [household, setHousehold] = useState<Household>({
    people: 4, children: 0, elderly: 0, medicines: false, mobility_needs: false, pets: false,
  });
  const make = useAction(async () => {
    const plan = await api.familyPlan({ ...point, household, language });
    localStorage.setItem(SAVED, JSON.stringify(plan));
    return plan;
  });
  const { setResult } = make;

  useEffect(() => {
    const saved = localStorage.getItem(SAVED);
    if (saved) setResult(JSON.parse(saved) as FamilyPlan);
  }, [setResult]);

  const update = (changes: Partial<Household>) => setHousehold({ ...household, ...changes });

  return (
    <div className="stack">
      {(Object.keys(COUNTS) as (keyof typeof COUNTS)[]).map((key) => (
        <label key={key} className="row">
          {t(COUNTS[key])}
          <input type="number" min={0} value={household[key]} onChange={(event) => update({ [key]: Number(event.target.value) })} />
        </label>
      ))}
      {(Object.keys(NEEDS) as (keyof typeof NEEDS)[]).map((key) => (
        <label key={key} className="row">
          <input type="checkbox" checked={household[key]} onChange={(event) => update({ [key]: event.target.checked })} />
          {t(NEEDS[key])}
        </label>
      ))}
      <button className="main" disabled={make.busy} onClick={() => make.run()}>{t("Make our plan")}</button>
      <PrivacyNote />
      <Status busy={make.busy} error={make.error} />
      {make.result && (
        <div className="stack">
          <h3>{t("Do now")}</h3>
          <ul>{make.result.do_now.map((step) => <li key={step}>{step}</li>)}</ul>
          <h3>{t("Pack")}</h3>
          <ul>{make.result.pack.map((item) => <li key={item}>{item}</li>)}</ul>
          <h3>{t("When to leave")}</h3>
          <p>{make.result.leave_when}</p>
          <p className="muted">{t("Saved on this phone only.")}</p>
        </div>
      )}
    </div>
  );
}

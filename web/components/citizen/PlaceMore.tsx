"use client";
// What someone may want next for their place: a question answered, help nearby, a rumour checked, a report
// sent, a plan made, and why it has its level.

import { helpIcon } from "../../lib/help";
import { useWords } from "../../lib/language";
import type { HelpPlace, PlaceStatus, Point, Text } from "../../lib/types";
import Icon from "../Icon";
import { Drawer, Section } from "../ui";
import AskBox from "./AskBox";
import FamilyPlanForm from "./FamilyPlanForm";
import ReportForm from "./ReportForm";
import RumourCheck from "./RumourCheck";

export const ASK_ID = "ask";

type Props = {
  point: Point;
  status: PlaceStatus | null;
  help: HelpPlace[] | null; // null while still loading
};

export default function PlaceMore({ point, status, help }: Props) {
  const { t } = useWords();
  const warned = status && status.warnings.length + status.official.length + status.met_warnings.length > 0;
  const checked = status && status.met_checked && status.official_checked;
  return (
    <>
      <Section id={ASK_ID} title={t("Ask a question")}><AskBox point={point} /></Section>
      <Section title={t("Help nearby")}><HelpList help={help} /></Section>
      <Drawer title={t("Report flooding or ask for rescue")}><ReportForm point={point} /></Drawer>
      <Drawer title={t("Is it true?")}><RumourCheck point={point} /></Drawer>
      <Drawer title={t("Family plan")}><FamilyPlanForm point={point} /></Drawer>
      {status && (
        <Drawer title={t("Why")}>
          <ul>
            {status.reasons.map((reason) => <li key={t(reason)}>{t(reason)}</li>)}
            {!warned && (
              <li>{t(checked ? "No official warning here right now." : "Some official warnings can't be checked right now.")}</li>
            )}
          </ul>
        </Drawer>
      )}
    </>
  );
}

function HelpList({ help }: { help: HelpPlace[] | null }) {
  const { t } = useWords();
  if (help === null) return <p>{t("Finding hospitals and police nearby…")}</p>;
  if (help.length === 0) return <p>{t("Could not find them now. Use the emergency numbers below.")}</p>;
  return (
    <ul className="list sides help">
      {help.map((place) => (
        <li key={`${place.name}-${place.lat}`}>
          <Icon name={helpIcon(place)} />
          <span>
            <strong>{t(place.kind)}</strong>
            {place.name !== place.kind && <div>{t(place.name as Text)}</div>}
            {place.phone && <a href={`tel:${place.phone}`}>{place.phone}</a>}
          </span>
          <strong>{t("{km} km", { km: place.distance_km })}</strong>
        </li>
      ))}
    </ul>
  );
}

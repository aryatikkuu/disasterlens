// Warnings from the Department of Meteorology, in its own words and the reader's language.

import { useWords } from "../lib/language";
import type { MetWarning } from "../lib/types";

type Props = {
  warnings: MetWarning[];
  showAreas?: boolean; // officers see which districts and DS divisions each warning covers
};

export default function MetWarningList({ warnings, showAreas = false }: Props) {
  const { language, t, time } = useWords();
  return warnings.map((warning) => (
    <blockquote key={warning.id} style={{ borderColor: warning.colour }}>
      <h3>{warning.headline[language] || warning.headline.en}</h3>
      <details>
        <summary>{t("Read the full warning")}</summary>
        <p>{warning.description[language] || warning.description.en}</p>
      </details>
      {showAreas && (
        <p className="muted">
          Districts: {warning.districts.join(", ") || "none"}
          {warning.divisions.length > 0 && <>. Also these DS divisions: {warning.divisions.join(", ")}</>}
          {warning.unplaced.length > 0 && <>. Not found on the map, so check by hand: {warning.unplaced.join(", ")}</>}
        </p>
      )}
      <small className="muted">
        {t("From the Department of Meteorology, {from} to {until}", { from: time(warning.starts), until: time(warning.until) })}
      </small>
    </blockquote>
  ));
}

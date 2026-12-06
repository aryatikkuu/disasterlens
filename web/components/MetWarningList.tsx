// Warnings from the Department of Meteorology, in its own words and the reader's language.

import { formatTime } from "../lib/format";
import type { Language, MetWarning } from "../lib/types";

type Props = {
  warnings: MetWarning[];
  language: Language;
  showAreas?: boolean; // officers see which districts and DS divisions each warning covers
};

export default function MetWarningList({ warnings, language, showAreas = false }: Props) {
  return warnings.map((warning) => (
    <blockquote key={warning.id} style={{ borderColor: warning.colour }}>
      <p><strong>{warning.headline[language] || warning.headline.en}</strong></p>
      <p>{warning.description[language] || warning.description.en}</p>
      {showAreas && (
        <p className="muted">
          Districts: {warning.districts.join(", ") || "none"}
          {warning.divisions.length > 0 && <>. Also these DS divisions: {warning.divisions.join(", ")}</>}
          {warning.unplaced.length > 0 && <>. Not found on the map, so check by hand: {warning.unplaced.join(", ")}</>}
        </p>
      )}
      <small className="muted">
        From the Department of Meteorology, {formatTime(warning.starts)} to {formatTime(warning.until)}
      </small>
    </blockquote>
  ));
}

"use client";
// The official warnings for a place, as the first lines under its sign.

import { useWords } from "../../lib/language";
import { adviceOf, colourOf, hasEnded, type Kind, KINDS, levelOf, worstFirst } from "../../lib/official";
import { stormKm } from "../../lib/storm";
import type { Info, OfficialWarning, Point } from "../../lib/types";
import Fact from "./Fact";

type Props = { warnings: OfficialWarning[]; place: Point; info: Info; onOpen: (kind: Kind) => void };

export default function Alerts({ warnings, place, info, onOpen }: Props) {
  const { t } = useWords();
  return worstFirst(warnings).map((warning) => {
    const { kind, rank, url } = warning;
    const km = stormKm(warning, place);
    const note = [km !== null && t("About {km} km from here.", { km }), t(adviceOf(warning))].filter(Boolean).join(" ");
    return (
      <Fact key={url} icon={kind} title={t(KINDS[kind].name)} note={note} answer={t(hasEnded(warning) ? "Ended" : levelOf(rank))}
        colour={colourOf(warning, info)} onOpen={() => onOpen(kind)} />
    );
  });
}

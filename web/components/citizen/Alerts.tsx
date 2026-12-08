"use client";
// The official warnings for a place, right under its sign. Each opens its map.

import { useWords } from "../../lib/language";
import { adviceOf, colourOf, hasEnded, type Kind, KINDS, levelOf, worstFirst } from "../../lib/official";
import { stormKm } from "../../lib/storm";
import type { Info, OfficialWarning, Point } from "../../lib/types";
import Icon from "../Icon";
import { inColour } from "../ui";

type Props = { warnings: OfficialWarning[]; place: Point; info: Info; onOpen: (kind: Kind) => void };

export default function Alerts({ warnings, place, info, onOpen }: Props) {
  const { t } = useWords();
  return (
    <ul className="answers">
      {worstFirst(warnings).map((warning) => {
        const { kind, rank, url } = warning;
        const km = stormKm(warning, place);
        return (
          <li key={url}>
            <button className="pair" onClick={() => onOpen(kind)}>
              <span>
                <Icon name={kind} />
                <span>
                  <strong>{t(KINDS[kind].name)}</strong>
                  <small>{km !== null && t("About {km} km from here.", { km })} {t(adviceOf(warning))}</small>
                </span>
              </span>
              <strong style={inColour(colourOf(warning, info))}>{t(hasEnded(warning) ? "Ended" : levelOf(rank))}</strong>
            </button>
          </li>
        );
      })}
    </ul>
  );
}

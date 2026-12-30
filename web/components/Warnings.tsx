"use client";
// Every official warning in force, for a place or the whole country: landslides, floods and storms from the reports
// on the DMC's site, and the weather from the Department of Meteorology.

import { useWords } from "../lib/language";
import { adviceOf, type AreaNames, colourOf, DELAYED, KINDS, levelOf, titleOf, worstFirst } from "../lib/official";
import type { Info, MetWarning, OfficialWarning, Text, WarningBoard } from "../lib/types";
import Icon from "./Icon";
import MetWarningList from "./MetWarningList";
import { Drawer, Section } from "./ui";

type Props = {
  warnings: OfficialWarning[];
  met: MetWarning[];
  board: WarningBoard | null;
  info: Info | null;
  names?: AreaNames; // in the reader's language, where a warning's areas are listed
  folded?: boolean; // closed until it is wanted, where a place's warnings are already listed, unless something could not be read
  forOfficers?: boolean; // they see everything there is, and whether there is nothing
};

export default function Warnings({ warnings, met, board, info, names = (name) => name, folded = false, forOfficers = false }: Props) {
  const { t } = useWords();
  if (!board || !info) return null;
  const { unread, checked, delayed } = board;
  const none = warnings.length + met.length + unread.length === 0 && checked;
  if (none && !delayed && !forOfficers) return null;
  const words = (
    <>
      {none && forOfficers && <p>There are no official warnings out.</p>}
      {!checked && <p><strong>{t("We can't check for landslide, flood and storm warnings right now. Call 117 to ask.")}</strong></p>}
      {checked && delayed && <p>{t(DELAYED)}</p>}
      {worstFirst(warnings).map((warning) => <Warning key={warning.url} warning={warning} info={info} names={names} />)}
      {unread.map((report) => (
        <blockquote key={report.url}>
          <h3>{t("There is an official report we could not read")}</h3>
          <p><ReportLink url={report.url}>{report.title}</ReportLink></p>
        </blockquote>
      ))}
      <MetWarningList warnings={met} showAreas={forOfficers} />
    </>
  );
  const title = t("Warnings now");
  if (!folded) return <Section title={title}>{words}</Section>;
  return <Drawer title={title} open={unread.length > 0 || !checked}>{words}</Drawer>;
}

function Warning({ warning, info, names }: { warning: OfficialWarning; info: Info; names: AreaNames }) {
  const { t, time } = useWords();
  const { kind, river, text, unplaced } = warning;
  const where = [3, 2, 1].map((level) => ({
    level, areas: Object.keys(warning.areas).filter((name) => warning.areas[name] === level).map(names),
  })).filter(({ areas }) => areas.length > 0);
  return (
    <blockquote style={{ borderColor: colourOf(warning, info) }}>
      <h3><Icon name={kind} /> {titleOf(warning, t)}{river && `, ${t(river as Text)}`}</h3>
      <p><strong>{t(adviceOf(warning))}</strong></p>
      <details>
        <summary>{t("Read the full warning")}</summary>
        {where.map(({ level, areas }) => <p key={level}><strong>{t(levelOf(level))}:</strong> {areas.join(", ")}</p>)}
        {unplaced.length > 0 && <p>{t("Not on our map:")} {unplaced.join(", ")}</p>}
        {text && <p>{text}</p>}
        <p><ReportLink url={warning.url}>{t("Open the official report")}</ReportLink></p>
      </details>
      <small className="muted">{t("From the {source}, until {until}", { source: KINDS[kind].source, until: time(warning.until) })}</small>
    </blockquote>
  );
}

const ReportLink = ({ url, children }: { url: string; children: string }) =>
  <a href={url} target="_blank" rel="noreferrer">{children}</a>;

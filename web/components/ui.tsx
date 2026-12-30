"use client";
// Small pieces used on many screens.

import type { CSSProperties, ReactNode } from "react";
import { inkOn } from "../lib/colour";
import { LANGUAGES, useWords } from "../lib/language";
import type { Info, Severity, Text } from "../lib/types";

/** The app's name. */
export const Brand = () => <strong className="brand">DisasterLens</strong>;

/** The bar at the top: the app's name, and whatever the screen adds. */
export function TopBar({ children }: { children?: ReactNode }) {
  return <header className="topbar"><Brand />{children}</header>;
}

/** The way to the officer console, which asks for a key. */
export function OfficerLink() {
  const { t } = useWords();
  return <a className="officer-link" href="/officer/">{t("For DMC officers")}</a>;
}

/** A part of the page under a bold heading. */
export function Section({ title, id, children }: { title: string; id?: string; children: ReactNode }) {
  return <section className="section" id={id}><h2>{title}</h2>{children}</section>;
}

/** A part of the page that stays closed until it is wanted, unless it must be seen. */
export function Drawer({ title, open, children }: { title: string; open?: boolean; children: ReactNode }) {
  return <details className="section drawer" open={open}><summary><h2>{title}</h2></summary>{children}</details>;
}

/** Move the page to a part of it. */
export const goTo = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: "smooth" });

/** A button that moves the page to another part of it. */
export function GoTo({ id, className, children }: { id: string; className?: string; children: ReactNode }) {
  return <button className={className} onClick={() => goTo(id)}>{children}</button>;
}

/** "Working…" while busy, the error if something failed, else nothing. */
export function Status({ busy = false, error }: { busy?: boolean; error: string }) {
  const { t } = useWords();
  if (busy) return <p className="muted" role="status">{t("Working…")}</p>;
  if (error) return <p className="error" role="alert">{t(error as Text)}</p>;
  return null;
}

/** What happens to anything a person sends to the AI. */
export function PrivacyNote() {
  const { t } = useWords();
  return (
    <p className="muted">
      {t("Officers and Google's Gemini AI can read what you send here, and Google may use it to improve its products. Leave out names, phone numbers and other private details.")}
    </p>
  );
}

/** Where the rain forecast comes from, which its licence asks us to say. */
export function RainCredit() {
  const { t } = useWords();
  return (
    <p className="muted">
      {t("The rain is added up from this forecast:")} <a href="https://www.met.no/en">MET Norway</a> (
      <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>).{" "}
      {t("This is a computer estimate, not an official warning.")}
    </p>
  );
}

/** Fills a box with a warning level's colour, with words in black or white on it. */
export const inColour = (colour: string): CSSProperties => ({ background: colour, color: inkOn(colour) });

/** A warning level as a coloured label. */
export function Badge({ severity }: { severity: Severity }) {
  const { t } = useWords();
  return <span className="badge" style={inColour(severity.colour)}>{t(severity.label)}</span>;
}

/** A row of buttons, one of which is chosen. */
export function Tabs<T extends string>({ tabs, active, onChange, disabled, before }: {
  tabs: Record<T, string>;
  active: T;
  onChange: (tab: T) => void;
  disabled?: (tab: T) => boolean;
  before?: (tab: T) => ReactNode; // a picture before its name
}) {
  const { t } = useWords();
  return (
    <div className="tabs">
      {(Object.keys(tabs) as T[]).map((tab) => (
        <button key={tab} aria-pressed={tab === active} disabled={disabled?.(tab)} onClick={() => onChange(tab)}>
          {before?.(tab)} {t(tabs[tab] as Text)}
        </button>
      ))}
    </div>
  );
}

/** The three languages, each in its own letters. */
export function LanguageChoice() {
  const { language, choose } = useWords();
  return <Tabs tabs={LANGUAGES} active={language} onChange={choose} />;
}

/** The emergency numbers, always on screen. */
export function Hotlines({ hotlines }: { hotlines?: Info["hotlines"] }) {
  const { t } = useWords();
  return (
    <footer className="hotlines">
      <a href="/emergency.html" className="sos"><strong>SOS</strong></a>
      {hotlines?.map(({ number, name }) => (
        <a key={number} href={`tel:${number}`}><strong>{number}</strong> <span>{t(name)}</span></a>
      ))}
    </footer>
  );
}

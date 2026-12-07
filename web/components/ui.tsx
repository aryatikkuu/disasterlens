"use client";
// Small pieces used on both screens.

import type { CSSProperties, ReactNode } from "react";
import { useWords } from "../lib/language";
import type { Info, Severity, Text } from "../lib/types";

/** "Working…" while busy, the error if something failed, else nothing. */
export function Status({ busy, error }: { busy: boolean; error: string }) {
  const { t } = useWords();
  if (busy) return <p className="muted">{t("Working…")}</p>;
  if (error) return <p className="error">{t(error as Text)}</p>;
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

/** A warning level as a coloured label. */
export function Badge({ severity }: { severity: Severity }) {
  const { t } = useWords();
  return (
    <span className="badge" style={{ background: severity.colour }}>
      {t(severity.label)}
    </span>
  );
}

/** The answer in a few big words, in its warning level's colour. */
export function Headline({ severity, children }: { severity: Severity; children: ReactNode }) {
  return (
    <p className="headline" style={{ "--level": severity.colour } as CSSProperties}>
      <Badge severity={severity} /> {children}
    </p>
  );
}

/** One thing on the map: a dot, a shaded area, or an emoji icon. */
export type LegendItem = { label: string; colour?: string; area?: boolean; icon?: string };

/** What each mark on the map means, in plain words. */
export function Legend({ items }: { items: LegendItem[] }) {
  const { t } = useWords();
  return (
    <div className="legend">
      <strong>{t("On the map:")}</strong>
      {items.map(({ label, colour, area, icon }) => (
        <span key={label}>
          {icon ?? <i className={area ? "area" : undefined} style={{ background: colour }} />} {label}
        </span>
      ))}
    </div>
  );
}

/** A row of tab buttons. */
export function Tabs<T extends string>({ tabs, active, onChange }: {
  tabs: Record<T, string>;
  active: T;
  onChange: (tab: T) => void;
}) {
  const { t } = useWords();
  return (
    <nav className="tabs">
      {(Object.keys(tabs) as T[]).map((tab) => (
        <button key={tab} className={tab === active ? "active" : ""} onClick={() => onChange(tab)}>
          {t(tabs[tab] as Text)}
        </button>
      ))}
    </nav>
  );
}

/** The emergency numbers, always on screen. */
export function Hotlines({ hotlines }: { hotlines?: Info["hotlines"] }) {
  const { t } = useWords();
  if (!hotlines) return null;
  return (
    <footer className="hotlines">
      {hotlines.map(({ number, name }) => (
        <a key={number} href={`tel:${number}`}>
          <strong>{number}</strong> {t(name)}
        </a>
      ))}
    </footer>
  );
}

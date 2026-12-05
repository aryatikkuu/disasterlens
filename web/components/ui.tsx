"use client";
// Small pieces used on both screens.

import type { Info, Severity } from "../lib/types";

/** "Working…" while busy, the error if something failed, else nothing. */
export function Status({ busy, error }: { busy: boolean; error: string }) {
  if (busy) return <p className="muted">Working…</p>;
  if (error) return <p className="error">{error}</p>;
  return null;
}

/** A warning level as a coloured label. */
export function Badge({ severity }: { severity: Severity }) {
  return (
    <span className="badge" style={{ background: severity.colour }}>
      {severity.label}
    </span>
  );
}

/** What each marker colour means. */
export function Legend({ items }: { items: { label: string; colour: string }[] }) {
  return (
    <div className="legend">
      {items.map(({ label, colour }) => (
        <span key={label}>
          <i style={{ background: colour }} /> {label}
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
  return (
    <nav className="tabs">
      {(Object.keys(tabs) as T[]).map((tab) => (
        <button key={tab} className={tab === active ? "active" : ""} onClick={() => onChange(tab)}>
          {tabs[tab]}
        </button>
      ))}
    </nav>
  );
}

/** The emergency numbers, always on screen. */
export function Hotlines({ hotlines }: { hotlines?: Info["hotlines"] }) {
  if (!hotlines) return null;
  return (
    <footer className="hotlines">
      {hotlines.map(({ number, name }) => (
        <a key={number} href={`tel:${number}`}>
          <strong>{number}</strong> {name}
        </a>
      ))}
    </footer>
  );
}

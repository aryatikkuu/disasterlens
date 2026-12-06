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

/** One thing on the map: a dot, a shaded area, or an emoji icon. */
export type LegendItem = { label: string; colour?: string; area?: boolean; icon?: string };

/** What each mark on the map means, in plain words. */
export function Legend({ items }: { items: LegendItem[] }) {
  return (
    <div className="legend">
      <strong>On the map:</strong>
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

// The place being looked at. It is kept in the page's address (…/#7.2906,80.6337), so the back button works
// and the link can be sent to family.

import { useMemo, useSyncExternalStore } from "react";
import type { Place, Point } from "./types";

const COUNTRY = "sri-lanka";
const LAST_PLACE = "disasterlens-place"; // kept on this phone only

/** A place, the whole country, or null while nothing is chosen yet. */
type Spot = Point | typeof COUNTRY | null;

export function useSpot(): Spot {
  const hash = useSyncExternalStore(onHashChange, () => window.location.hash, () => "");
  return useMemo(() => read(hash.slice(1)), [hash]);
}

export const showPlace = ({ lat, lon }: Point) => goTo(`${lat.toFixed(4)},${lon.toFixed(4)}`);
export const showCountry = () => goTo(COUNTRY);
export const choosePlace = () => goTo("");

/** The place looked at last time, to offer it first next time. */
export function lastPlace(): Place | null {
  const saved = localStorage.getItem(LAST_PLACE);
  return saved ? JSON.parse(saved) : null;
}

export const rememberPlace = (place: Place) => localStorage.setItem(LAST_PLACE, JSON.stringify(place));

function goTo(hash: string) {
  window.location.hash = hash;
}

function read(hash: string): Spot {
  if (hash === COUNTRY) return hash;
  const [lat, lon] = hash.split(",").map(Number);
  return lat && lon ? { lat, lon } : null;
}

function onHashChange(changed: () => void) {
  window.addEventListener("hashchange", changed);
  return () => window.removeEventListener("hashchange", changed);
}

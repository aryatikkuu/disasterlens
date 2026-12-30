// Hospitals, police and fire stations near the picked place.

import type { IconName } from "./icons";
import type { Words } from "./language";
import type { MapLayer } from "./map";
import type { HelpPlace, Text } from "./types";

const ICON_OF: Record<string, IconName> = { Hospital: "hospital", Police: "police", "Fire station": "fire" };

export const helpIcon = (help: HelpPlace): IconName => ICON_OF[help.kind] ?? "hospital";

/** Each one's icon on the map, and what each icon means. */
export function helpLayer(places: HelpPlace[] | null, t: Words["t"]): MapLayer {
  const found = places ?? [];
  const kinds = new Map(found.map((help) => [help.kind, helpIcon(help)]));
  return {
    markers: found.map((help) => ({
      id: `help-${help.name}-${help.lat}`,
      lat: help.lat,
      lon: help.lon,
      icon: helpIcon(help),
      label: `${t(help.kind)}${help.name === help.kind ? "" : `: ${t(help.name as Text)}`} (${t("{km} km", { km: help.distance_km })})`,
    })),
    legend: [...kinds].map(([kind, icon]) => ({ label: t(kind), icon })),
  };
}

"use client";

import { useAction } from "../lib/hooks";
import { useWords } from "../lib/language";
import type { Point } from "../lib/types";
import Icon from "./Icon";
import { Status } from "./ui";

type Props = { onFound: (point: Point) => void; iconOnly?: boolean };

/** A button that finds where the person is now, from their phone. */
export default function LocateButton({ onFound, iconOnly = false }: Props) {
  const { t } = useWords();
  const { busy, error, run } = useAction(async () => onFound(await whereAmI()));
  const label = t("Use my location");
  return (
    <>
      <button className="main" disabled={busy} aria-label={label} onClick={() => run()}>
        <Icon name="locate" /> {!iconOnly && label}
      </button>
      <Status busy={busy} error={error} />
    </>
  );
}

async function whereAmI(): Promise<Point> {
  try {
    const { coords } = await new Promise<GeolocationPosition>((found, failed) =>
      navigator.geolocation.getCurrentPosition(found, failed, { timeout: 15_000 }));
    return { lat: coords.latitude, lon: coords.longitude };
  } catch {
    throw new Error("We couldn't find where you are. Type your town or village instead.");
  }
}

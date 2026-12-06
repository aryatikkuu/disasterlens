"use client";
// Send a photo of flooding, or an SOS, from the picked place. Officers see it on their map.

import { useState } from "react";
import { api } from "../../lib/api";
import { useAction } from "../../lib/hooks";
import { useWords } from "../../lib/language";
import type { Point } from "../../lib/types";
import { Status } from "../ui";

const PHOTO_SIZE = 800; // pixels on the longest side, so reports stay small on slow networks

type Props = { point: Point };

export default function ReportForm({ point }: Props) {
  const { t } = useWords();
  const [text, setText] = useState("");
  const [sos, setSos] = useState(false);
  const [people, setPeople] = useState("");
  const [photo, setPhoto] = useState<string | null>(null);
  const send = useAction(() =>
    api.report({ ...point, text, sos, people: people ? Number(people) : null, photo }),
  );

  if (send.result) {
    return (
      <div className="stack">
        <p>{t("Sent. Officers can see your report now.")}</p>
        {send.result.check && <p className="muted">{t("Photo check: {summary}", { summary: send.result.check.summary })}</p>}
        <p>{t("If anyone is in danger right now, also call the numbers below.")}</p>
      </div>
    );
  }

  return (
    <div className="stack">
      <p className="muted">{t("Your report is placed where you tapped on the map. No name or number is collected.")}</p>
      <label className="row">
        <input type="checkbox" checked={sos} onChange={(event) => setSos(event.target.checked)} />
        {t("SOS: we need rescue")}
      </label>
      {sos && (
        <input type="number" min={1} value={people} onChange={(event) => setPeople(event.target.value)} placeholder={t("How many people?")} />
      )}
      <textarea value={text} onChange={(event) => setText(event.target.value)} placeholder={t("What do you see?")} rows={2} />
      <input type="file" accept="image/*" capture="environment" onChange={async (event) => {
        const file = event.target.files?.[0];
        setPhoto(file ? await shrink(file) : null);
      }} />
      {photo && <img src={photo} alt={t("Your photo")} className="thumb" />}
      <button disabled={send.busy || (!text && !photo && !sos)} onClick={() => send.run()}>{t("Send report")}</button>
      <Status busy={send.busy} error={send.error} />
    </div>
  );
}

/** Resize a photo to a small JPEG data URL. */
async function shrink(file: File): Promise<string> {
  const image = await createImageBitmap(file);
  const scale = Math.min(1, PHOTO_SIZE / Math.max(image.width, image.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(image.width * scale);
  canvas.height = Math.round(image.height * scale);
  canvas.getContext("2d")?.drawImage(image, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL("image/jpeg", 0.7);
}

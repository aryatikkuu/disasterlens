"use client";
// Send a photo of flooding, or an SOS, from the picked place. Officers see it on their map, and the sender
// sees when one has.

import { useEffect, useState } from "react";
import VoiceField from "./VoiceField";
import { api } from "../../lib/api";
import { useAction } from "../../lib/hooks";
import { useWords } from "../../lib/language";
import type { Point } from "../../lib/types";
import { Status } from "../ui";

const PHOTO_SIZE = 800; // pixels on the longest side, so reports stay small on slow networks
export const SENT = "disasterlens-report"; // the last report's id, for this browser tab only
const CHECK_MS = 30_000;

type Props = { point: Point; initial: string; rescue: boolean; onClose: (draft: string) => void; onSent: (id: string, summary?: string) => void };

export default function ReportForm({ point, initial, rescue, onClose, onSent }: Props) {
  const { t } = useWords();
  const [listening, setListening] = useState(false);
  const [text, setText] = useState(initial);
  const [sos, setSos] = useState(rescue);
  const [people, setPeople] = useState("");
  const [photo, setPhoto] = useState<string | null>(null);
  const [preparing, setPreparing] = useState(false);
  const [photoError, setPhotoError] = useState(false);
  const invalidCount = !!people && (!Number.isInteger(+people) || +people < 1 || +people > 500);
  const send = useAction(async () => {
    const report = await api.report({ ...point, text, sos, people: people ? Number(people) : null, photo });
    try {
      sessionStorage.setItem(SENT, report.id);
    } catch {
      // Storage can be blocked. Never turn a successful submission into a retry.
    }
    onSent(report.id, report.check?.summary);
    return report;
  });

  const blocked = listening || send.busy || preparing;
  return (
    <div className="stack">
      <strong role="status">{t("Where is the water and how deep is it? Does anyone need rescue?")}</strong>
      <p>{t("If anyone is in danger right now, also call the numbers below.")}</p>
      <p className="muted">{t("Independent demo. Reports go to the app dashboard. No dispatch. Use SOS for real emergency numbers.")}</p>
      <p>{t("Report location")} · {point.lat.toFixed(4)}, {point.lon.toFixed(4)}</p>
      <label className="row">
        <input disabled={send.busy} type="checkbox" checked={sos} onChange={(event) => { setSos(event.target.checked); setPeople(""); }} />
        {t("SOS: we need rescue")}
      </label>
      {sos && (
        <label className="row">
          {t("How many people?")}
          <input disabled={send.busy} aria-invalid={invalidCount} type="number" min={1} max={500} value={people} onChange={(event) => setPeople(event.target.value)} />
        </label>
      )}
      {invalidCount && <small role="alert">{t("How many people?")} 1–500</small>}
      <VoiceField value={text} onChange={setText} disabled={send.busy}
        listening={listening} setListening={setListening} placeholder={t("What do you see?")} />
      {text.length > 500 && <p role="alert">{text.length} / 500</p>}
      {photo && <div className="row">
        <img src={photo} alt={t("Your photo")} className="thumb" />
        <button disabled={send.busy || preparing} onClick={() => setPhoto(null)}>{t("Remove photo")}</button>
      </div>}
      <label className="button">
        {t("Add a photo")}
        <input disabled={send.busy || preparing} type="file" accept="image/*" capture="environment" onChange={async (event) => {
          const file = event.target.files?.[0];
          if (!file) return;
          event.target.value = "";
          setPreparing(true);
          setPhotoError(false);
          setPhoto(null);
          try {
            setPhoto(await shrink(file));
          } catch {
            setPhotoError(true);
          } finally {
            setPreparing(false);
          }
        }} />
      </label>
      <p className="muted">{t("Google's Gemini AI checks photos you send, and Google may use them to improve its products.")}</p>
      {photoError && <p role="alert">{t("Photo unavailable. Try another image or send without it.")}</p>}
      <button className="main" disabled={blocked || text.length > 500 || invalidCount || (!text.trim() && !photo && !sos)} onClick={() => send.run()}>{t("Send report")}</button>
      <button disabled={blocked} onClick={() => onClose(text)}>{t("Back to message")}</button>
      <Status busy={send.busy || preparing} error={send.error} />
    </div>
  );
}

/** A report that was sent, and whether an officer has seen it yet. */
export function SentReport({ id, photoCheck, onDismiss }: { id: string; photoCheck?: string; onDismiss: () => void }) {
  const { t } = useWords();
  const { result, error, run } = useAction(api.reportSeen);

  useEffect(() => {
    run(id);
    const timer = setInterval(() => run(id), CHECK_MS);
    return () => clearInterval(timer);
  }, [id, run]);

  return (
    <div className="stack card" aria-live="polite">
      <strong>{t("Last report in this tab")}</strong>
      {error
        ? <Status error={error} />
        : <p><strong>{t(result?.seen ? "Viewed in the app. No emergency service notified." : "Saved in the app. No emergency service notified.")}</strong></p>}
      {photoCheck && <p className="muted">{t("Photo check: {summary}", { summary: photoCheck })}</p>}
      <p>{t("If anyone is in danger right now, also call the numbers below.")}</p>
      <button onClick={onDismiss}>{t("Dismiss report status")}</button>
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
  image.close();
  return canvas.toDataURL("image/jpeg", 0.7);
}

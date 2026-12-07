"use client";
// Send a photo of flooding, or an SOS, from the picked place. Officers see it on their map, and the sender
// sees when one has.

import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useAction } from "../../lib/hooks";
import { useWords } from "../../lib/language";
import type { Point } from "../../lib/types";
import { Status } from "../ui";

const PHOTO_SIZE = 800; // pixels on the longest side, so reports stay small on slow networks
const SENT = "disasterlens-report"; // the last report's id, for this browser tab only
const CHECK_MS = 30_000;

type Props = { point: Point };

export default function ReportForm({ point }: Props) {
  const { t } = useWords();
  const [text, setText] = useState("");
  const [sos, setSos] = useState(false);
  const [people, setPeople] = useState("");
  const [photo, setPhoto] = useState<string | null>(null);
  const [sentId, setSentId] = useState(() => sessionStorage.getItem(SENT));
  const send = useAction(async () => {
    const report = await api.report({ ...point, text, sos, people: people ? Number(people) : null, photo });
    sessionStorage.setItem(SENT, report.id);
    setSentId(report.id);
    return report;
  });

  const again = () => {
    sessionStorage.removeItem(SENT);
    setSentId(null);
    send.setResult(null);
  };

  if (sentId) return <SentReport id={sentId} photoCheck={send.result?.check?.summary} onAgain={again} />;

  return (
    <div className="stack">
      <p className="muted">{t("This is sent for the place you chose. No name or number is collected.")}</p>
      <label className="row">
        <input type="checkbox" checked={sos} onChange={(event) => setSos(event.target.checked)} />
        {t("SOS: we need rescue")}
      </label>
      {sos && (
        <label className="row">
          {t("How many people?")}
          <input type="number" min={1} value={people} onChange={(event) => setPeople(event.target.value)} />
        </label>
      )}
      <textarea value={text} onChange={(event) => setText(event.target.value)} placeholder={t("What do you see?")} rows={2} />
      {photo && <img src={photo} alt={t("Your photo")} className="thumb" />}
      <label className="button">
        {t("Add a photo")}
        <input type="file" accept="image/*" capture="environment" onChange={async (event) => {
          const file = event.target.files?.[0];
          setPhoto(file ? await shrink(file) : null);
        }} />
      </label>
      <p className="muted">{t("Google's Gemini AI checks photos you send, and Google may use them to improve its products.")}</p>
      <button className="main" disabled={send.busy || (!text && !photo && !sos)} onClick={() => send.run()}>{t("Send report")}</button>
      <Status busy={send.busy} error={send.error} />
    </div>
  );
}

/** A report that was sent, and whether an officer has seen it yet. */
function SentReport({ id, photoCheck, onAgain }: { id: string; photoCheck?: string; onAgain: () => void }) {
  const { t } = useWords();
  const { result, error, run } = useAction(api.reportSeen);

  useEffect(() => {
    run(id);
    const timer = setInterval(() => run(id), CHECK_MS);
    return () => clearInterval(timer);
  }, [id, run]);

  return (
    <div className="stack">
      {error
        ? <Status error={error} />
        : <p><strong>{t(result?.seen ? "An officer has seen your report." : "Sent. Officers can see your report now.")}</strong></p>}
      {photoCheck && <p className="muted">{t("Photo check: {summary}", { summary: photoCheck })}</p>}
      <p>{t("If anyone is in danger right now, also call the numbers below.")}</p>
      <button onClick={onAgain}>{t("Send another report")}</button>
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

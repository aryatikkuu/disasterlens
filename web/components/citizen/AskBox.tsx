"use client";
// Ask a question by typing or by voice note. Answers come from the ADK assistant.

import { useState } from "react";
import { api } from "../../lib/api";
import { useAction } from "../../lib/hooks";
import { useWords } from "../../lib/language";
import type { Point } from "../../lib/types";
import Icon from "../Icon";
import { PrivacyNote, Status } from "../ui";
import ListenButton from "./ListenButton";

type Props = { point: Point };
type Message = { question: string; answer: string };

export default function AskBox({ point }: Props) {
  const { language, t } = useWords();
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const ask = useAction(async (text: string, voice?: Blob) => {
    const form = new FormData();
    Object.entries({ session_id: sessionId(), lat: point.lat, lon: point.lon, language, question: text })
      .forEach(([key, value]) => form.append(key, String(value)));
    if (voice) form.append("audio", voice, "question.webm");
    const { answer } = await api.ask(form);
    setMessages((previous) => [...previous, { question: text || t("(voice note)"), answer }]);
    setQuestion("");
  });
  const recorder = useRecorder((voice) => ask.run("", voice));

  return (
    <div className="stack">
      {messages.map((message, i) => (
        <div key={i} className="stack">
          <p><strong>{message.question}</strong></p>
          <p className="answer">{message.answer}</p>
          <div className="row"><ListenButton text={message.answer} /></div>
        </div>
      ))}
      <textarea
        value={question}
        onChange={(event) => setQuestion(event.target.value)}
        placeholder={t("e.g. Is it safe to stay home tonight?")}
        aria-label={t("Ask a question")}
        rows={2}
      />
      <div className="row">
        <button className="main" disabled={!question.trim() || ask.busy} onClick={() => ask.run(question)}>{t("Ask")}</button>
        <button disabled={ask.busy} onClick={recorder.recording ? recorder.stop : recorder.start}>
          <Icon name="speak" /> {recorder.recording ? t("Stop and send") : t("Record a voice note")}
        </button>
      </div>
      <Status busy={ask.busy} error={ask.error || recorder.error} />
      <PrivacyNote />
    </div>
  );
}

/** One random id per browser tab, so the assistant remembers the conversation without a login. */
function sessionId(): string {
  let id = sessionStorage.getItem("disasterlens-session");
  if (!id) {
    id = crypto.randomUUID();
    sessionStorage.setItem("disasterlens-session", id);
  }
  return id;
}

/** Record from the microphone; `onDone` gets the audio when recording stops. */
function useRecorder(onDone: (voice: Blob) => void) {
  const [recorder, setRecorder] = useState<MediaRecorder | null>(null);
  const [error, setError] = useState("");

  const start = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const media = new MediaRecorder(stream);
      const chunks: Blob[] = [];
      media.ondataavailable = (event) => chunks.push(event.data);
      media.onstop = () => {
        stream.getTracks().forEach((track) => track.stop());
        onDone(new Blob(chunks, { type: media.mimeType }));
      };
      media.start();
      setRecorder(media);
      setError("");
    } catch {
      setError("The microphone could not be opened.");
    }
  };

  const stop = () => {
    recorder?.stop();
    setRecorder(null);
  };

  return { recording: recorder !== null, start, stop, error };
}

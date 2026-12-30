"use client";

import { type ReactNode, useEffect, useRef, useState } from "react";
import { useWords } from "../../lib/language";
import Icon from "../Icon";

type Recognition = {
  lang: string;
  continuous: boolean;
  start(): void;
  stop(): void;
  abort(): void;
  onresult?: (event: { results: SpeechRecognitionResultList }) => void;
  onerror?: () => void;
  onend?: () => void;
};
type Engine = new () => Recognition;

type Props = {
  answer?: string;
  children?: ReactNode;
  value: string;
  onChange: (value: string) => void;
  placeholder: string;
  disabled: boolean;
  listening: boolean;
  setListening: (active: boolean) => void;
};

export default function VoiceField({ children, answer, value, onChange, placeholder, disabled, listening, setListening }: Props) {
  const { language, t } = useWords();
  const field = useRef<HTMLTextAreaElement>(null);
  const current = useRef<Recognition | null>(null);
  const undo = useRef<{ before: string; after: string } | null>(null);
  const [notice, setNotice] = useState("");
  const [failed, setFailed] = useState(false);

  useEffect(() => () => {
    const session = current.current;
    current.current = null;
    session?.abort();
    window.speechSynthesis?.cancel();
    setListening(false);
  }, [language, setListening]);

  function dictate() {
    const browser = window as Window & { SpeechRecognition?: Engine; webkitSpeechRecognition?: Engine };
    const Engine = browser.SpeechRecognition ?? browser.webkitSpeechRecognition;
    if (!Engine || !field.current) return setFailed(true);
    const { selectionStart: start, selectionEnd: end } = field.current;
    setFailed(false);
    setNotice("");
    window.speechSynthesis?.cancel();
    try {
      const session = new Engine();
      current.current = session;
      session.lang = { en: "en-US", si: "si-LK", ta: "ta-LK" }[language];
      session.continuous = true;
      let received = false;
      let processed = 0;
      let draft = value;
      let from = start, to = end;
      const finish = () => {
        if (current.current !== session) return;
        current.current = null;
        setListening(false);
        setFailed(!received);
      };
      session.onerror = session.onend = finish;
      session.onresult = ({ results }) => {
        if (current.current !== session) return;
        // Continuous recognition repeats previous results. Apply each final phrase once.
        for (; processed < results.length; processed++) {
          if (results[processed].isFinal === false) break;
          const words = results[processed][0].transcript.trim();
          if (!words) continue;
          received = true;
          const command = words.toLowerCase().replace(/[.!?,。]+$/u, "").trim();
          if (["stop listening", "නවත්වන්න", "நிறுத்து"].includes(command)) {
            session.stop();
            return;
          }
          if (["read my answer aloud", "read my answer", "read my answer out loud",
               "පිළිතුර කියවන්න", "பதிலைப் படி"].includes(command)) {
            finish();
            session.abort();
            if (!answer || !window.speechSynthesis) {
              setNotice(t("No answer available to read."));
              return;
            }
            const speech = new SpeechSynthesisUtterance(answer);
            speech.lang = session.lang;
            speech.onerror = () => setNotice(t("No answer available to read."));
            window.speechSynthesis.speak(speech);
            return;
          }
          if (["delete that", "ඒක මකන්න", "அதை நீக்கு"].includes(command)) {
            if (from !== to) {
              draft = draft.slice(0, from) + draft.slice(to);
              undo.current = null;
            } else if (undo.current?.after === draft) {
              draft = undo.current.before;
              undo.current = null;

            } else {
              draft = draft.trimEnd().replace(/\S+$/, "").trimEnd();
            }
            from = to = draft.length;
          } else {
            const left = draft.slice(0, from);
            const right = draft.slice(to);
            const prefix = left + (/\S$/.test(left) ? " " : "") + words;
            const after = prefix + (/^[\p{L}\p{N}]/u.test(right) ? " " : "") + right;
            undo.current = { before: draft, after };
            draft = after;
            from = to = prefix.length;
          }
          onChange(draft);
        }
        requestAnimationFrame(() => {
          field.current?.focus();
          field.current?.setSelectionRange(from, to);
        });
      };
      setListening(true);
      session.start();
    } catch {
      current.current = null;
      setListening(false);
      setFailed(true);
    }
  }

  return (
    <>
      <textarea ref={field} value={value} disabled={disabled} readOnly={listening}
        onChange={event => { undo.current = null; onChange(event.target.value); }} placeholder={placeholder} aria-label={placeholder} rows={3} />
      <div className="row voice-actions">
        <button disabled={disabled} aria-pressed={listening} onClick={() => listening ? current.current?.stop() : dictate()}>
          <Icon name="speak" /> {listening ? t("Listening… Stop") : t("Dictate")}
        </button>
        {children}
      </div>
      <span className="muted" role="status">{failed
          ? t("Voice unavailable. Check microphone access or type here.")
          : t("Select text to replace it by voice. Your browser may send audio for transcription.")}</span>
      <small>{t("Say “delete that” or “stop listening”.")} {answer && t("Say “read my answer aloud”.")}</small>
      {notice && <p role="status">{notice}</p>}
    </>
  );
}

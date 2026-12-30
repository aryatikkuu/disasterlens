"use client";

import { useEffect, useState } from "react";
import ReportForm, { SENT, SentReport } from "./ReportForm";
import RumourCheck from "./RumourCheck";
import VoiceField from "./VoiceField";
import { api } from "../../lib/api";
import { useAction } from "../../lib/hooks";
import { useWords } from "../../lib/language";
import type { Point, RumourVerdict } from "../../lib/types";
import { PrivacyNote, Status } from "../ui";
import ListenButton from "./ListenButton";

type Message = { question: string; answer: string | RumourVerdict };
type Receipt = { id: string; summary?: string };

export default function AskBox({ point }: { point: Point }) {
  const { language, t } = useWords();
  const [listening, setListening] = useState(false);
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [report, setReport] = useState<{ rescue: boolean } | null>(null);
  const [receipt, setReceipt] = useState<Receipt | null>(null);

  useEffect(() => {
    try {
      const id = sessionStorage.getItem(SENT);
      if (id) setReceipt({ id });
    } catch {
      // The composer still works without session storage.
    }
  }, []);

  function dismiss() {
    setReceipt(null);
    try { sessionStorage.removeItem(SENT); } catch { /* Storage disabled */ }
  }

  const latest = messages[messages.length - 1];
  const ask = useAction(async (text: string) => {
    const reply = await api.message({ ...point, language, question: text, session_id: sessionId() });
    if (reply.kind === "report") {
      setReport(reply);
      return;
    }
    const answer = reply.kind === "question" ? reply.answer : reply.result;
    setMessages(previous => [...previous, { question: text, answer }]);
    setQuestion("");
  });

  function openDraft() {
    setQuestion(question.trim() ? question : latest?.question ?? "");
    setReport({ rescue: false });
  }

  return (
    <div className="stack composer">
      {messages.map((message, i) => (
        <div key={i} className="stack">
          <p><strong>{message.question}</strong></p>
          {typeof message.answer === "string" ? (
            <>
              <p className="answer">{message.answer}</p>
              <div className="row"><ListenButton text={message.answer} /></div>
            </>
          ) : <RumourCheck result={message.answer} />}
        </div>
      ))}
      {report ? (
        <ReportForm point={point} initial={question} rescue={report.rescue}
          onSent={(id, summary) => { setReceipt({ id, summary }); setQuestion(""); setReport(null); }}
          onClose={draft => { setQuestion(draft); setReport(null); }} />
      ) : (
        <>
          <VoiceField answer={typeof latest?.answer === "string" ? latest.answer : latest?.answer.explanation}
            value={question} onChange={setQuestion} disabled={ask.busy}
            listening={listening} setListening={setListening}
            placeholder={t("Ask a question, check a claim or describe flooding")}>
            <button className="main" disabled={!question.trim() || question.length > 500 || listening || ask.busy}
              onClick={() => ask.run(question.trim())}>{t("Send")}</button>
          </VoiceField>
          {question.length > 500 && <p role="alert">{question.length} / 500</p>}
          <Status busy={ask.busy} error={ask.error} />
          <button className="draft-link" disabled={listening || ask.busy} onClick={openDraft}>
            {t("Open report draft")}
          </button>
          <small>
            {t("Independent demo. Reports go to the app dashboard. No dispatch. Use SOS for real emergency numbers.")}{" "}
            {t("Send may share text with Gemini. Open a report draft to skip AI routing.")}
          </small>
          <details>
            <summary>{t("How your message is used")}</summary>
            <PrivacyNote />
          </details>
        </>
      )}
      {receipt && <SentReport key={receipt.id} id={receipt.id} photoCheck={receipt.summary} onDismiss={dismiss} />}
    </div>
  );
}

// Keep a per-tab conversation ID even when the browser blocks storage.
let memoryId: string | undefined;
function sessionId(): string {
  const key = "disasterlens-session";
  try {
    const saved = sessionStorage.getItem(key);
    if (saved) return saved;
    memoryId ??= crypto.randomUUID();
    sessionStorage.setItem(key, memoryId);
    return memoryId;
  } catch {
    return memoryId ??= crypto.randomUUID();
  }
}

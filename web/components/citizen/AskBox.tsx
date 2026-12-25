"use client";
// Ask a question by typing or dictation. Answers come from the ADK assistant.

import { useState } from "react";
import ReportForm from "./ReportForm";
import RumourCheck from "./RumourCheck";
import VoiceField from "./VoiceField";
import { api } from "../../lib/api";
import { useAction } from "../../lib/hooks";
import { useWords } from "../../lib/language";
import type { Point, RumourVerdict } from "../../lib/types";
import { PrivacyNote, Status } from "../ui";
import ListenButton from "./ListenButton";

type Props = { point: Point };
type Message = { question: string; answer: string | RumourVerdict };

export default function AskBox({ point }: Props) {
  const { language, t } = useWords();
  const [listening, setListening] = useState(false);
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [report, setReport] = useState<{ rescue: boolean } | null>(null);
  const latest = messages[messages.length - 1]?.answer;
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

  return (
    <div className="stack">
      {messages.map((message, i) => (
        <div key={i} className="stack">
          <p><strong>{message.question}</strong></p>
          {typeof message.answer === "string" ? <>
          <p className="answer">{message.answer}</p>
          <div className="row"><ListenButton text={message.answer} /></div>
          </> : <RumourCheck result={message.answer} />}
        </div>
      ))}
      {report ? <ReportForm point={point} initial={question} rescue={report.rescue}
        onClose={draft => { setQuestion(draft); setReport(null); }} /> : <>
      <VoiceField answer={typeof latest === "string" ? latest : latest?.explanation} value={question} onChange={setQuestion} disabled={ask.busy}
        listening={listening} setListening={setListening} placeholder={t("Ask a question, check a claim or describe flooding")} />
      <div className="row">
        <button className="main" disabled={!question.trim() || question.length > 500 || listening || ask.busy} onClick={() => ask.run(question.trim())}>{t("Send")}</button>
      </div>
      {question.length > 500 && <p role="alert">{question.length} / 500</p>}
      <Status busy={ask.busy} error={ask.error} />
      <p className="muted">{t("Independent demo. Reports go to the app dashboard. No dispatch. Use SOS for real emergency numbers.")}</p>
      <PrivacyNote />
      </>}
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

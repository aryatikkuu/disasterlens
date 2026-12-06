"use client";
// What people are asking and the rumours they check, sorted by Gemini, each with a button to draft an answer.

import { api } from "../../lib/api";
import { useAction } from "../../lib/hooks";
import type { Topic } from "../../lib/types";
import { Status } from "../ui";

export default function TopicList({ onDrafted }: { onDrafted: () => void }) {
  const topics = useAction(api.officer.topics);
  const draft = useAction(async (topic: Topic) => {
    await api.officer.answer({ topic, note: "" });
    onDrafted();
  });

  return (
    <div className="stack">
      <p className="muted">
        Gemini sorts the questions and rumours people sent in the last 48 hours. An answer reaches them only after you approve it.
      </p>
      <button disabled={topics.busy} onClick={() => topics.run()}>See what people are asking</button>
      <Status busy={topics.busy || draft.busy} error={topics.error || draft.error} />
      {topics.result?.length === 0 && <p className="muted">Nobody has asked anything.</p>}
      {topics.result?.map((topic) => (
        <div key={topic.question} className="card stack">
          <strong>{topic.question}</strong>
          <details>
            <summary>Messages: {topic.messages.length}</summary>
            <ul>{topic.messages.map((message, i) => <li key={i}>{message}</li>)}</ul>
          </details>
          <button disabled={draft.busy} onClick={() => draft.run(topic)}>Draft an answer</button>
        </div>
      ))}
    </div>
  );
}

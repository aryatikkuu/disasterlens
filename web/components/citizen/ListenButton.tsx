"use client";
// Reads a text aloud, for people who can't read it: in Gemini's voice or, if that fails, the phone's own.

import { useEffect } from "react";
import { api } from "../../lib/api";
import { useAction } from "../../lib/hooks";
import { useWords } from "../../lib/language";
import Icon from "../Icon";
import { Status } from "../ui";

/** Give it `key={text}` too, so a new text starts with a new button. */
export default function ListenButton({ text }: { text: string }) {
  const { language, t } = useWords();
  const sound = useAction(async () => {
    try {
      return URL.createObjectURL(await api.speech(text));
    } catch (problem) {
      const voice = window.speechSynthesis?.getVoices().find((voice) => voice.lang.startsWith(language));
      if (!voice) throw problem;
      speechSynthesis.cancel();
      speechSynthesis.speak(Object.assign(new SpeechSynthesisUtterance(text), { voice }));
      return null;
    }
  });
  const url = sound.result;

  useEffect(() => () => {
    window.speechSynthesis?.cancel(); // not every phone has it
    if (url) URL.revokeObjectURL(url);
  }, [url]);

  if (url) return <audio controls autoPlay src={url} />;
  return (
    <>
      <button disabled={sound.busy} onClick={() => sound.run()}><Icon name="listen" /> {t("Listen")}</button>
      <Status busy={sound.busy} error={sound.error} />
    </>
  );
}

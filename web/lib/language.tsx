"use client";
// The citizen screens in three languages. The code is in English, and translations.json has the Sinhala
// and Tamil for every piece of text, including the sentences, labels and river names the API sends.

import { createContext, type ReactNode, useContext, useEffect, useMemo, useState } from "react";
import { formatDay, formatTime } from "./format";
import translations from "./translations.json";
import type { Language, Phrase, Place, Text } from "./types";

/** The three languages, each written in its own script. */
export const LANGUAGES: Record<Language, string> = { en: "English", si: "සිංහල", ta: "தமிழ்" };

const SAVED = "disasterlens-language";
const TRANSLATIONS: Record<string, Record<Exclude<Language, "en">, string>> = translations;

/** How to write text, names and times in one language. */
function wordsIn(language: Language) {
  /** Translate a text and whatever fills its gaps. Anything not in translations.json stays as it is. */
  const t = (text: Text | Phrase, values: Phrase["values"] = {}): string => {
    if (typeof text !== "string") return t(text.text, text.values);
    const sentence = language === "en" ? text : TRANSLATIONS[text]?.[language] ?? text;
    return sentence.replace(/\{(\w+)\}/g, (_, gap) => {
      const value = values[gap];
      return typeof value === "string" ? t(value as Text) : String(value);
    });
  };
  return {
    language,
    t,
    nameOf: (place: Place) => (language !== "en" && place.names[language]) || t(place.name as Text),
    time: (seconds: number) => formatTime(seconds, language),
    day: (seconds: number) => formatDay(seconds, language),
  };
}

export type Words = ReturnType<typeof wordsIn>;

const ENGLISH = { ...wordsIn("en"), choose: (_: Language) => {} };
const WordsContext = createContext(ENGLISH); // screens without a LanguageProvider, such as the officer's, are in English

export const useWords = () => useContext(WordsContext);

/** Shows its screens in the language picked here before or, the first time, the phone's own. */
export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, setLanguage] = useState<Language>("en");

  useEffect(() => {
    const wanted = [localStorage.getItem(SAVED), ...navigator.languages].map((code) => code?.slice(0, 2));
    const first = wanted.find((code) => code && code in LANGUAGES);
    if (first) setLanguage(first as Language);
  }, []);

  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);

  const words = useMemo(() => ({
    ...wordsIn(language),
    choose: (picked: Language) => {
      localStorage.setItem(SAVED, picked);
      setLanguage(picked);
    },
  }), [language]);

  return <WordsContext value={words}>{children}</WordsContext>;
}

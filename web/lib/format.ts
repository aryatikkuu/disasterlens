// How times are written on screen. All times are shown in Sri Lanka time.

import type { Language } from "./types";

const SRI_LANKA = "Asia/Colombo";

/** A day's locale and month style. Chrome has no Sinhala month names, so Sinhala days are "6/12". */
const DAYS: Record<Language, [locale: string, month: "short" | "numeric"]> = {
  en: ["en-GB", "short"],
  si: ["en-GB", "numeric"],
  ta: ["ta-LK", "short"],
};

export function formatTime(seconds: number, language: Language = "en"): string {
  return format(seconds, language, { hour: "2-digit", minute: "2-digit" });
}

export function formatDay(seconds: number, language: Language = "en"): string {
  return format(seconds, language);
}

function format(seconds: number, language: Language, more: Intl.DateTimeFormatOptions = {}): string {
  const [locale, month] = DAYS[language];
  return new Intl.DateTimeFormat(locale, { timeZone: SRI_LANKA, day: "numeric", month, ...more }).format(seconds * 1000);
}

// Every call the web app makes to the backend, in one place.

import type { Geometry } from "geojson";
import type {
  AuditEntry, DmcReport, FamilyPlan, FloodArea, GaugeHistory, GaugeStatus, HelpPlace, Household, Info, Language,
  MetWarning, ModelledFlood, Outlook, Place, PlaceStatus, Point, PublicWarning, Replay, Report, RumourVerdict, Topic,
  WarningBoard, WarningText,
} from "./types";

// Empty in production (same server); http://localhost:8000 in development (.env.development).
const BASE = process.env.NEXT_PUBLIC_API_URL ?? "";

let officerKey = "";

/** Remember the officer key for this tab; it is sent with every request. */
export function setOfficerKey(key: string) {
  officerKey = key;
}

/** Send a request, or throw what the server says went wrong. */
async function send(path: string, init: RequestInit = {}): Promise<Response> {
  const response = await fetch(BASE + path, {
    ...init,
    headers: { "X-Officer-Key": officerKey, ...init.headers },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const unclear = response.status >= 500
      ? "The app is not answering right now. Please try again in a minute."
      : "Please check what you entered. Places must be in Sri Lanka.";
    const detail = typeof body.detail === "string" ? body.detail : unclear;
    throw new Error(detail);
  }
  return response;
}

const request = async <T>(path: string, init?: RequestInit) => (await send(path, init)).json() as Promise<T>;

const asJson = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

const post = <T>(path: string, body: unknown) => request<T>(path, asJson(body));

export const api = {
  info: () => request<Info>("/api/info"),
  gauges: () => request<GaugeStatus[]>("/api/gauges"),
  history: () => request<GaugeHistory[]>("/api/gauges/history"),
  outlook: () => request<Outlook | null>("/api/outlook"),
  areas: () => request<Record<string, Geometry>>("/api/areas"),
  replay: () => request<Replay>("/api/replay"),
  floodAreas: () => request<FloodArea[]>("/api/flood-areas"),
  floodModel: ({ lat, lon }: Point) => request<ModelledFlood>(`/api/flood-model?lat=${lat}&lon=${lon}`),
  officialWarnings: () => request<WarningBoard>("/api/official-warnings"),
  metWarnings: () => request<MetWarning[]>("/api/met-warnings"),
  metHistory: () => request<MetWarning[]>("/api/met-warnings/history"),
  place: ({ lat, lon }: Point) => request<PlaceStatus>(`/api/place?lat=${lat}&lon=${lon}`),
  help: ({ lat, lon }: Point) => request<HelpPlace[]>(`/api/help?lat=${lat}&lon=${lon}`),
  search: (q: string) => request<Place[]>(`/api/search?q=${encodeURIComponent(q)}`),
  suggest: (q: string) => request<Place[]>(`/api/search?q=${encodeURIComponent(q)}&typing=true`),
  message: (body: Point & { session_id: string; question: string; language: Language }) =>
    post<{ kind: "question"; answer: string } | { kind: "rumour"; result: RumourVerdict } |
      { kind: "report"; rescue: boolean }>("/api/message", body),
  ask: (form: FormData) => request<{ answer: string }>("/api/ask", { method: "POST", body: form }),
  speech: async (text: string) => (await send("/api/speech", asJson({ text }))).blob(),
  rumour: (body: Point & { claim: string; language: Language }) => post<RumourVerdict>("/api/rumour", body),
  familyPlan: (body: Point & { household: Household; language: Language }) =>
    post<FamilyPlan>("/api/family-plan", body),
  report: (body: Point & { text: string; sos: boolean; people: number | null; photo: string | null }) =>
    post<Report>("/api/reports", body),
  reportSeen: (id: string) => request<{ seen: boolean }>(`/api/reports/${id}`),

  officer: {
    dmc: (kind: string) => request<DmcReport[]>(`/api/officer/dmc?kind=${kind}`),
    draft: (body: { source: "gauges" | "outlook" | "report"; report_url?: string; note: string }) => post<PublicWarning>("/api/officer/drafts", body),
    topics: () => post<Topic[]>("/api/officer/topics", {}),
    answer: (body: { topic: Topic; note: string }) => post<PublicWarning>("/api/officer/answers", body),
    approve: (id: string, body: { officer: string; text: WarningText }) =>
      post<PublicWarning>(`/api/officer/warnings/${id}/approve`, body),
    warnings: () => request<PublicWarning[]>("/api/officer/warnings"),
    reports: () => request<Report[]>("/api/officer/reports"),
    markSeen: (id: string) => post<Report>(`/api/officer/reports/${id}/seen`, {}),
    audit: () => request<AuditEntry[]>("/api/officer/audit"),
  },
};

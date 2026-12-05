// How times and levels are written on screen. All times are shown in Sri Lanka time.

const SRI_LANKA = "Asia/Colombo";

export function formatTime(seconds: number): string {
  return new Date(seconds * 1000).toLocaleString("en-GB", {
    timeZone: SRI_LANKA,
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatDay(seconds: number): string {
  return new Date(seconds * 1000).toLocaleDateString("en-GB", {
    timeZone: SRI_LANKA,
    day: "numeric",
    month: "short",
  });
}

/** "rising 0.06 an hour", "falling 0.02 an hour", or "steady". */
export function formatTrend(risePerHour: number | null): string {
  if (risePerHour === null || Math.abs(risePerHour) < 0.02) return "steady";
  return `${risePerHour > 0 ? "rising" : "falling"} ${Math.abs(risePerHour).toFixed(2)} an hour`;
}

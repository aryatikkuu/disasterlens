// The few pictures the app uses, each one solid shape in a 24 by 24 square.

export const ICONS = {
  hospital: "M9 3h6v6h6v6h-6v6H9v-6H3V9h6z",
  police: "M12 2l8 3v6c0 5.5-3.5 9.5-8 11-4.5-1.5-8-5.5-8-11V5z",
  fire: "M12 2c1 4 6 6.5 6 12a6 6 0 0 1-12 0c0-2.5 1.2-4.2 2.5-5.5.2 1.6.8 2.6 1.7 3C9.8 8 10.5 4.5 12 2z",
  rising: "M12 3l10 18H2z",
  listen: "M3 9v6h4l6 5V4L7 9zM16 6.5v11c2.2-1 3.5-3 3.5-5.5S18.2 7.5 16 6.5z",
  speak: "M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3zM5 11h2.5a4.5 4.5 0 0 0 9 0H19a7 7 0 0 1-5.75 6.9V22h-2.5v-4.1A7 7 0 0 1 5 11z",
  map: "M2 6l6-3v15l-6 3zM9 3l6 3v15l-6-3zM16 6l6-3v15l-6 3z",
  locate: "M21 3L3 10.5l8 2.5 2.5 8z",
} as const;

export type IconName = keyof typeof ICONS;

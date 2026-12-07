/** Black or white, whichever is easier to read on this colour, e.g. "#c62828". */
export function inkOn(colour: string): string {
  const [red, green, blue] = colour.match(/[0-9a-f]{2}/gi)!.map((part) => parseInt(part, 16));
  return 0.299 * red + 0.587 * green + 0.114 * blue > 128 ? "#000" : "#fff";
}

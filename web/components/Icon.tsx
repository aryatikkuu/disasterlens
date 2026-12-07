import { type IconName, ICONS } from "../lib/icons";

/** A small picture beside words. The words say the same, so screen readers skip it. */
export default function Icon({ name }: { name: IconName }) {
  return <svg className="icon" viewBox="0 0 24 24" aria-hidden><path d={ICONS[name]} /></svg>;
}

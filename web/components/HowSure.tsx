import { useWords } from "../lib/language";
import type { Phrase } from "../lib/types";

/** How often an estimate was right about the past. */
export default function HowSure({ tested, more }: { tested: Phrase[]; more?: string }) {
  const { t } = useWords();
  return (
    <>
      <p className="muted">{t("This is a computer estimate, not an official warning.")}</p>
      <details>
        <summary>{t("How sure is this?")}</summary>
        <ul>
          {tested.map((fact) => <li key={fact.text}>{t(fact)}</li>)}
          {more && <li>{more}</li>}
        </ul>
      </details>
    </>
  );
}

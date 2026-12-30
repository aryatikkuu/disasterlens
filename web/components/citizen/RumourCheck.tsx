import { useWords } from "../../lib/language";
import type { RumourVerdict, Text } from "../../lib/types";
import ListenButton from "./ListenButton";

const VERDICTS: Record<string, Text> = {
  matches_official: "This matches what officials say",
  not_in_official_data: "Officials have not said this. Don't share it yet",
  contradicts_official: "Officials say something different",
  unclear: "We can't tell",
};

export default function RumourCheck({ result }: { result: RumourVerdict }) {
  const { t } = useWords();
  return (
    <div className="stack">
          <h3>{t(VERDICTS[result.verdict] ?? VERDICTS.unclear)}</h3>
          <p>{result.explanation}</p>
          <div className="row"><ListenButton key={result.explanation} text={result.explanation} /></div>
          <ul className="muted">{result.based_on.map((fact) => <li key={fact}>{fact}</li>)}</ul>
        </div>
  );
}

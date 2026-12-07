import type { ReactNode } from "react";
import { inColour } from "./ui";

const BLACK = "#0b0b0b";

type Props = { title: string; above?: ReactNode; colour?: string; children?: ReactNode };

/** The one thing to know, in huge letters on its warning level's colour, like a road sign. */
export default function Sign({ title, above, colour = BLACK, children }: Props) {
  return (
    <section className="sign" style={inColour(colour)}>
      {above && <p className="where">{above}</p>}
      <h1 className="huge">{title}</h1>
      {children}
    </section>
  );
}

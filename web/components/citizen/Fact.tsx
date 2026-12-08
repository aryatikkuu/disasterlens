"use client";
// One line of what to know about a place: a picture, what it is about, and the answer in its colour. Opens its map.

import type { IconName } from "../../lib/icons";
import Icon from "../Icon";
import { inColour } from "../ui";

type Props = { icon: IconName; title: string; note?: string; answer: string; colour: string; onOpen: () => void };

export default function Fact({ icon, title, note, answer, colour, onOpen }: Props) {
  return (
    <li>
      <button className="fact" onClick={onOpen}>
        <Icon name={icon} />
        <span><strong>{title}</strong>{note && <small>{note}</small>}</span>
        <strong className="badge" style={inColour(colour)}>{answer}</strong>
      </button>
    </li>
  );
}

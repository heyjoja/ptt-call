// The ring around a person's card (ADR 0091), after Construct Design's "Ring avatar": a thin band that is grey while the
// person is quiet and turns into spinning colour dashes while they speak. The colours turn inside the band so the band
// itself keeps its rounded-square shape; everything else is CSS (ring_avatar.css).
import { el } from "./state.js";

export function ringOf() {
  const hue = el("span", "", { className: "ring-hue" }), turn = el("span", "", { className: "ring-turn" });
  turn.append(hue);
  const ring = el("span", "", { className: "ring" });
  ring.setAttribute("aria-hidden", "true");
  ring.append(turn, el("span", "", { className: "ring-grey" }));
  return ring;
}

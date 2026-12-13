// The big card in the middle: who has the floor right now (the reference design's video stage).
import { $, me } from "./state.js";
import { paintAvatar } from "./ui.js";
import { t } from "./i18n.js";

function copy(m) {
  if (m.duplex) return [t("stage.open.title"), t("stage.open.hint")];
  if (m.holder) {
    return m.holder === me() ? [t("stage.you.title"), t("stage.you.hint")] : [t("stage.other.title", { name: m.holder }), t("stage.other.hint")];
  }
  if (m.pending) {
    return m.pending === me() ? [t("stage.yourTurn.title"), t("stage.yourTurn.hint")] : [t("stage.pending.title", { name: m.pending }), t("stage.pending.hint")];
  }
  return [t("stage.free.title"), t("stage.free.hint")];
}

export function renderStage(m) {
  const [title, hint] = copy(m);
  const speaker = m.holder || m.pending, face = $("stage-avatar");
  $("stage-title").textContent = title;
  $("stage-hint").textContent = hint;
  if (speaker) paintAvatar(face, speaker);
  else { face.textContent = ""; face.classList.add("empty"); delete face.dataset.user; face.classList.remove("speaking-now"); }  // nobody: show the microphone
  document.querySelector(".stage").classList.toggle("speaking", Boolean(m.holder));
}

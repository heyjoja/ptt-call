// The big card in the middle: who has the floor right now (the reference design's video stage).
import { $, me } from "./state.js";
import { paintAvatar } from "./ui.js";

function copy(m) {
  if (m.holder) {
    return m.holder === me() ? ["You have the floor", "Speak when the button says so."] : [`${m.holder} is speaking`, "Please wait for your turn."];
  }
  if (m.pending) {
    return m.pending === me() ? ["Your turn", "Hold the button to take the floor."] : [`Waiting for ${m.pending} to take the turn`, "They have a few seconds to start."];
  }
  return ["The floor is free", "Hold the button below to talk."];
}

export function renderStage(m) {
  const [title, hint] = copy(m);
  const speaker = m.holder || m.pending, face = $("stage-avatar");
  $("stage-title").textContent = title;
  $("stage-hint").textContent = hint;
  if (speaker) paintAvatar(face, speaker);
  else { face.textContent = ""; face.classList.add("empty"); }  // nobody: show the microphone
  document.querySelector(".stage").classList.toggle("speaking", Boolean(m.holder));
}

// Shared page state and tiny DOM helpers.
export const $ = (id) => document.getElementById(id);
export const state = {
  ws: null, deadline: null, pressed: false, mine: { holder: false, pending: false, queued: false },
  tail: null,  // timer of the release tail (ADR 0019); null when not releasing
  last: null,  // last snapshot drawn
  refresh: () => {},  // redraws the talk button; render.js sets it
};
export const me = () => $("user").value;
export const who = (u) => (u === me() ? "you" : u);

export function send(type, extra = {}) {
  if (state.ws && state.ws.readyState === 1) state.ws.send(JSON.stringify({ type, ...extra }));
}

export const el = (tag, text = "", props = {}) => Object.assign(document.createElement(tag), { textContent: text }, props);

export function actionButton(label, data, title = "") {
  const button = el("button", label, { type: "button", title });
  Object.assign(button.dataset, data);
  return button;
}

// A locked phone stops listening, so keep the screen on while in a meeting (ADR 0026).
let lock = null;

async function hold() {
  if (document.body.dataset.view !== "live" || (lock && !lock.released)) return;
  try { lock = await navigator.wakeLock?.request("screen"); } catch { lock = null; }  // unsupported, or refused (low battery)
}

export function keepAwake(on) {
  if (on) return hold();
  lock?.release();
  lock = null;
}

// The system drops the lock whenever the page is hidden: ask again when it comes back.
document.addEventListener("visibilitychange", () => document.visibilityState === "visible" && hold());

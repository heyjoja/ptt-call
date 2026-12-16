// Is the link slow? One answer for the slow-link preload (ADR 0031) and for how the call asks for video (ADR 0128).
const SLOW_START_MS = 2500;  // the page itself took this long to arrive: the link is slow, whatever it claims to be
const lateStart = performance.now() > SLOW_START_MS;  // read once, when the page loads

export function slowLink() {
  const link = navigator.connection || {};
  return new URLSearchParams(location.search).has("slow") || link.saveData
    || /^(slow-2g|2g|3g)$/.test(link.effectiveType || "") || lateStart;
}

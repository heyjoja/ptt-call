// Keeps the app on the phone: a second visit downloads nothing and the page opens without a connection (ADR 0031).
// Registered after the page has loaded so it never competes with the first visit for a slow link.
import { ready } from "./preload.js";

const start = () => navigator.serviceWorker.register("/sw.js").catch(() => {});  // unsupported or refused: the page still works
if ("serviceWorker" in navigator) {
  ready.then(() => (document.readyState === "complete" ? start() : addEventListener("load", start)));
}

// Keeps the app shell on the phone so a second visit costs no download and opens offline (ADR 0031).
const VERSION = "__VERSION__";
const SHELL = __SHELL__;
const CACHE = `ptt-${VERSION}`;

self.addEventListener("install", (event) => {
  const fresh = SHELL.map((url) => new Request(url, { cache: "reload" }));  // never from the browser's own cache
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(fresh)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  const drop = (keys) => Promise.all(keys.filter((key) => key !== CACHE).map((key) => caches.delete(key)));
  event.waitUntil(caches.keys().then(drop).then(() => self.clients.claim()));
});

async function remember(request) {
  const response = await fetch(request);
  if (response.ok) (await caches.open(CACHE)).put(request, response.clone());
  return response;
}

self.addEventListener("fetch", (event) => {
  const { request } = event;
  const url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== location.origin) return;
  // Only a real page load gets the saved page: a frame (the entering animation) is something else and goes to the network.
  if (request.mode === "navigate" && request.destination === "document") event.respondWith(caches.match("/").then((hit) => hit || fetch(request)));  // the page is one shell for every meeting link
  else if (url.pathname.startsWith("/static/")) event.respondWith(caches.match(request).then((hit) => hit || remember(request)));
});

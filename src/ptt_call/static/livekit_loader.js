// The audio library is 160 KB gzipped: fetch it when a meeting with audio is joined, not on every visit (ADR 0031).
let loading = null;

export function loadLiveKit() {
  if (window.LivekitClient) return Promise.resolve(window.LivekitClient);
  loading ||= new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = "/static/vendor/livekit-client.umd.js";
    script.onload = () => resolve(window.LivekitClient);
    script.onerror = () => { loading = null; reject(new Error("could not load the audio library")); };  // a later try may work
    document.head.append(script);
  });
  return loading;
}

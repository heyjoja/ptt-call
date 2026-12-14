// How long my microphone has been quiet (ADR 0078): lets the push-to-talk tail end the moment the last word is out instead of after a fixed
// wait, and stay as long as the person is still speaking. It only listens on this device; nothing is recorded or sent.
const FRAME_MS = 20, LOUD = 0.01;  // a frame this loud (RMS) is a voice, or a breath close to the microphone
let context = null, source = null, timer = 0, lastLoud = 0;

export function trackLevel(stream) {
  stopLevel();
  try {
    context = new AudioContext();
    const analyser = context.createAnalyser(), samples = new Float32Array(1024);
    source = context.createMediaStreamSource(stream);
    source.connect(analyser);  // listens only: it goes to no speaker
    lastLoud = Date.now();  // a turn starts as if the person were already speaking
    timer = setInterval(() => {
      analyser.getFloatTimeDomainData(samples);
      if (Math.sqrt(samples.reduce((sum, x) => sum + x * x, 0) / samples.length) > LOUD) lastLoud = Date.now();
    }, FRAME_MS);
  } catch { context = null; }  // no way to measure here: the tail is then the longest it can be
}

export const quietFor = () => (context ? Date.now() - lastLoud : 0);  // 0 when unknown: never cut early without knowing

export function stopLevel() {
  clearInterval(timer);
  source?.disconnect();
  context?.close().catch(() => {});
  context = source = null;
}

// What @livekit/track-processors asks of "livekit-client" (only its logger), taken from the library the page already loaded.
// The page loads livekit-client before it imports the processors (`blur.js`), so window.LivekitClient is there by then.
export const getLogger = (...args) => window.LivekitClient.getLogger(...args);

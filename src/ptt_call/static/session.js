// What the page remembers about a meeting: the creator's secret, this tab's session, and the address.
const guard = (fn, fallback = undefined) => { try { return fn(); } catch { return fallback; } };  // storage can be blocked

// The creator token (secret) is kept per meeting code so a refresh keeps the main-moderator role.
export const creatorToken = {
  get: (code) => guard(() => localStorage.getItem("ptt:" + code), null),
  set: (code, token) => guard(() => localStorage.setItem("ptt:" + code, token)),
};

// The session (ADR 0017) lives in sessionStorage: it survives a refresh, but a new tab starts without it
// and so cannot take this person's place over.
const sessionKey = (code) => "ptt:session:" + code;
export const loadSession = (code) => guard(() => JSON.parse(sessionStorage.getItem(sessionKey(code))), null);
export const saveSession = (code, data) => guard(() => sessionStorage.setItem(sessionKey(code), JSON.stringify(data)));
export const clearSession = (code) => guard(() => sessionStorage.removeItem(sessionKey(code)));

export const showInUrl = (code) => history.replaceState(null, "", "/m/" + encodeURIComponent(code));

// The same cleaning the server does for the notes (ADR 0074), as a second wall: whatever is put on a page or in a printout goes through
// it. Only plain formatting survives; no attribute is copied, so no link, image, style or script can.
const ALLOWED = new Set(["P", "BR", "STRONG", "EM", "U", "H2", "H3", "UL", "OL", "LI", "DIV"]);
const RENAMED = { B: "STRONG", I: "EM", H1: "H2", H4: "H3", H5: "H3", H6: "H3" };
const DROPPED = new Set(["SCRIPT", "STYLE", "IFRAME", "OBJECT", "EMBED", "TEMPLATE", "NOSCRIPT"]);  // with their content
const MAX_DEPTH = 20;

function rebuild(from, to, depth) {
  for (const node of from.childNodes) {
    if (node.nodeType === Node.TEXT_NODE) to.append(node.data);
    else if (node.nodeType !== Node.ELEMENT_NODE || DROPPED.has(node.tagName)) continue;
    else {
      const tag = RENAMED[node.tagName] || node.tagName;
      if (!ALLOWED.has(tag) || depth >= MAX_DEPTH) rebuild(node, to, depth);  // an unknown tag: only its words stay
      else { const copy = document.createElement(tag); rebuild(node, copy, depth + 1); to.append(copy); }
    }
  }
}

export function clean(html) {
  const out = document.createElement("div");
  rebuild(new DOMParser().parseFromString(html, "text/html").body, out, 0);  // parsing runs no script
  return out.innerHTML;
}

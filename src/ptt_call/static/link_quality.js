// The small "Good link / Slow link / Weak link" label next to Live, from the measured round trip (ADR 0031).
import { $ } from "./state.js";
import { onLanguage, t } from "./i18n.js";

const LEVELS = [  // [slower than this many ms, level, label]
  [350, "good", "link.good"],
  [1200, "fair", "link.fair"],
  [Infinity, "weak", "link.weak"],
];

let last = null;

export function showQuality(rtt) {
  last = rtt;
  const [, level, key] = LEVELS.find(([limit]) => rtt < limit);
  const chip = $("link-quality");
  chip.dataset.level = level;
  chip.textContent = t(key);
  chip.title = t("link.rtt", { ms: Math.round(rtt) }) + (level === "weak" ? t("link.late") : "");
  chip.hidden = false;
}

onLanguage(() => last !== null && showQuality(last));

export const weakLink = () => last !== null && last >= LEVELS[1][0];  // slower than "fair" (ADR 0077)

export const hideQuality = () => { last = null; $("link-quality").hidden = true; };

// The four colours of the paint (ADR 0092, 0095): José's own, fixed, from the Wet paint component's colours setting
// conic-gradient(#0a1a3c, #2f6bff, #bfe6ff, #f4f7fb). They no longer change with the person in the spotlight.
const HEX = ["#0a1a3c", "#2f6bff", "#bfe6ff", "#f4f7fb"];

const rgbOf = (hex) => { const n = parseInt(hex.slice(1), 16); return [(n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255]; };  // "#2f6bff" -> [r, g, b] in 0..1

export const PALETTE = { rgb: HEX.map(rgbOf), css: HEX };

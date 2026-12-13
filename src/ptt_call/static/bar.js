// The button bar floats over the bottom of the middle (ADR 0039): the page keeps its height as a CSS variable so the list can end above it.
// The right panel closes with a button inside it and opens again with its twin in the middle, so nobody travels across the screen.
import { $ } from "./state.js";

const bar = document.querySelector(".controls");
new ResizeObserver(() => document.documentElement.style.setProperty("--bar-h", `${bar.offsetHeight}px`)).observe(bar);

const show = (closed) => { document.body.dataset.side = closed ? "closed" : "open"; };
$("side-toggle").onclick = () => show(true);
$("side-open").onclick = () => show(false);

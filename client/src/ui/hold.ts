// Whoever holds Alt for a moment sees the keys: every button that has some shows them, until Alt is let go or another key is pressed.
// So one finds the shortcuts where one would have clicked. What has keys says so itself (`data-keys`, ui/tip.ts).
import { pretty } from "./tip";

const WAIT = 420;
let layer: HTMLElement | undefined;
let timer = 0;
/** Alt has shown something: letting it go is then no wish for the menu of the browser. */
let showed = false;

function show() {
  hide();
  layer = document.body.appendChild(document.createElement("div"));
  layer.className = "held";
  layer.setAttribute("popover", "manual");
  layer.setAttribute("aria-hidden", "true");
  const top = document.querySelector("dialog[open]");
  const taken: DOMRect[] = [];
  const marks: [HTMLElement, number, number][] = [];
  for (const e of (top ?? document).querySelectorAll<HTMLElement>("[data-keys]")) {
    if (!e.dataset.keys || !e.checkVisibility({ visibilityProperty: true, opacityProperty: true })) continue;
    const r = e.getBoundingClientRect();
    if (!r.width || r.bottom < 0 || r.right < 0 || r.top > innerHeight || r.left > innerWidth) continue;
    const k = layer.appendChild(document.createElement("kbd"));
    // Alt is down already: of its own keys only the other one is left to press.
    const [keys] = e.dataset.keys.split(" ");
    const rest = /^Alt\+([^+]+|\+)$/.exec(keys)?.[1];
    k.textContent = pretty(rest ?? keys);
    k.className = rest ? "now" : "";
    marks.push([k, r.left + r.width / 2, r.bottom]);
  }
  layer.showPopover();
  for (const [k, x, y] of marks) {
    const w = k.offsetWidth;
    const h = k.offsetHeight;
    const left = Math.max(4, Math.min(innerWidth - w - 4, x - w / 2));
    // Neighbors would cover each other: then every other one stands lower.
    let at = Math.min(innerHeight - h - 4, y - 5);
    for (
      let n = 0;
      n < 2 &&
      taken.some((t) => left < t.right + 3 && left + w > t.left - 3 && at < t.bottom + 1 && at + h > t.top - 1);
      n++
    )
      at += h + 2;
    k.style.translate = `${Math.round(left)}px ${Math.round(at)}px`;
    taken.push(new DOMRect(left, at, w, h));
  }
  document.documentElement.dataset.held = "";
  showed = true;
}
function hide() {
  clearTimeout(timer);
  layer?.remove();
  layer = undefined;
  delete document.documentElement.dataset.held;
}
addEventListener(
  "keydown",
  (e) => {
    if (e.key === "Alt" && !e.ctrlKey && !e.shiftKey && !e.metaKey && !e.getModifierState("AltGraph")) {
      if (e.repeat || layer) return;
      showed = false;
      clearTimeout(timer);
      timer = window.setTimeout(show, WAIT);
    } else hide();
  },
  true,
);
addEventListener(
  "keyup",
  (e) => {
    if (e.key !== "Alt") return;
    if (showed) e.preventDefault();
    hide();
  },
  true,
);
for (const w of ["blur", "pointerdown", "wheel"]) addEventListener(w, hide, true);

// Tooltips: one element for the whole app, shown after a short rest, with the shortcut set apart.
let el: HTMLElement | undefined;
let timer = 0;
let warm = 0;
const show = (at: HTMLElement, text: string, keys: string) => {
  el ??= Object.assign(document.body.appendChild(document.createElement("div")), { className: "tip" });
  el.setAttribute("popover", "manual");
  el.replaceChildren(document.createTextNode(text));
  if (keys) {
    const k = document.createElement("kbd");
    k.textContent = pretty(keys);
    el.append(k);
  }
  el.showPopover();
  const a = at.getBoundingClientRect();
  const t = el.getBoundingClientRect();
  const below = a.bottom + 7 + t.height < innerHeight;
  el.style.left = Math.max(6, Math.min(innerWidth - t.width - 6, a.left + a.width / 2 - t.width / 2)) + "px";
  el.style.top = (below ? a.bottom + 7 : a.top - t.height - 7) + "px";
};
const hide = () => {
  clearTimeout(timer);
  if (el?.matches(":popover-open")) {
    el.hidePopover();
    warm = Date.now();
  }
};
// Whoever takes the keys no longer looks at what the pointer rests on.
addEventListener("keydown", hide, true);
const mac = /Mac/.test(navigator.platform);
const signs: Record<string, string> = {
  Mod: mac ? "⌘" : "Ctrl",
  ...(mac ? { Alt: "⌥", Shift: "⇧" } : {}),
  Enter: "↵",
  Backquote: "`",
  ArrowLeft: "←",
  ArrowRight: "→",
  ArrowUp: "↑",
  ArrowDown: "↓",
  Backspace: "⌫",
  PageUp: "PgUp",
  PageDown: "PgDn",
  Escape: "Esc",
  Delete: "Del",
};
/** "Mod+Shift+K" → "Ctrl Shift K", or the signs a Mac uses. */
export const pretty = (keys: string) =>
  keys
    .split("+")
    .map((k) => signs[k] ?? k)
    .join(mac ? "" : " ");
// Where the pointer last moved to. A control that slides under a resting pointer is not being asked about.
let seen = "";
const spot = (e: PointerEvent) => `${e.clientX},${e.clientY}`;
addEventListener("pointermove", (e) => (seen = spot(e)), { capture: true, passive: true });
addEventListener("keydown", () => hide(), true);
/** Attach with {@attach tip("Text", "Mod+K")}. Nothing is shown when both are empty. */
export const tip =
  (what: string | [string, string], more = "") =>
  (node: HTMLElement) => {
    const [text, keys] = Array.isArray(what) ? what : [what, more];
    if (keys) node.dataset.keys = keys;
    if (!text && !keys) return;
    const enter = (e: PointerEvent) => {
      clearTimeout(timer);
      if (e.type === "pointerenter" && spot(e) === seen)
        return node.addEventListener("pointermove", enter, { once: true });
      timer = window.setTimeout(() => node.isConnected && show(node, text, keys), Date.now() - warm < 400 ? 60 : 450);
    };
    node.addEventListener("pointerenter", enter);
    for (const e of ["pointerleave", "pointerdown", "click"]) node.addEventListener(e, hide);
    return () => {
      node.removeEventListener("pointerenter", enter);
      for (const e of ["pointerleave", "pointerdown", "click"]) node.removeEventListener(e, hide);
      delete node.dataset.keys;
    };
  };

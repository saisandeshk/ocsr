// The address is the place you are. "#/": home, "#/map/core", "#/topic/data-structures", "#/w/linked-lists", "#/review".
import { tick } from "svelte";
import { prepare, screens } from "./registry";
// Someone else may have written the address; a broken one must not keep the app from starting.
const plain = (s: string) => {
  try {
    return decodeURIComponent(s);
  } catch {
    return s;
  }
};
const parse = () => {
  const [path, q] = location.hash.replace(/^#\/?/, "").split("?");
  const parts = path.split("/").filter(Boolean).map(plain);
  return { view: parts[0] || "home", id: parts[1] || "", rest: parts.slice(2), query: new URLSearchParams(q || "") };
};
export const route = $state(parse());
let turn = 0;
let address = location.hash;
/** Counts every move, so that something slow can tell whether its reader has gone on meanwhile. */
export const moves = () => turn;
export function go(path: string, o: { replace?: boolean; still?: boolean } = {}) {
  const hash = "#" + path;
  if (location.hash === hash || (hash === "#/" && !location.hash)) return;
  const mine = ++turn;
  const move = () => {
    history[o.replace ? "replaceState" : "pushState"](null, "", hash);
    address = location.hash;
    Object.assign(route, parse());
  };
  if (
    o.still ||
    !document.startViewTransition ||
    document.hidden ||
    matchMedia("(prefers-reduced-motion: reduce)").matches
  )
    return move();
  // The next screen is fetched first, so that the page turns to something that is there. A slow connection holds it up only briefly.
  const screen = screens.get(path.split(/[/?]/)[1] || "home");
  const late = new Promise((r) => setTimeout(r, 400));
  void Promise.race([screen && prepare(screen.load), late])
    .catch(() => {})
    .then(() => {
      if (mine === turn)
        document.startViewTransition(async () => {
          move();
          await tick();
        });
    });
}
for (const e of ["popstate", "hashchange"])
  addEventListener(e, () => {
    if (location.hash !== address) turn++; // one move can fire both events
    address = location.hash;
    Object.assign(route, parse());
  });

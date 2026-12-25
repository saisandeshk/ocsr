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
/** What a view shows, by its first word: fetched before the page turns to it. */
export const ahead = new Map<string, (id: string) => Promise<unknown>>();
/** The address the page is about to turn to, while what it shows is fetched. */
export const coming = $state({ path: "" });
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
  coming.path = "";
  if (o.still || document.hidden) return move();
  // The next screen is fetched first, so that the page turns to something that is there. A line under the bar says so when it takes long.
  const [, view, id] = path.split(/[/?]/);
  const screen = screens.get(view || "home");
  const late = new Promise((r) => setTimeout(r, 3000));
  coming.path = path;
  void Promise.race([Promise.all([screen && prepare(screen.load), ahead.get(view)?.(plain(id))]), late])
    .catch(() => {})
    .then(() => {
      if (mine !== turn) return;
      coming.path = "";
      if (!document.startViewTransition || matchMedia("(prefers-reduced-motion: reduce)").matches) return move();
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
    coming.path = "";
    Object.assign(route, parse());
  });

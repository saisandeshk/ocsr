// The address is the place you are. "#/": home, "#/map/core", "#/topic/data-structures", "#/w/linked-lists", "#/review".
import { tick, untrack } from "svelte";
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
  if (location.hash === hash || (hash === "#/" && !location.hash)) {
    // The address is this one already. If the page was about to leave it, it stays after all. Read untracked: a screen that
    // keeps its address up to date in an effect would otherwise be asked again by every turn, and call each one back.
    const leaving = untrack(() => coming.path);
    if (leaving && leaving !== path) turnTo(path, () => Object.assign(route, parse()), true);
    return;
  }
  const move = () => {
    history[o.replace ? "replaceState" : "pushState"](null, "", hash);
    address = location.hash;
    Object.assign(route, parse());
  };
  turnTo(path, move, o.still);
}
/** The next screen is fetched first, so that the page turns to something that is there. A line under the bar says so when it takes long. */
function turnTo(path: string, move: () => void, still = false) {
  const mine = ++turn;
  const arrive = () => {
    if (mine !== turn) return; // the reader has gone on meanwhile
    coming.path = "";
    move();
  };
  if (still || document.hidden) return arrive();
  const [, view, id] = path.split(/[/?]/);
  const screen = screens.get(view || "home");
  const late = new Promise((r) => setTimeout(r, 3000));
  coming.path = path;
  void Promise.race([Promise.all([screen && prepare(screen.load), ahead.get(view)?.(plain(id))]), late])
    .catch(() => {})
    .then(() => {
      if (mine !== turn) return;
      if (!document.startViewTransition || matchMedia("(prefers-reduced-motion: reduce)").matches) return arrive();
      const turned = document.startViewTransition(async () => {
        arrive();
        await tick();
      });
      turned.ready.catch(() => {}); // the next one has overtaken it
    });
}
for (const e of ["popstate", "hashchange"])
  addEventListener(e, () => {
    if (location.hash === address) return; // one move can fire both events
    address = location.hash;
    turnTo(address.slice(1) || "/", () => Object.assign(route, parse()));
  });

// The address is the place you are. "#/": home, "#/map/core", "#/topic/data-structures", "#/w/linked-lists", "#/review".
const parse = () => { const [path, q] = location.hash.replace(/^#\/?/, "").split("?"), parts = path.split("/").filter(Boolean).map(decodeURIComponent); return { view: parts[0] || "home", id: parts[1] || "", rest: parts.slice(2), query: new URLSearchParams(q || "") }; };
export const route = $state(parse());
export function go(path: string, o: { replace?: boolean; still?: boolean } = {}) {
  const hash = "#" + path; if (location.hash === hash || (hash === "#/" && !location.hash)) return;
  const move = () => { history[o.replace ? "replaceState" : "pushState"](null, "", hash); Object.assign(route, parse()); parent !== window && parent.postMessage({ ocsr: "place", hash }, "*"); };
  if (o.still || !document.startViewTransition || document.hidden || matchMedia("(prefers-reduced-motion: reduce)").matches) move(); else document.startViewTransition(async () => { move(); const { tick } = await import("svelte"); await tick(); });
}
for (const e of ["popstate", "hashchange"]) addEventListener(e, () => Object.assign(route, parse()));

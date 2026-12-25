// What carries the window of the desk in the app, in the place of helper/host.js, which says what each of these is for. Here a site
// is a view of its own, as a tab is in a browser: it is nobody's frame, so no site refuses it, and its sign-ins are simply its own.
/** @import { Ears, Page } from "../../shared/helper.ts" */
/** @type {any} */
const shell = /** @type {any} */ (window).shell;

export const version = shell.about.version;
/** What the desk should know about the window it lies in. */
export const app = shell.about;
export const known = shell.known;
export const news = shell.news;
export const knock = shell.knock;
export const follow = (/** @type {() => void} */ f) => shell.onNews(f);
let worn = "";
export function look({ dark, colors }) {
  const now = JSON.stringify({ dark, bg: colors.bg, ink: colors["ink-2"] });
  if (colors.bg && now !== worn) shell.look(JSON.parse((worn = now)));
}
export const ready = async () => {};

/* ── The element that shows a site ───────────────────────────────────────── */

/** @type {Map<any, { url: string, zoom: number, there: boolean }>} */
const views = new Map();
/** @type {Ears} */
let ears;
const byNumber = (/** @type {number} */ n) =>
  [...views.keys()].find((v) => {
    try {
      return v.getWebContentsId() === n;
    } catch {
      return false; // not there yet
    }
  });

export function view(/** @type {string} */ url) {
  const v = /** @type {any} */ (document.createElement("webview")),
    own = { url, zoom: 1, there: false },
    on = (/** @type {string[]} */ names, /** @type {(e: any) => void} */ f) =>
      names.forEach((n) => v.addEventListener(n, f));
  Object.assign(v, { partition: "persist:sites", ariaLabel: "Website" });
  v.setAttribute("allowpopups", ""); // what becomes of them is decided in sites.js
  views.set(v, own);
  on(["did-start-navigation"], (e) => {
    if (e.isMainFrame && !e.isSameDocument) ears.move(v, { at: "loading", url: e.url });
  });
  on(["did-navigate"], (e) => {
    own.url = e.url;
    own.there = true;
    v.setZoomFactor(own.zoom);
    ears.move(v, { at: "arrived", url: e.url });
  });
  on(["did-attach", "dom-ready"], late);
  // Readable is enough: pictures and advertisements may take as long as they like.
  on(["dom-ready", "did-stop-loading"], () => ears.move(v, { at: "ready", url: own.url }));
  on(["did-fail-load"], (e) => {
    // -3: a page that was left before it arrived. A file has its own way (see below).
    if (e.isMainFrame && e.errorCode !== -3)
      ears.move(v, { at: "failed", url: e.validatedURL, error: e.errorDescription.replace("ERR_", "") });
  });
  on(["render-process-gone"], () => ears.move(v, { at: "failed", url: own.url, error: "CRASHED" }));
  shell.go(0, url);
  v.src = url;
  return v;
}
export function close(/** @type {any} */ v) {
  views.delete(v);
  v.remove();
  for (const p of [...pages.values()]) if (p.view === v) end(p);
}
export function go(/** @type {any} */ v, /** @type {string} */ url, replace = false) {
  try {
    shell.go(v.getWebContentsId(), url, replace);
  } catch {
    v.src = url; // it has not begun
  }
}
export function lay(/** @type {any} */ v, [x, y, w, h], zoom = 1) {
  Object.assign(v.style, { left: x + "px", top: y + "px", width: w + "px", height: h + "px" });
  const own = views.get(v);
  if (!own || own.zoom === zoom) return;
  own.zoom = zoom;
  if (own.there) v.setZoomFactor(zoom);
}

export async function get(/** @type {string} */ url, { signed = undefined, ms = 8000 } = {}) {
  if (/^(data|blob):/.test(url)) return fetch(url);
  const { status, headers, data } = await shell.get(url, !!signed, ms);
  return new Response([204, 205, 304].includes(status) ? null : data, { status, headers });
}

/* ── What happens in them ────────────────────────────────────────────────── */

/** @type {Map<string, Page & { id: string }>} */
const pages = new Map();
const end = (/** @type {Page & { id: string }} */ p) => {
  pages.delete(p.id);
  p.left();
};
/** What pages have said before their view knew its own number: a quick page is faster than that. @type {[any, string, any][]} */
let early = [];
const late = () => {
  const all = early;
  early = [];
  for (const x of all) heard(...x);
};
function heard(/** @type {{ view: number, top: boolean, url: string }} */ from, /** @type {string} */ id, m) {
  const old = pages.get(id);
  if (m.say === "gone") {
    early = early.filter(([, x]) => x !== id);
    return void (old && end(old));
  }
  if (old && m.say !== "begun") return old.hear(m);
  const view = from.view ? byNumber(from.view) : null;
  if (from.view && !view) return void (early.length < 200 && early.push([from, id, m]));
  if (m.say !== "begun") return;
  if (from.top) for (const p of [...pages.values()]) if (p.view === view) end(p); // all that was there went with it
  const page = {
    id,
    url: from.url,
    view: view ?? null,
    top: from.top,
    post: (/** @type {any} */ m) => shell.post(id, m),
    hear: () => {},
    left: () => {},
    ink: () => shell.ink(id),
  };
  pages.set(id, page);
  ears.page(page);
}
export function listen(/** @type {Ears} */ those) {
  ears = those;
  shell.onPage(heard);
  shell.onAsked(async (/** @type {number} */ n, /** @type {any} */ m, /** @type {string} */ url) => {
    const answer = ears.asked(m, url);
    shell.answer(n, answer ? await answer.catch(() => null) : null);
  });
  // A file that a page has led to: it is not saved, the desk says where it goes.
  shell.onView((/** @type {number} */ n, /** @type {any} */ m) => {
    const v = byNumber(n);
    if (v) ears.move(v, m);
  });
}

// What carries the window of the desk in the app, in the place of helper/host.js, which says what each of these is for. Here a site
// is a view of its own, as a tab is in a browser: it is nobody's frame, so no site refuses it, and its sign-ins are simply its own.
/** @import { Ears, Page } from "../../shared/helper.ts" */
/** @type {any} */
const shell = /** @type {any} */ (window).shell;

const { helper, ...about } = shell.about;
export const version = helper;
/** What the desk should know about the window it lies in. */
export const app = about;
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

export const ask = shell.app;
export const hear = shell.onDesk;
/** The desk is there and listens. */
export const opened = shell.opened;
/** Where the reader is: the next start opens there. */
export const place = shell.place;
let veiled = false;
/** A dialog has darkened the window, and the system's buttons are to go along. */
export const veil = (/** @type {boolean} */ on) => void (on !== veiled && shell.veil((veiled = on)));
export const mind = shell.mind;
/** @type {import("../../shared/link.ts").Link} */
export const link = shell.link;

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
    // One that arrives behind another tab of its host has that one's size until it is shown.
    const front =
      !v.classList.contains("shown") && [...views.values()].find((o) => o !== own && o.there && same(o, own));
    if (front) own.zoom = front.zoom;
    else enlarge(v, own);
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
  on(["enter-html-full-screen"], () => fills(new URL(own.url).host));
  on(["leave-html-full-screen"], () => full?.remove());
  shell.go(0, url);
  v.src = url;
  return v;
}
/** @type {HTMLElement | undefined} */
let full;
/** As every browser does: a page that fills the window could draw anything there, also a desk that asks for a password. */
function fills(/** @type {string} */ host) {
  full?.remove();
  const note = (full = document.createElement("div"));
  Object.assign(note, { className: "full", popover: "manual", role: "status" });
  note.textContent = `${host} fills the window. Esc leads back.`;
  document.body.append(note);
  note.showPopover();
  setTimeout(() => note.remove(), 5000);
}
// Of the two, the one that came last lies above the other, and that is often the page.
document.addEventListener("fullscreenchange", () => {
  if (!full?.isConnected) return;
  full.hidePopover();
  full.showPopover();
});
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
/** Without a `zoom` it keeps the one it has. @param {any} v @param {number[]} rect @param {number} [zoom] */
export function lay(v, [x, y, w, h], zoom) {
  Object.assign(v.style, { left: x + "px", top: y + "px", width: w + "px", height: h + "px" });
  const own = views.get(v);
  if (!own || !zoom || own.zoom === zoom) return;
  own.zoom = zoom;
  if (own.there) enlarge(v, own);
}
/** Chromium keeps one size for all pages of a host: the others have it now too. */
function enlarge(/** @type {any} */ v, /** @type {{ url: string, zoom: number }} */ own) {
  v.setZoomFactor(own.zoom);
  for (const other of views.values()) if (same(other, own)) other.zoom = own.zoom;
}
const same = (/** @type {{ url: string }} */ a, /** @type {{ url: string }} */ b) =>
  URL.parse(a.url)?.host === URL.parse(b.url)?.host;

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
  // A file that a page has led to is not saved, the desk says where it goes. And what was chosen in the menu of a page.
  shell.onView((/** @type {number} */ n, /** @type {any} */ m) => {
    const v = byNumber(n);
    if (!v) return;
    if (m.at === "key") ears.key?.(v, m.key);
    else if (m.at === "asks") [...pages.values()].find((p) => p.view === v && p.top)?.post(m.ask);
    else ears.move(v, m);
  });
}

/* ── A site that asks for a name and a password by itself, as the pages of a course sometimes do ── */

shell.onLogin(
  (/** @type {number} */ n, /** @type {{ host: string, realm: string, again: boolean }} */ { host, realm, again }) => {
    const box = document.createElement("dialog");
    box.className = "ask";
    // Its words come from the site, so they are only ever text.
    box.innerHTML = `<form method="dialog"><h2></h2><p></p><label>Name<input name="name" autocomplete="off" spellcheck="false" autofocus></label><label>Password<input name="word" type="password"></label><menu><button type="button">Cancel</button><button class="go">Sign in</button></menu></form>`;
    const form = box.querySelector("form");
    box.querySelector("h2").textContent = `${host} asks who you are`;
    box.querySelector("p").textContent = again ? "That was not accepted." : realm && `It says: “${realm}”`;
    let said = /** @type {string[] | null} */ (null);
    form.onsubmit = () => (said = [form.elements["name"].value, form.elements["word"].value]);
    box.querySelector("button").onclick = () => box.close();
    box.onclose = () => {
      shell.login(n, said);
      box.remove();
    };
    document.body.append(box);
    box.showModal();
  },
);

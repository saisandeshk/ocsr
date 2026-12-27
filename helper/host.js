// What carries the window of the desk in a browser: this extension. In the app, app/window/host.js stands in its place, and
// desk.js cannot tell them apart: both show a site in an element of the window, say which pages have begun in it and where it
// is going, and reach what a page may not reach by itself.
import { settle } from "./rules.js";

/** @import { Ears, Move, Page } from "../shared/helper.ts" */

export const { version } = chrome.runtime.getManifest();
const tab = (await chrome.tabs.getCurrent()).id;

// Written by the launcher on this laptop, and written again when the port or the key changes, or the tunnel does.
const own = (/** @type {string} */ file) =>
  fetch(file, { cache: "no-store" })
    .then((r) => r.json())
    .catch(() => null);
/** Where the desk is. @returns {Promise<{ origin: string, key: string } | null>} */
export const known = () => own("config.json");
/** What is known about the way to it. @returns {Promise<{ state: string, text?: string } | null>} */
export const news = () => own("status.json");
export const follow = (/** @type {() => void} */ f) => void setInterval(f, 4000);
/** Who answers at the desk's address: 200 the desk, 401 one with another key, 0 somebody else. While the desk is away anyone could
 *  listen there, so it is not told the key, but has to show that it knows it (server/http.ts). */
export async function knock({ origin, key }) {
  const bytes = (/** @type {string} */ s) => new TextEncoder().encode(s),
    word = crypto.randomUUID();
  const r = await fetch(origin + "/health?prove=" + word, { cache: "no-store", signal: AbortSignal.timeout(5000) }),
    { app, port, proof } = (await r.json().catch(() => null)) ?? {};
  if (app !== "ocsr" || !proof) return 0;
  const by = await crypto.subtle.importKey("raw", bytes(key), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]),
    want = new Uint8Array(await crypto.subtle.sign("HMAC", by, bytes(`desk ${port} ${word}`)));
  return proof === [...want].map((b) => b.toString(16).padStart(2, "0")).join("") ? 200 : 401;
}
/** What the desk should know about an app that holds its window, what it asks of it, and what it hears from it. Here is none.
 * @type {any} */
export const app = undefined;
export const ask = (/** @type {import("../shared/helper.ts").AppAsk} */ _) => {};
export const hear = (/** @type {(m: import("../shared/helper.ts").FromHelper) => void} */ _) => {};
export const opened = () => {};
export const place = (/** @type {string} */ _) => {};
export const veil = (/** @type {boolean} */ _) => {};
/** What the reader chose for single sites. */
export const mind = (/** @type {Record<string, import("../shared/helper.ts").Host>} */ _) => {};
/** What has to be in force before the app opens. */
export const ready = settle;
/** In the app: the way to the machine. In a browser the launcher looks after it. @type {import("../shared/link.ts").Link | undefined} */
export const link = undefined;
/** The desk's look, for what is around the page. */
export const look = (/** @type {{ dark: boolean, colors: Record<string, string> }} */ _) => {};

/* ── The element that shows a site ───────────────────────────────────────── */

/** @type {Map<HTMLIFrameElement, { url: string, frameId: number, port: any }>} */
const views = new Map();
const byFrame = (/** @type {number} */ frameId) => [...views].find(([, v]) => v.frameId === frameId);

export function view(/** @type {string} */ url) {
  const frame = document.createElement("iframe");
  // Sandboxed so that a page can do everything except send the whole window somewhere else.
  frame.setAttribute(
    "sandbox",
    "allow-scripts allow-same-origin allow-forms allow-popups allow-popups-to-escape-sandbox allow-modals allow-downloads allow-pointer-lock allow-presentation allow-storage-access-by-user-activation",
  );
  Object.assign(frame, {
    name: "ocsr " + crypto.randomUUID(),
    ariaLabel: "Website",
    // The last: whoever writes in the code goes on writing there, also when a page that has just come wants the keyboard.
    allow:
      "clipboard-write *; fullscreen *; autoplay *; encrypted-media *; picture-in-picture *; focus-without-user-activation 'none'",
  });
  views.set(frame, { url, frameId: 0, port: null });
  frame.src = url;
  return frame;
}
export function close(/** @type {HTMLIFrameElement} */ frame) {
  views.delete(frame);
  frame.remove();
}
export function go(/** @type {HTMLIFrameElement} */ frame, /** @type {string} */ url, replace = false) {
  if (replace) frame.contentWindow.location.replace(url);
  else frame.contentWindow.location.href = url;
}
/** Zoom works as the browser's own does: the page is laid out again at another size, so text stays sharp. */
export function lay(/** @type {HTMLElement} */ frame, [x, y, w, h], zoom = 1) {
  const px = (/** @type {number} */ n) => n / zoom + "px";
  Object.assign(frame.style, { zoom, left: px(x), top: px(y), width: px(w), height: px(h) });
}

/** From here, a page of any site can be asked, and with `signed` as the reader who is signed in there. */
export const get = (/** @type {string} */ url, { signed = undefined, ms = 8000 } = {}) =>
  fetch(url, {
    credentials: signed === undefined ? "same-origin" : signed ? "include" : "omit",
    signal: AbortSignal.timeout(ms),
  });

/* ── What happens in them ────────────────────────────────────────────────── */

/** A frame of our own that nobody writes in, for all that is said to a page. What the reader types in the desk counts for the window
    around it, and a message that leaves a window right after a key or a click tells the browser that somebody has clicked in the
    page that gets it: that page could take the keyboard out of the code, or open windows. */
const quiet = document.createElement("iframe");
quiet.hidden = true;
quiet.src = "quiet.html";
await new Promise((done) => {
  quiet.onload = done;
  document.body.append(quiet);
});
/** @type {typeof chrome} */
const calm = /** @type {any} */ (quiet.contentWindow).chrome;

export function listen(/** @type {Ears} */ ears) {
  calm.runtime.onConnect.addListener(async (/** @type {any} */ port) => {
    if (port.sender.tab?.id !== tab) return;
    const frameId = port.sender.frameId;
    let gone = false;
    port.onDisconnect.addListener(() => (gone = true));
    // A new frame carries the name we gave it. It is read before any script of the page has run, so it can be believed.
    for (const [frame, v] of views) if (frame.name === port.name && !v.port) v.frameId = frameId;
    const main = byFrame(frameId),
      wrote = main && cookies(port);
    let view = main?.[0] ?? null;
    if (main) {
      main[1].port = port;
      port.onDisconnect.addListener(() => {
        if (main[1].port === port) main[1].port = null;
      });
    } else {
      // A frame within a page, or within the app (a video player): find whose it is.
      const frames = new Map(
        (await chrome.webNavigation.getAllFrames({ tabId: tab })).map((f) => [f.frameId, f.parentFrameId]),
      );
      let at = frameId;
      while (frames.get(at) > 0) at = frames.get(at);
      if (gone) return;
      view = byFrame(at)?.[0] ?? null;
    }
    /** @type {Page} */
    const page = {
      url: port.sender.url,
      view,
      top: !!main,
      post: (m) => port.postMessage(m),
      hear: () => {},
      left: () => {},
      ink: () =>
        calm.scripting.executeScript({
          target: { tabId: tab, documentIds: [port.sender.documentId] },
          files: ["darkreader.js"],
          injectImmediately: true,
        }),
    };
    port.onDisconnect.addListener(() => page.left());
    port.onMessage.addListener((/** @type {any} */ m) => (m.say === "wrote" ? wrote?.(m) : page.hear(m)));
    ears.page(page);
  });
  calm.runtime.onMessage.addListener((m, sender, reply) => {
    const answer = m && sender.tab?.id === tab && ears.asked(m, sender.url);
    if (!answer) return;
    void answer.then(reply, () => reply(null));
    return true;
  });

  chrome.webNavigation.onBeforeNavigate.addListener((d) => {
    if (d.tabId !== tab || d.parentFrameId !== 0) return;
    if (!byFrame(d.frameId))
      for (const v of views.values())
        if (!v.frameId && v.url === d.url) {
          v.frameId = d.frameId;
          break;
        }
    const at = byFrame(d.frameId);
    if (at) ears.move(at[0], { at: "loading", url: d.url });
  });
  /** @param {(v: { url: string }, d: any) => Move} f */
  const watch = (f) => (/** @type {any} */ d) => {
    const at = d.tabId === tab && d.frameId !== 0 && byFrame(d.frameId);
    if (at) ears.move(at[0], f(at[1], d));
  };
  chrome.webNavigation.onCommitted.addListener(watch((v, d) => ({ at: "arrived", url: (v.url = d.url) })));
  // Readable is enough: pictures and advertisements may take as long as they like.
  for (const when of ["onDOMContentLoaded", "onCompleted"])
    chrome.webNavigation[when].addListener(watch((v) => ({ at: "ready", url: v.url })));
  // "Aborted" is a page that was left before it arrived, or a file that was saved instead.
  chrome.webNavigation.onErrorOccurred.addListener(
    watch((_, d) =>
      d.error === "net::ERR_ABORTED"
        ? { at: "left", url: d.url }
        : { at: "failed", url: d.url, error: d.error.replace("net::ERR_", "") },
    ),
  );
}

/** Cookies for the scripts of a page, which the browser sends from here but does not show (see cookies.js). They go to that
    page alone, never to the app. Returns what to do when the page wrote one. @param {any} port */
function cookies(port) {
  const url = port.sender.url,
    host = URL.parse(url)?.hostname ?? "",
    wrote = new Map();
  let timer = 0;
  const bring = async () => {
    timer = 0;
    const mine = new Map(wrote),
      all = (await chrome.cookies.getAll({ url })).filter((c) => !c.httpOnly);
    wrote.clear();
    try {
      port.postMessage({ ask: "cookies", list: all.map((c) => c.name + "=" + c.value) });
    } catch {}
    for (const { name, value, path, storeId, expirationDate, hostOnly, domain, sameSite } of all)
      if (sameSite === "no_restriction" && mine.has(name))
        await chrome.cookies
          .set({ url, name, value, path, storeId, expirationDate, ...(hostOnly ? {} : { domain }), ...mine.get(name) })
          .catch(() => {});
  };
  const soon = () => (timer ||= setTimeout(bring, 40)),
    moved = ({ cookie }) => {
      if (("." + host).endsWith("." + cookie.domain.replace(/^\./, ""))) soon();
    };
  chrome.cookies.onChanged.addListener(moved);
  port.onDisconnect.addListener(() => chrome.cookies.onChanged.removeListener(moved));
  void bring();
  return ({ name, secure, sameSite }) => {
    if (/^(lax|strict|unspecified)$/.test(sameSite)) wrote.set(name, { secure, sameSite });
    soon();
  };
}

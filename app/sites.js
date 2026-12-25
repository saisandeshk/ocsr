// What websites get in the app. Each is a view of its own, as a tab is in a browser, in a session of their own: it keeps their
// sign-ins, and never sees the key of the desk. Here is what they may do, where their windows and files go, and the line between
// their pages and the window.
import { app, BrowserWindow, dialog, ipcMain, session, shell, webContents } from "electron";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { menu } from "./menu.js";

const web = (/** @type {string} */ url) => /^https?:\/\//i.test(url);
/** Addresses that the desk itself sends a view to: only these may ask the desk for something. @type {Set<string>} */
const sent = new Set();
/** Files that the reader wants on the laptop, not in the workspace. @type {Set<string>} */
const wanted = new Set();
/** Addresses the desk has sent a view to in the last minute. A file that comes from one is what the reader asked for. @type {Set<string>} */
const meant = new Set();
/** The last pages that were gone to. Only a page may ask for a name and a password: a picture in it could pretend to be one. */
const pages = /** @type {string[]} */ ([]);
export const isPage = (/** @type {string} */ url) => pages.includes(url);
/** This laptop itself, and the reader's programs on the machine (shared/ports.ts). */
const inner = /(^|\.)localhost$|^127\.|^0\.0\.0\.0$|^\[::1\]$/;
/** Who sends a page where it goes now. That need not be the page itself: a site steers the small window that it has opened.
 *  @type {WeakMap<Electron.WebContents, string>} */
const led = new WeakMap();
/** An empty frame has no address yet, but is of the page around it. */
const hostOf = (/** @type {Electron.WebFrameMain | null | undefined} */ f) =>
  URL.parse(f?.url || "")?.hostname || URL.parse(f?.origin || "")?.hostname || "";
/** The view that a small window belongs to. @type {WeakMap<Electron.WebContents, Electron.WebContents>} */
const opener = new WeakMap();

/* ── What the reader has done ────────────────────────────────────────────── */

/** When a button or a key was last pressed in a page, and what the page has been given for it. Electron says so before the page
 *  hears of it, and nothing that a page makes up counts. @type {WeakMap<Electron.WebContents, { at: number, given: Set<string> }>} */
const touched = new WeakMap();
const all = ["window", "mail", "file", "login"];
/** `given`: what this touch is no reason for. */
export const touch = (/** @type {Electron.WebContents} */ c, /** @type {string[]} */ given = []) =>
  void touched.set(c, { at: Date.now(), given: new Set(given) });
/** The desk has moved this page. It may ask who the reader is, and nothing else. */
const sentBy = (/** @type {Electron.WebContents} */ c) => touch(c, ["window", "mail", "file"]);
const lately = (/** @type {Electron.WebContents} */ c, ms = 5000) => Date.now() - (touched.get(c)?.at ?? 0) < ms;
/** Once for each touch, as in every browser: else a page could fill the screen, the workspace and the reader's mail by itself. */
export function earned(/** @type {Electron.WebContents} */ c, /** @type {string} */ what, ms = 5000) {
  const given = touched.get(c)?.given;
  if (!given || given.has(what) || !lately(c, ms)) return false;
  given.add(what);
  return true;
}
function feel(/** @type {Electron.WebContents} */ c) {
  c.on("before-mouse-event", (_, m) => void (m.type === "mouseDown" && touch(c)));
  // With Esc one leaves a page, and it gets nothing for that.
  c.on("before-input-event", (_, k) => {
    if (k.type === "keyDown" && !k.isAutoRepeat) touch(c, k.key === "Escape" ? all : []);
  });
}

/**
 * @param {{ window: () => BrowserWindow | null, ours: (e: any) => boolean, tell: (name: string, ...what: any[]) => void, link: import("./link.js").Link, helper: string, quiet: import("./quiet.js").Quiet }} o
 */
export function sites({ window, ours, tell, link, helper, quiet }) {
  const them = session.fromPartition("persist:sites"),
    desk = () => link.config && { ...link.config, host: new URL(link.config.origin).host };
  /** The host of the page that asks. */
  const from = (
    /** @type {Electron.OnBeforeSendHeadersListenerDetails | Electron.OnBeforeRequestListenerDetails} */ d,
  ) =>
    (d.resourceType === "mainFrame" ? d.webContents && led.get(d.webContents) : hostOf(d.frame)) ||
    URL.parse(d.referrer || "")?.hostname ||
    "";

  /* ── The desk's own requests carry its key ─────────────────────────────── */
  // A cookie would not do: to the browser inside, the desk lies in a window of another origin. Only what the desk's page asks for,
  // and the page itself; not what a player inside it would like to have. The browser says who asks, and no page can change that:
  // a frame that a player has sent to the desk stands on the desk's address, but it is the player who sends it on.
  session.defaultSession.webRequest.onBeforeSendHeaders((d, done) => {
    const at = desk(),
      to = URL.parse(d.url);
    if (!at || to?.host !== at.host) return done({});
    const first = d.resourceType === "subFrame" && d.frame?.parent === window()?.webContents.mainFrame,
      its =
        d.requestHeaders["Sec-Fetch-Site"] !== "cross-site" &&
        (d.frame ? d.frame.origin : URL.parse(d.referrer || "")?.origin) === at.origin;
    done(first || its ? { requestHeaders: { ...d.requestHeaders, Authorization: "Bearer " + at.key } } : {});
  });

  /** The host of the page that a request, or a frame, belongs to. */
  const topOf = (/** @type {number | undefined} */ id) =>
    URL.parse((id && webContents.fromId(id)?.getURL()) || "")?.hostname ?? "";
  // The players inside the desk are other people's pages too.
  session.defaultSession.webRequest.onBeforeRequest((d, done) => {
    const by = d.frame?.url || d.referrer;
    done((web(by) && !by.startsWith(link.config?.origin ?? "-") && quiet.answer(d, by, "")) || {});
  });
  ipcMain.on("quiet", (e, url) => {
    e.returnValue = whose(e) === undefined ? null : quiet.dress(String(url), topOf(e.sender.id));
  });
  ipcMain.handle("quiet:more", (e, url, seen) => {
    const list = (/** @type {any} */ l) => (Array.isArray(l) ? l.slice(0, 20_000).map(String) : []);
    return whose(e) === undefined
      ? null
      : quiet.dress(String(url), topOf(e.sender.id), {
          classes: list(seen?.classes),
          ids: list(seen?.ids),
          hrefs: list(seen?.hrefs),
        });
  });

  /* ── What sites ask for ────────────────────────────────────────────────── */
  them.webRequest.onBeforeRequest((d, done) => {
    const at = desk(),
      to = URL.parse(d.url);
    if (d.resourceType === "mainFrame") (pages.splice(0, pages.length > 60 ? 1 : 0), pages.push(d.url));
    if (!at || !to) return done({});
    // The desk is no website's business.
    if (to.host === at.host && !(d.resourceType === "mainFrame" && sent.has(d.url))) return done({ cancel: true });
    // The reader's own programs open as p8080.localhost and the desk's port (shared/ports.ts). When their pages ask another
    // program on the machine, that goes the same way.
    if (/^(localhost|127\.0\.0\.1|0\.0\.0\.0)$/.test(to.hostname) && from(d).endsWith(".localhost")) {
      const s = /^(https|wss):$/.test(to.protocol) ? "s" : "p",
        scheme = to.protocol.startsWith("ws") ? "ws" : "http",
        port = to.port || (s === "s" ? "443" : "80");
      const there = `${scheme}://${s}${port}.localhost:${new URL(at.origin).port}${to.pathname}${to.search}`;
      return done({ redirectURL: there });
    }
    done(quiet.answer(d, d.frame?.url || d.referrer, topOf(d.webContentsId)) ?? {});
  });
  them.webRequest.onBeforeSendHeaders((d, done) => {
    const at = desk(),
      to = URL.parse(d.url),
      headers = d.requestHeaders,
      by = headers["Sec-Fetch-Site"], // "none": nobody but this app
      near = inner.test(from(d));
    // What runs on this laptop or on the machine is no website's business. Brave keeps it from them too.
    if (d.resourceType !== "mainFrame" && by === "cross-site" && !near && inner.test(to?.hostname ?? ""))
      return done({ cancel: true });
    if (at && to) {
      if (to.host === at.host && sent.delete(d.url)) headers.Authorization = "Bearer " + at.key;
      // A site may lead to a program of the reader's, but not send it orders in their name.
      else if (
        to.hostname.endsWith(".localhost") &&
        to.port === new URL(at.origin).port &&
        (near || by === "none" || by === "same-origin")
      )
        headers["x-ocsr-pass"] = at.key;
    }
    done({ requestHeaders: headers });
  });
  const may = new Set(["fullscreen", "pointerLock", "clipboard-sanitized-write", "storage-access"]);
  // Where a small window's page fills the screen, nothing would say any more whose it is.
  them.setPermissionRequestHandler((c, what, done) => done(may.has(what) && !(what === "fullscreen" && opener.has(c))));
  them.setPermissionCheckHandler((_, what) => may.has(what));
  const mine = new Set(["clipboard-read", "notifications"]),
    ok = (/** @type {string} */ what, /** @type {string} */ url) =>
      may.has(what) || (mine.has(what) && !!link.config && URL.parse(url)?.origin === link.config.origin);
  session.defaultSession.setPermissionRequestHandler((_, what, done, d) => done(ok(what, d.requestingUrl)));
  session.defaultSession.setPermissionCheckHandler((_, what, url) => ok(what, url));

  /* ── Files ─────────────────────────────────────────────────────────────── */
  them.on("will-download", (e, item, by) => {
    const url = item.getURL();
    if (wanted.delete(url)) return; // then the reader says where
    const asked = item.getURLChain().some((u) => meant.has(u)) || (!!by && earned(by, "file", 30_000));
    if (!web(url) && asked) return; // the page has made it itself, and nobody else could fetch it
    e.preventDefault();
    if (web(url))
      tell("view", (by && opener.get(by))?.id ?? by?.id, { at: "file", url, name: item.getFilename(), self: !asked });
  });
  // What a result or a player in the desk has to give needs a touch too. The desk's own files do not.
  session.defaultSession.on("will-download", (e, item, by) => {
    const own = link.config && URL.parse(item.getURL())?.origin === link.config.origin;
    if (!own && !(by && earned(by, "file", 30_000))) e.preventDefault();
  });

  /* ── The line between a page and the window ────────────────────────────── */
  /** @type {Map<string, Electron.WebFrameMain>} */
  const lines = new Map();
  /** @type {Map<string, (v?: any) => void>} */
  const waiting = new Map();
  const later = (/** @type {string} */ key, /** @type {number} */ ms) =>
    new Promise((done) => {
      const end = (/** @type {any} */ v) => {
        clearTimeout(timer);
        waiting.delete(key);
        done(v ?? null);
      };
      const timer = setTimeout(end, ms);
      waiting.set(key, end);
    });
  /** The number of the view a message comes from, 0 for a player inside the desk; undefined when it is from nowhere we know. */
  const whose = (/** @type {Electron.IpcMainEvent | Electron.IpcMainInvokeEvent} */ e) => {
    const w = window();
    if (!w || !e.senderFrame) return;
    if (e.sender === w.webContents) return e.senderFrame === w.webContents.mainFrame ? undefined : 0;
    return e.sender.getType() === "webview" && e.sender.hostWebContents === w.webContents ? e.sender.id : undefined;
  };
  ipcMain.on("page", (e, id, m) => {
    const view = whose(e),
      frame = e.senderFrame;
    if (view === undefined || !frame || typeof id !== "string" || typeof m?.say !== "string") return;
    const known = lines.get(id);
    // A name belongs to the page that came with it.
    if (known ? known !== frame : m.say !== "begun") return;
    // These act for the reader. The helper's scripts send them only after a touch; here it is certain that there was one.
    if (/^(key|code|take|open|note)$/.test(m.say) && !lately(e.sender)) return;
    if (m.say === "gone") lines.delete(id);
    else lines.set(id, frame);
    tell("page", { view, top: !!view && frame === e.sender.mainFrame, url: frame.url }, id, m);
  });
  const post = (/** @type {string} */ id, /** @type {any} */ m) => {
    try {
      const frame = lines.get(id);
      if (frame && /^(take|reload|traverse)$/.test(m.ask)) sentBy(webContents.fromFrame(frame)); // chosen in the desk
      frame?.send("page", id, m);
    } catch {
      lines.delete(id); // it is gone, and could not say so
    }
  };
  ipcMain.on("post", (e, id, m) => ours(e) && post(id, m));
  // A finger on the glass is not among the events of a mouse.
  ipcMain.on("touch", (e) => whose(e) !== undefined && touch(e.sender));
  const dye = readFileSync(join(helper, "darkreader.js"), "utf8");
  ipcMain.handle("ink", (e, id) => {
    if (!ours(e)) return;
    post(id, { ask: "dye", code: dye });
    return later("dyed " + id, 5000);
  });
  ipcMain.on("dyed", (_, id) => waiting.get("dyed " + id)?.());
  let asked = 0;
  ipcMain.handle("page:ask", (e, m) => {
    if (whose(e) === undefined || JSON.stringify(m ?? null).length > 1e5) return null;
    tell("asked", ++asked, m, e.senderFrame?.url);
    return later("asked " + asked, 15_000);
  });
  ipcMain.on("answer", (e, n, v) => ours(e) && waiting.get("asked " + n)?.(v));

  ipcMain.on("go", (e, n, url, replace) => {
    if (!ours(e) || !web(url)) return;
    if (link.config && url.startsWith(link.config.origin + "/api/ports/go?")) sent.add(url);
    meant.add(url);
    setTimeout(() => meant.delete(url), 60_000);
    const view = n && webContents.fromId(n);
    if (!view || view.hostWebContents !== window()?.webContents) return;
    sentBy(view);
    if (replace)
      view.executeJavaScript(`location.replace(${JSON.stringify(url)})`, true).catch(() => view.loadURL(url));
    else view.loadURL(url).catch(() => {}); // the view says what went wrong
  });
  ipcMain.handle("get", async (e, url, signed, ms) => {
    if (!ours(e) || !web(url)) throw new Error("Not an address");
    const r = await them.fetch(url, {
      credentials: signed ? "include" : "omit",
      signal: AbortSignal.timeout(Math.min(Number(ms) || 8000, 30 * 60_000)),
    });
    const headers = {};
    for (const h of ["content-type", "content-disposition"]) if (r.headers.has(h)) headers[h] = r.headers.get(h);
    return { status: r.status, headers, data: await r.arrayBuffer() };
  });
}

/** What the window and all that is in it may do, and where what they open goes. */
export function guard(/** @type {BrowserWindow} */ win, /** @type {import("./link.js").Link} */ link) {
  // The window stays on its own page. What the desk opens in a new window is for the browser the reader uses every day.
  feel(win.webContents);
  speak(win.webContents, win);
  win.webContents.on("will-navigate", (e) => e.preventDefault());
  win.webContents.setWindowOpenHandler(({ url, referrer }) => {
    const at = link.config,
      own = (/** @type {string} */ u) => !!at && URL.parse(u)?.origin === at.origin;
    if (!/^(https?|mailto):/i.test(url) || !earned(win.webContents, "window")) return { action: "deny" };
    // A file of the desk that is wanted on the laptop. The other browser has no key to it.
    if (at && own(url) && own(referrer.url) && !url.startsWith(at.origin + "/api/ports/"))
      win.webContents.downloadURL(url, { headers: { Authorization: "Bearer " + at.key } });
    else void shell.openExternal(url);
    return { action: "deny" };
  });
  win.webContents.on("will-frame-navigate", (e) => {
    // The desk's own frame stays with the desk.
    if (
      !e.isMainFrame &&
      e.frame?.parent === win.webContents.mainFrame &&
      URL.parse(e.url)?.origin !== link.config?.origin
    )
      e.preventDefault();
  });
  win.webContents.on("will-attach-webview", (e, prefs, params) => {
    if (params.partition !== "persist:sites" || !web(params.src)) return e.preventDefault();
    for (const k of Object.keys(prefs))
      if (/preload|node|webSecurity|insecure|experimental|blink/i.test(k)) delete prefs[k];
    Object.assign(prefs, {
      preload: join(app.getPath("userData"), "preload.cjs"),
      sandbox: true,
      contextIsolation: true,
      nodeIntegration: false,
      nodeIntegrationInSubFrames: true,
      webSecurity: true,
      webviewTag: false,
      plugins: true, // the browser's own PDF reader
    });
  });
  win.webContents.on("did-attach-webview", (_, view) => {
    const tell = (/** @type {any} */ m) => !win.isDestroyed() && win.webContents.mainFrame.send("view", view.id, m);
    const save = (/** @type {string} */ url) => {
      wanted.add(url);
      view.downloadURL(url);
    };
    menu(view, (m) => tell({ at: "menu", menu: m }), tell, save);
    view.on("before-input-event", (e, k) => {
      if (k.type !== "keyDown" || !(k.key === "F12" || (k.control && k.shift && k.key.toLowerCase() === "i"))) return;
      e.preventDefault();
      if (view.isDevToolsOpened()) view.closeDevTools();
      else view.openDevTools({ mode: "detach" });
    });
    sentBy(view);
    hold(view, win, tell, save);
  });
}
/** What a page says in a box of its own, with alert() and the like. Electron shows it under our sign and without a word of whose it
 *  is, as often as the page likes. It has no public way to change that: if this event gets another name, its own box is back. */
function speak(/** @type {Electron.WebContents} */ c, /** @type {BrowserWindow} */ win) {
  const over = () => BrowserWindow.fromWebContents(c) ?? win,
    host = (/** @type {Electron.WebFrameMain | null} */ f) => hostOf(f) || "A page in the desk",
    /** How often each has spoken; -1: the reader has heard enough. @type {Map<string, number>} */
    said = new Map(),
    any = /** @type {any} */ (c);
  any.removeAllListeners("-run-dialog");
  any.on("-run-dialog", async (/** @type {any} */ { frame, dialogType, messageText }, /** @type {any} */ done) => {
    const who = host(frame),
      n = said.get(who) ?? 0;
    if (n < 0) return done(false, "");
    said.set(who, n + 1);
    const { response, checkboxChecked } = await dialog.showMessageBox(over(), {
      message: `${who} says`,
      detail: messageText.slice(0, 2000),
      buttons: dialogType === "confirm" ? ["OK", "Cancel"] : ["OK"],
      defaultId: 0,
      cancelId: dialogType === "confirm" ? 1 : 0,
      ...(n && { checkboxLabel: "Say no more until this tab is opened again" }),
    });
    if (checkboxChecked) said.set(who, -1);
    if (!c.isDestroyed()) done(!response, "");
  });
  // It may ask the reader to stay, but not keep them.
  c.on("will-prevent-unload", (e) => {
    const stay = dialog.showMessageBoxSync(over(), {
      message: `Leave ${hostOf(c.mainFrame) || "this page"}?`,
      detail: "What you have typed there may be lost.",
      buttons: ["Leave", "Stay"],
      defaultId: 0,
      cancelId: 1,
    });
    if (!stay) e.preventDefault();
  });
}
/** What holds for a view, and for every window that comes out of it. */
function hold(/** @type {Electron.WebContents} */ c, /** @type {BrowserWindow} */ win, tell, save) {
  feel(c);
  speak(c, win);
  c.on("did-start-navigation", (e) => void (e.isMainFrame && !e.isSameDocument && led.set(c, hostOf(e.initiator))));
  c.on("will-navigate", (e) => {
    if (web(e.url) || (opener.has(c) && /^(about|blob):/.test(e.url))) return;
    e.preventDefault();
    if (/^mailto:/i.test(e.url) && earned(c, "mail")) void shell.openExternal(e.url);
  });
  c.setWindowOpenHandler((d) => (earned(c, "window") ? windows(win, d, tell, save) : { action: "deny" }));
  c.on("did-create-window", (small) => {
    const its = small.webContents;
    opener.set(its, opener.get(c) ?? c);
    // It has no field for its address and could pretend to be anybody's, so its title begins with whose it is.
    const name = () => {
      const { host } = URL.parse(its.getURL()) ?? {};
      small.setTitle([host || URL.parse(c.getURL())?.host, its.getTitle()].filter(Boolean).join(" – "));
    };
    small.on("page-title-updated", (e) => {
      e.preventDefault();
      name();
    });
    its.on("did-navigate", name);
    name();
    hold(its, win, tell, save);
  });
}
/** A small window that a site opens to sign someone in, or to ask something, has to be able to speak with the page that opened it.
 *  Everything else that would be a new tab opens beside the code. */
function windows(win, { url, disposition, features }, tell, save) {
  const small = disposition === "new-window" || /\b(width|height|popup)\b/.test(features);
  if (small || url === "about:blank")
    return {
      action: /** @type {const} */ ("allow"),
      overrideBrowserWindowOptions: {
        parent: win,
        autoHideMenuBar: true,
        backgroundColor: "#ffffff",
        webPreferences: {
          sandbox: true,
          contextIsolation: true,
          nodeIntegration: false,
          webviewTag: false,
          preload: undefined,
        },
      },
    };
  if (web(url)) {
    // site.js opens links by itself. What still comes with Ctrl is a file that the reader wants on the laptop.
    if (disposition === "background-tab") save(url);
    else tell({ at: "opens", url });
  }
  return { action: /** @type {const} */ ("deny") };
}

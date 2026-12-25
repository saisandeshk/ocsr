// What websites get in the app. Each is a view of its own, as a tab is in a browser, in a session of their own: it keeps their
// sign-ins, and never sees the key of the desk. Here is what they may do, where their windows and files go, and the line between
// their pages and the window.
import { app, BrowserWindow, ipcMain, session, shell, webContents } from "electron";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { menu } from "./menu.js";

const web = (/** @type {string} */ url) => /^https?:\/\//i.test(url);
/** Addresses that the desk itself sends a view to: only these may ask the desk for something. @type {Set<string>} */
const sent = new Set();
/** Files that the reader wants on the laptop, not in the workspace. @type {Set<string>} */
const wanted = new Set();
/** The last pages that were gone to. Only a page may ask for a name and a password: a picture in it could pretend to be one. */
const pages = /** @type {string[]} */ ([]);
export const isPage = (/** @type {string} */ url) => pages.includes(url);

/**
 * @param {{ window: () => BrowserWindow | null, ours: (e: any) => boolean, tell: (name: string, ...what: any[]) => void, link: import("./link.js").Link, helper: string, quiet: import("./quiet.js").Quiet }} o
 */
export function sites({ window, ours, tell, link, helper, quiet }) {
  const them = session.fromPartition("persist:sites"),
    desk = () => link.config && { ...link.config, host: new URL(link.config.origin).host };
  const from = (/** @type {any} */ d) => URL.parse(d.frame?.url || d.referrer || "");

  /* ── The desk's own requests carry its key ─────────────────────────────── */
  // A cookie would not do: to the browser inside, the desk lies in a window of another origin. Only what the desk's page asks for,
  // and the page itself; not what a player inside it would like to have.
  session.defaultSession.webRequest.onBeforeSendHeaders((d, done) => {
    const at = desk(),
      to = URL.parse(d.url);
    if (!at || to?.host !== at.host) return done({});
    const first = d.resourceType === "subFrame" && d.frame?.parent === window()?.webContents.mainFrame,
      its = d.frame ? d.frame.origin === at.origin : from(d)?.origin === at.origin;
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
    if (/^(localhost|127\.0\.0\.1|0\.0\.0\.0)$/.test(to.hostname) && from(d)?.hostname.endsWith(".localhost")) {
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
      headers = d.requestHeaders;
    if (at && to) {
      if (to.host === at.host && sent.delete(d.url)) headers.Authorization = "Bearer " + at.key;
      else if (to.hostname.endsWith(".localhost") && to.port === new URL(at.origin).port)
        if (d.resourceType === "mainFrame" || from(d)?.hostname.endsWith(".localhost")) headers["x-ocsr-pass"] = at.key;
    }
    done({ requestHeaders: headers });
  });
  const may = new Set(["fullscreen", "pointerLock", "clipboard-sanitized-write", "storage-access"]);
  them.setPermissionRequestHandler((_, what, done) => done(may.has(what)));
  them.setPermissionCheckHandler((_, what) => may.has(what));
  const mine = new Set([...may, "clipboard-read", "notifications"]);
  session.defaultSession.setPermissionRequestHandler((_, what, done, d) =>
    done(
      may.has(what) || (mine.has(what) && !!link.config && URL.parse(d.requestingUrl)?.origin === link.config.origin),
    ),
  );

  /* ── Files ─────────────────────────────────────────────────────────────── */
  them.on("will-download", (e, item, by) => {
    const url = item.getURL();
    if (wanted.delete(url) || !web(url)) return; // then the reader says where
    e.preventDefault();
    tell("view", by?.id, { at: "file", url, name: item.getFilename() });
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
    if (m.say === "gone") lines.delete(id);
    else lines.set(id, frame);
    tell("page", { view, top: !!view && frame === e.sender.mainFrame, url: frame.url }, id, m);
  });
  const post = (/** @type {string} */ id, /** @type {any} */ m) => {
    try {
      lines.get(id)?.send("page", id, m);
    } catch {
      lines.delete(id); // it is gone, and could not say so
    }
  };
  ipcMain.on("post", (e, id, m) => ours(e) && post(id, m));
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
    if (link.config && url.startsWith(link.config.origin + "/")) sent.add(url);
    const view = n && webContents.fromId(n);
    if (!view || view.hostWebContents !== window()?.webContents) return;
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
  const outside = (/** @type {string} */ url) => /^(https?|mailto):/i.test(url) && void shell.openExternal(url);
  // The window stays on its own page. What the desk opens in a new window is for the browser the reader uses every day.
  win.webContents.on("will-navigate", (e) => e.preventDefault());
  win.webContents.setWindowOpenHandler(({ url }) => {
    outside(url);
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
    view.on("will-navigate", (e) => {
      if (web(e.url)) return;
      e.preventDefault();
      if (/^mailto:/i.test(e.url)) outside(e.url);
    });
    view.setWindowOpenHandler(({ url, disposition, features }) =>
      windows(win, { url, disposition, features }, tell, save),
    );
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

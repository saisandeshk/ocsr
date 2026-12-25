// ocsr as an application on the laptop: one window with the desk in it, and the way to the machine it runs on. The window's page is
// the helper's (helper/desk.html), the same as in a browser; what differs is in window/host.js. The desk itself, with all that it
// knows and can do, comes from the machine, so this program stays small and seldom changes.
import { app, BrowserWindow, ipcMain, Menu, nativeTheme, net, powerMonitor, protocol } from "electron";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { laptop, read, save } from "./folder.js";
import { Link } from "./link.js";
import { guard, sites } from "./sites.js";
import { Update } from "./update.js";

const here = import.meta.dirname;
/** What the desk's page may count on in this app. Raise it when window/host.js or `shell` can do more. */
const LEVEL = 1;
const BAR = 43; // the desk's top bar, which is the window's title bar here

app.setPath("userData", join(laptop, "app"));
app.setName("ocsr");
app.setAppUserModelId("io.github.saisandeshk.ocsr");
// To a site this is the browser that it is, not a program it has never heard of.
app.userAgentFallback = app.userAgentFallback.replace(/ (?:ocsr|Electron)\/\S+/g, "");
// The built app encrypts its cookies. On Linux the key would come from the desktop's portal or its keyring, and while one of them is
// locked, or does not answer, no request goes out at all. So the key there is Chromium's own, which anyone can know: what protects
// the cookies on Linux is that the folder is the user's alone.
if (process.platform === "linux") {
  app.commandLine.appendSwitch("disable-features", "DbusSecretPortal");
  app.commandLine.appendSwitch("password-store", "basic");
}
protocol.registerSchemesAsPrivileged([
  { scheme: "ocsr", privileges: { standard: true, secure: true, supportFetchAPI: true, codeCache: true } },
]);
if (!app.requestSingleInstanceLock()) app.exit();

const link = new Link(laptop);
const update = new Update(laptop);
/** @type {BrowserWindow | null} */
let win = null;
/** How the window was left. @type {{ x?: number, y?: number, width: number, height: number, full?: boolean, zoom?: number, look?: { dark: boolean, bg: string, ink: string } }} */
const kept = { width: 1440, height: 900, full: true, ...JSON.parse(read(join(laptop, "app.json")) || "{}") };
const keep = (/** @type {Partial<typeof kept>} */ change) => {
  Object.assign(kept, change);
  save(join(laptop, "app.json"), JSON.stringify(kept, null, 2) + "\n");
};

/* ── The window's page ───────────────────────────────────────────────────── */

/** The helper as the machine has it, when this app can carry it; else the one that came with the app. */
const own = app.isPackaged ? join(process.resourcesPath, "helper") : join(here, "../helper");
const helper = (() => {
  const sent = join(laptop, "helper"),
    needs = Number(JSON.parse(read(join(sent, "app.json")) || "{}").level);
  return needs && needs <= LEVEL ? sent : own;
})();
const types = { html: "text/html", js: "text/javascript", css: "text/css", png: "image/png", txt: "text/plain" };
const rules =
  "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self' data: blob:; frame-src http://127.0.0.1:*";
/** @param {Request} r */
function page(r) {
  const name = /^\/([\w-]+(?:\/[\w-]+)*\.(\w+))$/.exec(new URL(r.url).pathname);
  if (!name || !types[name[2]]) return new Response(null, { status: 404 });
  try {
    const body = readFileSync(name[1] === "host.js" ? join(here, "window/host.js") : join(helper, name[1]));
    return new Response(body, {
      headers: { "content-type": types[name[2]] + "; charset=utf-8", "content-security-policy": rules },
    });
  } catch {
    return new Response(null, { status: 404 });
  }
}
/** The preload is one file for the window and for every site: Electron loads it from the disk. */
function preload() {
  const file = join(laptop, "app", "preload.cjs"),
    scripts = ["site.js", "study.js"].map((f) => readFileSync(join(helper, f), "utf8")).join("\n");
  mkdirSync(join(laptop, "app"), { recursive: true });
  writeFileSync(
    file,
    readFileSync(join(here, "preload.cjs"), "utf8").replace("/*SCRIPTS*/", () => scripts),
  );
  return file;
}

function open() {
  const look = kept.look ?? { dark: true, bg: "#09090b", ink: "#c9c9d0" };
  nativeTheme.themeSource = look.dark ? "dark" : "light";
  const w = (win = new BrowserWindow({
    ...{ x: kept.x, y: kept.y, width: kept.width, height: kept.height },
    minWidth: 720,
    minHeight: 480,
    show: false,
    title: "ocsr",
    backgroundColor: look.bg,
    icon: process.platform === "linux" ? join(own, "icons/128.png") : undefined,
    titleBarStyle: "hidden",
    titleBarOverlay: { color: look.bg, symbolColor: look.ink, height: BAR },
    webPreferences: {
      preload: preload(),
      sandbox: true,
      contextIsolation: true,
      webviewTag: true,
      nodeIntegrationInSubFrames: true, // the preload, also in the players inside the desk
      additionalArguments: [
        "--ocsr=" + JSON.stringify({ version: app.getVersion(), platform: process.platform, level: LEVEL, bar: BAR }),
      ],
    },
  }));
  if (kept.full) w.maximize();
  w.once("ready-to-show", () => w.show());
  w.webContents.on("dom-ready", () => w.webContents.setZoomFactor(kept.zoom ?? 1));
  for (const e of /** @type {const} */ (["resized", "moved", "maximize", "unmaximize", "close"]))
    // @ts-ignore: one listener for all of them
    w.on(e, () => keep({ ...(w.isMaximized() || w.isMinimized() ? {} : w.getNormalBounds()), full: w.isMaximized() }));
  w.on("focus", () => link.retry());
  w.on("closed", () => (win = null));
  guard(w, link);
  void w.loadURL("ocsr://window/desk.html");
}
/** Only the page of the window may ask for anything here. */
const ours = (/** @type {Electron.IpcMainEvent | Electron.IpcMainInvokeEvent} */ e) =>
  !!win && e.sender === win.webContents && e.senderFrame === win.webContents.mainFrame;
const on = (/** @type {string} */ name, /** @type {(...a: any[]) => void} */ f) =>
  ipcMain.on(name, (e, ...a) => ours(e) && f(...a));
const answer = (/** @type {string} */ name, /** @type {(...a: any[]) => any} */ f) =>
  ipcMain.handle(name, (e, ...a) => {
    if (!ours(e)) throw new Error("Not from the window");
    return f(...a);
  });
const tell = (/** @type {string} */ name, /** @type {any[]} */ ...what) =>
  win && !win.isDestroyed() && win.webContents.mainFrame.send(name, ...what);

on("look", ({ dark, bg, ink }) => {
  if (![bg, ink].every((c) => /^#[\da-f]{6}$/i.test(c))) return;
  nativeTheme.themeSource = dark ? "dark" : "light";
  win?.setTitleBarOverlay({ color: bg, symbolColor: ink, height: BAR });
  win?.setBackgroundColor(bg);
  keep({ look: { dark: !!dark, bg, ink } });
});

/* ── The way to the machine ──────────────────────────────────────────────── */

answer("known", () => link.config);
answer("news", () => link.status);
answer("knock", async (path) => {
  if (!link.config || !/^\/(health|api\/about)$/.test(path)) return 0;
  const r = await net.fetch(link.config.origin + path, {
    // Only the desk may see the key. Who answers there is not known before it has said so.
    headers: path === "/health" ? {} : { authorization: "Bearer " + link.config.key },
    signal: AbortSignal.timeout(5000),
    cache: "no-store",
  });
  return path === "/health" && (await r.json().catch(() => null))?.app !== "ocsr" ? 0 : r.status;
});
answer("link:status", () => link.status);
answer("link:machines", () => link.machines());
on("link:add", (address) => link.add(String(address)));
on("link:answer", (words) => link.answer(Array.isArray(words) ? words.map(String) : null));
on("link:retry", () => link.retry());
on("link:use", (name) => link.use(String(name)));
on("link:forget", (name) => link.forget(String(name)));
link.on("status", () => {
  tell("link", link.status);
  tell("news");
});
link.on("config", () => tell("news"));

/* ── Starting and ending ─────────────────────────────────────────────────── */

app.on("second-instance", () => {
  if (!win) return open();
  if (win.isMinimized()) win.restore();
  win.focus();
});
app.on("window-all-closed", () => app.quit());
let closing = false;
app.on("before-quit", (e) => {
  if (closing) return;
  closing = true;
  e.preventDefault();
  void Promise.race([link.stop(), new Promise((done) => setTimeout(done, 1500))]).then(() => app.quit());
});
void app.whenReady().then(async () => {
  if (await update.begin()) return app.exit();
  Menu.setApplicationMenu(null); // its keys would come before the desk's
  protocol.handle("ocsr", page);
  sites({ window: () => win, ours, tell, link, helper });
  link.start();
  open();
  powerMonitor.on("resume", () => link.retry());
  powerMonitor.on("unlock-screen", () => link.retry());
});

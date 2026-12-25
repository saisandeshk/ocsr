// ocsr as an application on the laptop: one window with the desk in it, and the way to the machine it runs on. The window's page is
// the helper's (helper/desk.html), the same as in a browser; what differs is in window/host.js. The desk itself, with all that it
// knows and can do, comes from the machine, so this program stays small and seldom changes.
import { app, BrowserWindow, dialog, ipcMain, Menu, nativeTheme, net, powerMonitor, protocol, screen } from "electron";
import { mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { basename, join, resolve } from "node:path";
import { bring, settle } from "./bring.js";
import { laptop, read, save } from "./folder.js";
import { Link } from "./link.js";
import { menu, pick } from "./menu.js";
import { Quiet } from "./quiet.js";
import { earned, guard, isPage, sites, touch } from "./sites.js";
import { Update } from "./update.js";

const here = import.meta.dirname;
/** What the desk's page may count on in this app. Raise it, and helper/app.json with it, whenever window/host.js or `shell` changes in
 *  a way that helper/desk.js relies on: an older app then stays with the page it came with (test/app.past.test.ts). */
const LEVEL = 2;
const BAR = 43; // the desk's top bar, which is the window's title bar here
/** What a dialog of the desk lays over all that is behind it, and how much of it: --veil in client/src/styles/tokens.css. */
const VEIL = { dark: { over: [4, 4, 6], much: 0.6 }, light: { over: [24, 24, 27], much: 0.28 } };

mkdirSync(laptop, { recursive: true, mode: 0o700 });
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
const alone = app.requestSingleInstanceLock();
if (!alone) app.exit();

const link = new Link(laptop);
const update = new Update(laptop);
const quiet = new Quiet(join(laptop, "app", "quiet.bin"), (url) => net.fetch(url));
/** @type {BrowserWindow | null} */
let win = null;
/** How the window was left. @type {{ x?: number, y?: number, width: number, height: number, full?: boolean, zoom?: number, quiet?: boolean, place?: string, look?: { dark: boolean, bg: string, ink: string } }} */
const kept = {
  width: 1280,
  height: 800,
  full: true,
  look: { dark: true, bg: "#09090b", ink: "#c9c9d0" },
  ...JSON.parse(read(join(laptop, "app.json")) || "{}"),
};
const keep = (/** @type {Partial<typeof kept>} */ change) => {
  Object.assign(kept, change);
  save(join(laptop, "app.json"), JSON.stringify(kept, null, 2) + "\n");
};

/* ── The window's page ───────────────────────────────────────────────────── */

try {
  if (alone) settle(laptop); // what the machine has sent the last time, but not under the window of another one
} catch (e) {
  console.error("What the machine has sent could not be put in its place.", e);
}
/** The helper as the machine has it, when this app can carry it; else the one that came with the app. */
const own = app.isPackaged ? join(process.resourcesPath, "helper") : join(here, "../helper");
const helper = (() => {
  const sent = join(laptop, "helper"),
    needs = Number(JSON.parse(read(join(sent, "app.json")) || "{}").level);
  return needs && needs <= LEVEL ? sent : own;
})();
const types = {
  ...{ html: "text/html", js: "text/javascript", css: "text/css", txt: "text/plain" },
  ...{ png: "image/png", woff2: "font/woff2" },
};
const rules =
  "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self' data: blob:; frame-src http://127.0.0.1:*; frame-ancestors 'none'";
/** @param {Request} r */
function page(r) {
  const name = /^\/([\w-]+(?:\/[\w-]+)*\.(\w+))$/.exec(new URL(r.url).pathname);
  if (!name || !types[name[2]]) return new Response(null, { status: 404 });
  try {
    const body = readFileSync(join(name[1] === "host.js" ? join(here, "window") : helper, name[1]));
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

/** Where the window stands when it does not fill the screen. The screen it was on may be gone, or be smaller now. */
function spot() {
  const { x, y, width, height } = kept;
  const edge = 8; // On Windows a window reaches that far past the side it stands at: its border there is not to be seen.
  const room = (
    x === undefined || y === undefined ? screen.getPrimaryDisplay() : screen.getDisplayMatching({ x, y, width, height })
  ).workArea;
  const size = { width: Math.min(width, room.width + 2 * edge), height: Math.min(height, room.height + edge) };
  if (x === undefined || y === undefined) return size;
  return {
    ...size,
    x: Math.max(room.x - edge, Math.min(x, room.x + room.width + edge - size.width)),
    y: Math.max(room.y, Math.min(y, room.y + room.height + edge - size.height)),
  };
}
function open() {
  const { look } = kept;
  nativeTheme.themeSource = look.dark ? "dark" : "light";
  const w = (win = new BrowserWindow({
    ...spot(),
    minWidth: 720,
    minHeight: 480,
    show: false,
    title: "ocsr",
    backgroundColor: look.bg,
    icon: process.platform === "linux" ? join(own, "icons/128.png") : undefined,
    titleBarStyle: "hidden",
    titleBarOverlay: { color: look.bg, symbolColor: look.ink, height: high() },
    webPreferences: {
      preload: preload(),
      sandbox: true,
      contextIsolation: true,
      webviewTag: true,
      nodeIntegrationInSubFrames: true, // the preload, also in the players inside the desk
      additionalArguments: [
        "--ocsr=" +
          JSON.stringify({
            helper: JSON.parse(read(join(helper, "manifest.json"))).version,
            version: app.getVersion(),
            platform: process.platform,
            level: LEVEL,
            dark: look.dark,
          }),
      ],
    },
  }));
  if (kept.full) w.maximize();
  w.once("ready-to-show", () => w.show());
  w.webContents.on("dom-ready", () => {
    w.webContents.setZoomFactor(kept.zoom ?? 1);
    void w.webContents.insertCSS(readFileSync(join(here, "window/app.css"), "utf8"));
  });
  for (const e of /** @type {const} */ (["resized", "moved", "maximize", "unmaximize", "close"]))
    // @ts-ignore: one listener for all of them
    w.on(e, () => keep({ ...(w.isMaximized() || w.isMinimized() ? {} : w.getNormalBounds()), full: w.isMaximized() }));
  for (const e of /** @type {const} */ (["enter-full-screen", "leave-full-screen"]))
    // @ts-ignore
    w.on(e, state);
  // Ctrl and the wheel, over the desk. Over a site they are the site's (helper/site.js).
  w.webContents.on("zoom-changed", (_, way) => {
    zoom(way === "in" ? 1 : -1);
    state();
  });
  w.on("focus", () => link.retry());
  w.on("closed", () => (win = null));
  guard(w, link);
  menu(w.webContents, (m) => desk({ on: "menu", ...m }));
  void w.loadURL("ocsr://window/desk.html" + (kept.place ?? ""));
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

/** The bar grows with everything else. */
const high = () => Math.round(BAR * (kept.zoom ?? 1));
let veiled = false;
function dress() {
  const { dark, bg, ink } = kept.look,
    { over, much } = VEIL[dark ? "dark" : "light"];
  const under = (/** @type {string} */ color) =>
    !veiled
      ? color
      : "#" +
        [1, 3, 5]
          .map((at, i) => Math.round(parseInt(color.slice(at, at + 2), 16) * (1 - much) + over[i] * much))
          .map((n) => n.toString(16).padStart(2, "0"))
          .join("");
  win?.setTitleBarOverlay({ color: under(bg), symbolColor: under(ink), height: high() });
}
on("look", ({ dark, bg, ink }) => {
  if (![bg, ink].every((c) => /^#[\da-f]{6}$/i.test(c))) return;
  nativeTheme.themeSource = dark ? "dark" : "light";
  keep({ look: { dark: !!dark, bg, ink } });
  win?.setBackgroundColor(bg);
  dress();
});
on("veil", (is) => {
  veiled = !!is;
  dress();
});
on("place", (hash) => {
  if (/^(#\/[\w\-./?=&%~+:]{0,300})?$/.test(hash) && hash !== kept.place) keep({ place: hash });
});

/* ── What the desk can ask of the app, and hears from it ─────────────────── */

const steps = [0.67, 0.75, 0.8, 0.9, 1, 1.1, 1.25, 1.5, 1.75, 2];
/** @param {import("../shared/helper.ts").FromHelper} m */
const desk = (m) => tell("desk", m);
function state() {
  const { state, text = "", offer } = link.status;
  desk({
    on: "app",
    state: {
      version: app.getVersion(),
      zoom: kept.zoom ?? 1,
      full: !!win?.isFullScreen(),
      quiet: quiet.on,
      update: update.status,
      machines: link.machines(),
      lost: state === "down" ? { text, offer } : undefined,
    },
  });
}
function zoom(/** @type {number} */ by) {
  const i = steps.indexOf(kept.zoom ?? 1),
    to = by ? steps[Math.max(0, Math.min(steps.length - 1, i + Math.sign(by)))] : 1;
  win?.webContents.setZoomFactor(to);
  keep({ zoom: to });
  dress();
}
on("app", (/** @type {import("../shared/helper.ts").AppAsk} */ m) => {
  if (m.app === "pick") return pick(m.n);
  if (m.app === "zoom") zoom(m.by);
  else if (m.app === "full") win?.setFullScreen(!win.isFullScreen());
  else if (m.app === "quiet") {
    quiet.on = !!m.on;
    keep({ quiet: quiet.on });
  } else if (m.app === "use") link.use(String(m.name));
  else if (m.app === "forget") link.forget(String(m.name));
  else if (m.app === "retry") link.retry(true);
  else if (m.app === "renew") update.restart();
  state();
});
update.on("status", state);
on("mind", (hosts) => {
  quiet.loud = new Set(Object.entries(hosts ?? {}).flatMap(([h, v]) => (v?.ads ? [h] : [])));
  state();
});

/** What another program sends here: a page to open (ocsr://open?url=…), the machine to go to, from the line one pastes to install
 *  this (ocsr://add?to=you@machine), or files, which Windows gives as words when they are dropped on the icon. */
function received(/** @type {string[]} */ words, /** @type {string} */ from) {
  const files = words.slice(1).flatMap((w) => {
    // A name that leads to another computer would send it who is asking.
    if (/^-|^\w{2,}:|^[\\/]{2}/.test(w)) return [];
    const at = resolve(from, w),
      is = statSync(at, { throwIfNoEntry: false });
    return is?.isFile() && is.size < 300 << 20 ? [at] : [];
  });
  if (files.length)
    ready(() =>
      desk({ on: "files", files: files.map((f) => ({ name: basename(f), data: new Uint8Array(readFileSync(f)) })) }),
    );
  for (const w of words) {
    const u = /^ocsr:/i.test(w) && URL.parse(w);
    if (!u) continue;
    const url = u.hostname === "open" && u.searchParams.get("url"),
      to = u.hostname === "add" && u.searchParams.get("to");
    if (url && /^https?:\/\//i.test(url)) ready(() => desk({ on: "open", url }));
    // Any page can make such a link: only for the first machine it needs nobody's yes, and that one asks who it is.
    if (to && /^[\w.-]+@(?:[\w.-]+|\[[\da-f:]+\])(?::\d{1,5})?$/i.test(to)) link.add(to, true);
  }
}
/** The desk takes nothing before it has opened. @type {(() => void)[] | null} */
let early = [];
const ready = (/** @type {() => void} */ f) => (early ? void early.push(f) : f());
on("opened", () => {
  const all = early ?? [];
  early = null;
  state();
  all.forEach((f) => f());
});

/* ── Names and passwords that a site asks for by itself ──────────────────── */

/** @type {Map<number, { done: (name?: string, word?: string) => void, by?: Electron.WebContents }>} */
const asked = new Map();
let count = 0;
/** Who has asked once already gets to hear that it was wrong. */
const before = new Set();
app.on("login", (e, by, d, who, done) => {
  e.preventDefault();
  // Not again and again by itself: whoever says no would never get out of it.
  if (!who.isProxy && !(isPage(d.url) && by && earned(by, "login", 30_000))) return done();
  const key = `${by?.id} ${who.host} ${who.realm}`,
    again = before.has(key);
  before.add(key);
  setTimeout(() => before.delete(key), 60_000);
  asked.set(++count, { done, by });
  tell("login", count, { host: who.isProxy ? `The proxy ${who.host}` : who.host, realm: who.realm, again });
});
on("login", (n, said) => {
  const { done, by } = asked.get(n) ?? {};
  asked.delete(n);
  if (!Array.isArray(said)) return done?.();
  if (by && !by.isDestroyed()) touch(by, ["window", "mail", "file"]); // when it was wrong, the site may ask once more
  done?.(String(said[0]), String(said[1]));
});

/* ── The way to the machine ──────────────────────────────────────────────── */

answer("known", () => link.config);
answer("news", () => link.status);
answer("knock", () => link.knock());
answer("link:status", () => link.status);
answer("link:machines", () => link.machines());
on("link:add", (address) => link.add(String(address)));
on("link:answer", (words) => link.answer(Array.isArray(words) ? words.map(String) : null));
on("link:retry", (asked) => link.retry(asked === true));
on("link:anew", (address) => link.anew(String(address)));
on("link:use", (name) => link.use(String(name)));
on("link:forget", (name) => link.forget(String(name)));
let was = "";
link.on("status", () => {
  tell("link", link.status);
  tell("news");
  const { state: is, text } = link.status;
  if (is + text === was) return;
  was = is + text;
  state(); // there may be a machine more, or a reason why the desk is out of reach
  if (is === "up" && link.config)
    bring(laptop, link.config.origin, link.config.key).catch((e) => console.error("Nothing new from the machine.", e));
});
link.on("config", () => tell("news"));

/* ── Starting and ending ─────────────────────────────────────────────────── */

app.on("second-instance", (_, words, from) => {
  link.start(); // the icon asks for a desk that was stopped, and for the machine that is in use by now
  received(words, from);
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
const begin = async () => {
  if (await update.begin()) return app.exit();
  Menu.setApplicationMenu(null); // its keys would come before the desk's
  protocol.handle("ocsr", page);
  quiet.on = kept.quiet ?? true;
  void quiet.start(process.env.OCSR_FETCH !== "never");
  sites({ window: () => win, ours, tell, link, helper, quiet });
  link.start();
  open();
  received(process.argv, process.cwd());
  powerMonitor.on("resume", () => link.retry());
  powerMonitor.on("unlock-screen", () => link.retry());
};
// Without a window it would run on where nobody sees it.
void app
  .whenReady()
  .then(begin)
  .catch((e) => {
    dialog.showErrorBox("ocsr cannot open its window", `Install it once more: something of it is missing.\n\n${e}`);
    app.exit(1);
  });

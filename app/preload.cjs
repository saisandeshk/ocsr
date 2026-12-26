// Runs before the scripts of a page, and apart from them. main.js puts the helper's scripts (site.js, study.js) in at the mark below.
//
// In the page of the window it gives that page what it needs from the app: `shell`. In a website, and in a player inside the desk,
// it is the line between that page and the window. The helper's scripts were written for a browser's extension, and find here
// what they would find there.
const { contextBridge, ipcRenderer, webFrame } = require("electron");

if (location.origin === "ocsr://window" && window === window.top) {
  const on = (name) => (f) => void ipcRenderer.on(name, (_, ...what) => f(...what));
  const tell =
    (name) =>
    (...what) =>
      ipcRenderer.send(name, ...what);
  const ask =
    (name) =>
    (...what) =>
      ipcRenderer.invoke(name, ...what);
  contextBridge.exposeInMainWorld("shell", {
    about: JSON.parse(process.argv.find((a) => a.startsWith("--ocsr=")).slice(7)),
    known: ask("known"),
    news: ask("news"),
    knock: ask("knock"),
    onNews: on("news"),
    // Pages: `from` is { view, top, url }.
    onPage: on("page"),
    post: tell("post"),
    ink: ask("ink"),
    onAsked: on("asked"),
    answer: tell("answer"),
    // Views, by the number of their contents.
    onView: on("view"),
    go: tell("go"),
    get: ask("get"),
    look: tell("look"),
    mind: tell("mind"),
    place: tell("place"),
    veil: tell("veil"),
    app: tell("app"),
    onDesk: on("desk"),
    opened: tell("opened"),
    onLogin: on("login"),
    login: tell("login"),
    link: {
      on: on("link"),
      status: ask("link:status"),
      add: tell("link:add"),
      answer: tell("link:answer"),
      retry: tell("link:retry"),
      anew: tell("link:anew"),
      machines: ask("link:machines"),
      use: tell("link:use"),
      forget: tell("link:forget"),
    },
  });
} else if (window.name !== "ocsr-app" && location.protocol !== "chrome-error:") {
  // Where a page did not come, the browser shows one of its own. That one is not what the tab is at.
  quiet();
  // Not randomUUID, which pages without encryption do not have.
  const id = [...crypto.getRandomValues(new Uint32Array(4))].map((n) => n.toString(36)).join("-"),
    ears = new Set(),
    say = (m) => ipcRenderer.send("page", id, m);
  ipcRenderer.on("page", async (_, to, m) => {
    if (to !== id) return;
    if (m.ask === "hear") return say({ say: "hears" });
    // The recoloring is large and comes only into pages that will use it. 999 is the world this script runs in.
    if (m.ask === "dye") {
      await webFrame.executeJavaScriptInIsolatedWorld(999, [{ code: m.code }]);
      return ipcRenderer.send("dyed", id);
    }
    ears.forEach((f) => f(m));
  });
  addEventListener("pagehide", () => say({ say: "gone" }));
  addEventListener("pointerdown", (e) => e.isTrusted && e.pointerType !== "mouse" && ipcRenderer.send("touch"), true);
  addEventListener("pageshow", (e) => e.persisted && say({ say: "begun" }));
  const begin = () =>
    scripts({
      runtime: {
        app: true,
        connect() {
          say({ say: "begun" });
          return { postMessage: say, onMessage: { addListener: (f) => ears.add(f) } };
        },
        sendMessage: (m) => ipcRenderer.invoke("page:ask", m),
      },
    });
  // This runs even before there is an <html>, and an extension's scripts right after. A page's own come later than both.
  if (document.documentElement) begin();
  else {
    const o = new MutationObserver(() => {
      if (!document.documentElement) return;
      o.disconnect();
      begin();
    });
    o.observe(document, { childList: true });
  }
}

/** Against advertising (quiet.js). What a page's own scripts would do has to be prevented before the first of them runs, so this
 *  one question waits for its answer. */
function quiet() {
  if (!/^https?:$/.test(location.protocol)) return;
  const wear = (how) => {
    if (how?.styles) webFrame.insertCSS(how.styles, { cssOrigin: "user" });
    // Each in a scope of its own: they bring helpers of the same names, and one would call another's.
    for (const s of how?.scripts ?? []) void webFrame.executeJavaScript(`(() => {${s}\n})()`).catch(() => {});
    return !!how;
  };
  if (!wear(ipcRenderer.sendSync("quiet", location.href))) return;
  const known = new Set();
  const look = async () => {
    const seen = { classes: [], ids: [], hrefs: [] };
    const add = (kind, name) => {
      if (!name || known.has(kind + name) || known.size > 20_000) return;
      known.add(kind + name);
      seen[kind].push(name);
    };
    for (const e of document.querySelectorAll("[id], [class], a[href]")) {
      add("ids", e.id);
      for (const c of e.classList) add("classes", c);
      if (e.href && typeof e.href === "string") add("hrefs", e.href);
    }
    if (seen.classes.length + seen.ids.length + seen.hrefs.length)
      wear(await ipcRenderer.invoke("quiet:more", location.href, seen));
  };
  addEventListener("DOMContentLoaded", look);
  addEventListener("load", () => {
    void look();
    setTimeout(look, 2500);
  });
}

function scripts(chrome) {
  /*SCRIPTS*/
}

// Runs before the scripts of a page, and apart from them. main.js puts the helper's scripts (site.js, study.js) in at the mark below.
//
// In the page of the window it gives that page what it needs from the app: `shell`. In a website, and in a player inside the desk,
// it is the line between that page and the window. The helper's scripts were written for a browser's extension, and find here
// what they would find there.
const { contextBridge, ipcRenderer, webFrame } = require("electron");

if (location.origin === "ocsr://window") {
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
    onBar: on("bar"),
    onOpen: on("open"),
    onLogin: on("login"),
    login: tell("login"),
    link: {
      on: on("link"),
      status: ask("link:status"),
      add: tell("link:add"),
      answer: tell("link:answer"),
      retry: tell("link:retry"),
      machines: ask("link:machines"),
      use: tell("link:use"),
      forget: tell("link:forget"),
    },
  });
} else if (window.name !== "ocsr-app") {
  // Not randomUUID, which pages without encryption do not have.
  const id = [...crypto.getRandomValues(new Uint32Array(4))].map((n) => n.toString(36)).join("-"),
    ears = new Set(),
    say = (m) => ipcRenderer.send("page", id, m);
  ipcRenderer.on("page", async (_, to, m) => {
    if (to !== id) return;
    // The recoloring is large and comes only into pages that will use it. 999 is the world this script runs in.
    if (m.ask === "dye") {
      await webFrame.executeJavaScriptInIsolatedWorld(999, [{ code: m.code }]);
      return ipcRenderer.send("dyed", id);
    }
    ears.forEach((f) => f(m));
  });
  addEventListener("pagehide", () => say({ say: "gone" }));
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

function scripts(chrome) {
  /*SCRIPTS*/
}

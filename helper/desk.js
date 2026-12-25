// The window of the desk. It holds the app and, as its own direct children, every open website: only here do the
// reader's sign-ins reach them. What is said between the two is written down in shared/helper.ts.
import { allowed, fixFor, parse } from "./fixes.js";
import { settle as settleRules } from "./rules.js";
/** @import { FromHelper, Rect, SiteSays, ToHelper } from "../shared/helper.ts" */
/** @typedef {{ frame: HTMLIFrameElement, url: string, frameId: number, port: any, inner: Set<any>, quiet: boolean, rect?: Rect }} Site */
const { version } = chrome.runtime.getManifest(),
  root = document.documentElement,
  away = /** @type {HTMLElement} */ (document.querySelector("#away")),
  tab = (await chrome.tabs.getCurrent()).id;
// Written by the launcher on this laptop, and written again when the port or the key changes, or the tunnel does.
const own = (file) =>
  fetch(file, { cache: "no-store" })
    .then((r) => r.json())
    .catch(() => null);
/** @type {{ origin: string, key: string } | null} */
let config = null;
/** @type {Map<string, Site>} */
const sites = new Map(),
  players = new Set(),
  /** Files that a click in a page has led to. */
  led = new Set();
/** @type {HTMLIFrameElement | undefined} */
let app;
let look = { dark: true, colors: {} },
  keys = { chords: [], links: [], files: [] },
  hosts = { hosts: {}, dark: false },
  heard = false;

/* ── Reaching the app ────────────────────────────────────────────────────── */

const paint = () => {
  root.dataset.look = look.dark ? "dark" : "light";
  for (const [k, v] of Object.entries(look.colors)) root.style.setProperty("--" + k, v);
  if (app) app.style.colorScheme = look.dark ? "dark" : "light";
};
try {
  look = { ...look, ...JSON.parse(localStorage.look) };
} catch {}
paint();

/** @returns {Promise<"open" | "away" | "other" | "locked">} */
async function knock() {
  try {
    const at = (path, o = {}) =>
        fetch(config.origin + path, { cache: "no-store", signal: AbortSignal.timeout(5000), ...o }),
      r = await at("/health");
    if ((await r.json().catch(() => null))?.app !== "ocsr") return "other";
    return (await at("/api/about", { headers: { Authorization: "Bearer " + config.key } })).status === 401
      ? "locked"
      : "open";
  } catch {
    return "away";
  }
}
const words = {
  away: ["Your machine is not answering", "The desk opens by itself as soon as the connection is back."],
  other: [
    "Something else is using this address",
    "Another program on this laptop answers in place of ocsr. Close it, or open ocsr from its icon again.",
  ],
  locked: ["The key to this desk has changed", "Open ocsr from its icon again to bring the new one."],
  bare: [
    "This laptop has not been set up yet",
    "The helper does not know where your desk is. Run the ocsr setup on this laptop again.",
  ],
};
/** @param {keyof typeof words} why @param {string} [reason] What the launcher knows about it, when it runs. */
function say(why, reason) {
  const [title, text] = words[why];
  if (away.hidden) document.title = "ocsr";
  away.hidden = false;
  away.querySelector("h1").textContent = title;
  away.querySelector("p").textContent = reason || text;
  away.querySelector("button").hidden = why === "bare";
  away.querySelector("small").textContent = config?.origin.replace("http://", "") || "";
}

let wake = () => {},
  reaching = false;
/** Waits until the desk answers, then opens it. Asks often at first, then every few seconds, and at once when there is a reason to. */
async function reach() {
  if (reaching) return wake();
  reaching = true;
  for (let n = 0; ; n++) {
    config = await own("config.json");
    const is = config?.origin ? await knock() : "bare";
    if (is === "open") break;
    const status = is === "away" ? await own("status.json") : null;
    say(is, status?.state !== "up" && status?.text);
    await new Promise((done) => {
      wake = () => done(0);
      setTimeout(done, Math.min(4000, 700 * 1.35 ** n));
    });
  }
  // The rules need the address and the key just read, so they are set each time before the app opens.
  await settleRules().catch((e) => console.error("The rules that let sites open here could not be set.", e));
  reaching = false;
  app?.remove();
  sites.forEach((_, id) => shut(id));
  heard = false;
  const frame = (app = document.createElement("iframe"));
  Object.assign(app, {
    id: "app",
    name: "ocsr-app",
    title: "ocsr",
    allow: "clipboard-read; clipboard-write; fullscreen; autoplay; picture-in-picture; encrypted-media",
  });
  paint();
  // An error page also "loads". Without a word from the app soon after, look again.
  app.onload = () =>
    setTimeout(async () => {
      if (heard || app !== frame) return;
      if ((await knock()) !== "open") {
        app.remove();
        app = undefined;
        void reach();
      }
    }, 4000);
  app.src = `${config.origin}/?key=${encodeURIComponent(config.key)}${location.hash}`;
  document.body.append(app);
  away.hidden = true;
  app.focus();
}
// This page has no use for the keyboard. It gets it back when a frame it gave it to loads something else, or the window comes forward.
const pass = () => {
  const f = document.activeElement;
  if (f instanceof HTMLIFrameElement) {
    f.blur();
    f.focus();
  }
};
away.querySelector("button").onclick = () => wake();
addEventListener("online", () => wake());
addEventListener("focus", () => {
  wake();
  pass();
});
addEventListener("hashchange", () => tell({ on: "place", hash: location.hash }));

/* ── The app's wishes ────────────────────────────────────────────────────── */

/** @param {FromHelper} m */
const tell = (m) => app?.contentWindow.postMessage({ ocsr: true, ...m }, config.origin);
/** @param {string} id @param {SiteSays} say */
const report = (id, say) => tell({ on: "site", id, say });
const all = () => [...sites.values()].flatMap((s) => [...(s.port ? [s.port] : []), ...s.inner]).concat([...players]);
const hostOf = (url) => {
  try {
    return new URL(url).hostname;
  } catch {
    return "";
  }
};

/** @type {{ [K in ToHelper["do"]]: (m: Extract<ToHelper, { do: K }>) => void }} */
const wishes = {
  hello() {
    heard = true;
    pass();
    sites.forEach((_, id) => shut(id));
    tell({ on: "hello", protocol: parseInt(version), version });
  },
  look({ dark, colors, title }) {
    look = { dark, colors };
    localStorage.look = JSON.stringify(look);
    document.title = title;
    paint();
    all().forEach(settle);
  },
  place({ hash }) {
    if (hash !== location.hash) history.replaceState(null, "", hash || "#/");
  },
  keys({ chords, links, files }) {
    keys = { chords, links, files };
    all().forEach(settle);
  },
  hosts(m) {
    hosts = m;
    sites.forEach(size);
    all().forEach(settle);
  },
  async fetch({ url }) {
    const site = (/** @type {string} */ u) => hostOf(u).split(".").slice(-2).join(".");
    let got = {};
    if (led.has(url) || [...sites.values()].some((s) => site(s.url) === site(url)))
      try {
        const r = await fetch(url, { credentials: "include", signal: AbortSignal.timeout(30 * 60_000) }),
          called = r.headers.get("content-disposition") || "";
        if (r.ok && (called || !/^text\/html/.test(r.headers.get("content-type") || "")))
          got = {
            data: await r.blob(),
            name:
              decodeURIComponent(/filename\*=UTF-8''([^;]+)/i.exec(called)?.[1] || "") ||
              /filename="?([^";]+)/i.exec(called)?.[1],
          };
      } catch {}
    tell({ on: "fetched", url, ...got });
  },
  open({ id, url }) {
    shut(id);
    if (!/^https?:/.test(url)) return;
    const frame = document.createElement("iframe");
    url = new URL(url).href;
    // Sandboxed so that a page can do everything except send the whole window somewhere else.
    frame.setAttribute(
      "sandbox",
      "allow-scripts allow-same-origin allow-forms allow-popups allow-popups-to-escape-sandbox allow-modals allow-downloads allow-pointer-lock allow-presentation allow-storage-access-by-user-activation",
    );
    Object.assign(frame, {
      className: "site",
      name: "ocsr " + crypto.randomUUID(),
      title: "Website",
      allow: "clipboard-write *; fullscreen *; autoplay *; encrypted-media *; picture-in-picture *",
    });
    sites.set(id, { frame, url, frameId: 0, port: null, inner: new Set(), quiet: false });
    frame.src = url;
    document.body.append(frame);
  },
  close({ id }) {
    shut(id);
  },
  go({ id, url, replace }) {
    const s = sites.get(id);
    if (!s || !/^https?:/.test(url)) return;
    if (replace) s.frame.contentWindow.location.replace(url);
    else s.frame.contentWindow.location.href = url;
  },
  lay(m) {
    for (const [id, s] of sites) {
      const r = m.sites[id];
      s.frame.classList.toggle("shown", !!r);
      if (r) {
        s.rect = r;
        size(s);
      }
    }
    document.body.classList.toggle("under", m.over === true || m.over.length > 0);
    // Around small things (a tooltip, a message) the app keeps only their places, so the rest of the page can still be used.
    const box = ([x, y, w, h]) => `M${x} ${y}h${w}v${h}h${-w}z`;
    app.style.clipPath =
      m.over === true || !m.over.length
        ? ""
        : `path(evenodd, "${[[0, 0, innerWidth, innerHeight], ...Object.values(m.sites), ...m.over].map(box).join("")}")`;
  },
  // When the app takes the keyboard by itself, this page may hear of it late and still think that the site has it.
  focus({ id }) {
    const f = id ? sites.get(id)?.frame : app;
    if (id && f === document.activeElement) f?.blur();
    f?.focus();
  },
  ask({ id, ask }) {
    const s = sites.get(id);
    if (!s) return;
    if (ask.ask === "mute") {
      s.quiet = ask.on;
      for (const p of [s.port, ...s.inner]) p?.postMessage(ask);
    } else if (s.port) s.port.postMessage(ask);
    else if (ask.ask === "reload") wishes.go({ do: "go", id, url: s.url, replace: true });
  },
};
addEventListener("message", (e) => {
  if (e.source === app?.contentWindow && e.origin === config.origin && e.data?.ocsr) wishes[e.data.do]?.(e.data);
});

/** @param {string} id */
function shut(id) {
  const s = sites.get(id);
  if (s) {
    sites.delete(id);
    s.frame.remove();
  }
}
/** Zoom works as the browser's own does: the page is laid out again at another size, so text stays sharp. @param {Site} s */
function size(s) {
  if (!s.rect) return;
  const z = hosts.hosts[hostOf(s.url)]?.zoom || 1,
    [x, y, w, h] = s.rect;
  Object.assign(s.frame.style, {
    zoom: z,
    left: x / z + "px",
    top: y / z + "px",
    width: w / z + "px",
    height: h / z + "px",
  });
}

/* ── The pages ───────────────────────────────────────────────────────────── */

const byFrame = (/** @type {number} */ frameId) => [...sites].find(([, s]) => s.frameId === frameId);
/** Tells a page what it needs to know: at its start, and again whenever that changes. */
function settle(port) {
  const s = port.site,
    host = hostOf(port.sender.url),
    h = hosts.hosts[host]?.dark,
    // What the reader's own program serves (p8080.localhost) shows itself as it is, unless they want it dark.
    dark = !!s && look.dark && (h ?? (hosts.dark && !host.endsWith(".localhost")));
  // The recoloring is large and is loaded only into pages that will use it.
  if (dark && !port.inked) {
    port.inked = true;
    void chrome.scripting
      .executeScript({
        target: { tabId: tab, documentIds: [port.sender.documentId] },
        files: ["darkreader.js"],
        injectImmediately: true,
      })
      .then(
        () => port.postMessage({ ask: "ink" }),
        () => port.postMessage({ ask: "ink" }),
      );
  }
  port.postMessage({
    ask: "settle",
    role: !s ? "player" : s.port === port ? "site" : "inner",
    dark,
    force: h === true,
    mute: !!s?.quiet,
    ...keys,
    colors: look.colors,
  });
}
chrome.runtime.onConnect.addListener(async (port) => {
  if (port.sender.tab?.id !== tab) return;
  const frameId = port.sender.frameId;
  let gone = false;
  port.onDisconnect.addListener(() => (gone = true));
  // A new frame carries the name we gave it. It is read before any script of the page has run, so it can be believed.
  for (const s of sites.values()) if (s.frame.name === port.name && !s.port) s.frameId = frameId;
  const main = byFrame(frameId),
    wrote = main && cookies(port);
  if (main) {
    const s = (port.site = main[1]);
    s.port = port;
    s.url = port.sender.url;
    size(s);
    port.onDisconnect.addListener(() => {
      if (s.port === port) s.port = null;
    });
  } else {
    // A frame within a page, or within the app (a video player): find whose it is.
    const frames = new Map(
      (await chrome.webNavigation.getAllFrames({ tabId: tab })).map((f) => [f.frameId, f.parentFrameId]),
    );
    let at = frameId;
    while (frames.get(at) > 0) at = frames.get(at);
    if (gone) return;
    const s = byFrame(at)?.[1],
      set = s ? s.inner : players;
    if (s) port.site = s;
    set.add(port);
    port.onDisconnect.addListener(() => set.delete(port));
  }
  port.onMessage.addListener((m) => {
    const id = main?.[0] ?? [...sites].find(([, s]) => s === port.site)?.[0];
    if (m.say === "wrote") wrote?.(m);
    else if (m.say === "key") tell({ on: "key", chord: m.chord, id });
    else if (m.say === "captions") {
      if (!port.site) tell({ on: "captions", video: m.video, lang: m.lang, lines: m.lines });
    } else if (!id) return;
    else if (m.say === "icon") void picture(m.url).then((data) => report(id, { say: "icon", data }));
    else if (main || ["open", "take", "zoom", "note", "code"].includes(m.say)) {
      if (m.say === "take" || m.say === "open") led.add(m.url);
      report(id, m);
    }
  });
  settle(port);
});
/** Cookies for the scripts of a page, which the browser sends from here but does not show (see cookies.js). They go to that
    page alone, never to the app. Returns what to do when the page wrote one. @param {any} port */
function cookies(port) {
  const url = port.sender.url,
    host = hostOf(url),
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
/** @type {ReturnType<typeof read> | undefined} */
let known;
const read = () =>
  fetch("fixes.txt")
    .then((r) => r.text())
    .then(parse, () => []);
const fixes = () => (known ??= read());
/** Style sheets from other addresses, for the recoloring. Without the reader's sign-in, since the page could read the result. */
chrome.runtime.onMessage.addListener((m, sender, reply) => {
  if (m?.drawing && sender.tab?.id === tab) {
    void kind(m.drawing).then(reply);
    return true;
  }
  if (m?.fixes && sender.tab?.id === tab) {
    void fixes().then((all) => reply(fixFor(all, m.fixes)));
    return true;
  }
  if (!m?.sheet || sender.tab?.id !== tab || !allowed(m.sheet, sender.url)) return;
  fetch(m.sheet, { credentials: "omit", signal: AbortSignal.timeout(8000) })
    .then(async (r) =>
      reply(
        r.ok && /css|image/.test(r.headers.get("content-type"))
          ? { type: r.headers.get("content-type"), data: await data(await r.blob()) }
          : null,
      ),
    )
    .catch(() => reply(null));
  return true;
});
/** @param {Blob} b @returns {Promise<string>} */
const data = (b) =>
  new Promise((done, fail) => {
    const r = new FileReader();
    r.onload = () => done(/** @type {string} */ (r.result));
    r.onerror = fail;
    r.readAsDataURL(b);
  });

/** A picture drawn small, to be saved or looked at. @param {string} url @param {number} n Its longer side. @param {boolean} [square] */
async function small(url, n, square) {
  const r = await fetch(url, { signal: AbortSignal.timeout(8000) });
  if (!r.ok) throw new Error("No picture");
  const b = await r.blob(),
    src = URL.createObjectURL(new Blob([b], { type: /^image\//.test(b.type) ? b.type : "image/svg+xml" })),
    img = new Image();
  img.src = src;
  try {
    await img.decode();
    const w = img.naturalWidth || n,
      h = img.naturalHeight || n,
      k = n / Math.max(w, h),
      c = new OffscreenCanvas(square ? n : Math.max(8, Math.round(w * k)), square ? n : Math.max(8, Math.round(h * k)));
    c.getContext("2d", { willReadFrequently: true }).drawImage(img, 0, 0, c.width, c.height);
    return c;
  } finally {
    URL.revokeObjectURL(src);
  }
}
const once = (/** @type {(url: string) => Promise<string>} */ f) => {
  const known = new Map();
  return (/** @type {string} */ url) => {
    if (!known.has(url))
      known.set(
        url,
        f(url).catch(() => ""),
      );
    return known.get(url);
  };
};
/** A site's icon, small enough to be saved with the tab. Empty when it has none. */
const picture = once(async (url) => data(await (await small(url, 32, true)).convertToBlob()));
/** What a picture is, for the dark look. "ink": dark lines on nothing, which would vanish. "sheet": a drawing on nothing that
    needs light behind it. "paper": a drawing on white. "bright": light, but not a drawing. Measured on lecture notes and
    encyclopedia pages: drawings on white are at least 66% white, photographs at most 38%. */
const kind = once(async (url) => {
  const c = await small(url, 96),
    p = c.getContext("2d").getImageData(0, 0, c.width, c.height).data,
    all = c.width * c.height,
    tones = new Set();
  let ink = 0,
    dark = 0,
    white = 0,
    color = 0;
  for (let i = 0; i < p.length; i += 4) {
    const a = p[i + 3] / 255;
    if (a < 0.04) continue;
    const hi = Math.max(p[i], p[i + 1], p[i + 2]),
      lo = Math.min(p[i], p[i + 1], p[i + 2]);
    ink += a;
    if (hi < 120) dark += a;
    if (lo > 225) white += a;
    if (hi - lo > 60) color += a;
    tones.add(((p[i] >> 5) << 6) | ((p[i + 1] >> 5) << 3) | (p[i + 2] >> 5));
  }
  if (ink < all * 0.9)
    return dark > ink * 0.3 && white < all * 0.05 && (ink < all * 0.5 || tones.size < 3)
      ? "ink"
      : dark > ink * 0.01 && white > all * 0.03
        ? "sheet"
        : "";
  return white > all * 0.6 && color < ink * 0.25 ? "paper" : white > all * 0.35 ? "bright" : "";
});

chrome.webNavigation.onBeforeNavigate.addListener((d) => {
  if (d.tabId !== tab || d.parentFrameId !== 0) return;
  if (!byFrame(d.frameId))
    for (const s of sites.values())
      if (!s.frameId && s.url === d.url) {
        s.frameId = d.frameId;
        break;
      }
  const at = byFrame(d.frameId);
  if (at) report(at[0], { say: "loading", url: d.url });
});
/** @param {(id: string, s: Site, d: any) => void} f */
const watch = (f) => (/** @type {any} */ d) => {
  const at = d.tabId === tab && d.frameId !== 0 && byFrame(d.frameId);
  if (at) f(at[0], at[1], d);
};
chrome.webNavigation.onCommitted.addListener(
  watch((_, s, d) => {
    s.url = d.url;
    size(s);
  }),
);
// Readable is enough: pictures and advertisements may take as long as they like.
for (const when of ["onDOMContentLoaded", "onCompleted"])
  chrome.webNavigation[when].addListener(watch((id) => report(id, { say: "loaded" })));
// "Aborted" is a page that was left before it arrived, or a file that was saved instead.
chrome.webNavigation.onErrorOccurred.addListener(
  watch((id, s, d) => {
    if (d.error === "net::ERR_ABORTED") {
      led.add(d.url);
      return report(id, { say: "loaded", saved: d.url });
    }
    s.url = d.url;
    report(id, { say: "failed", url: d.url, error: d.error.replace("net::ERR_", "") });
  }),
);

await reach();
// The launcher may move the desk to another port, or bring a new key, while this window is open.
setInterval(async () => {
  const now = await own("config.json");
  if (now?.origin && !reaching && (now.origin !== config?.origin || now.key !== config?.key)) void reach();
}, 4000);
export {};

// The window of the desk. It holds the app and, as its own direct children, every open website: only here do the
// reader's sign-ins reach them. What is said between the two is written down in shared/helper.ts. The window is a page of
// the extension in a browser, or that of the app; host.js knows the difference.
import { allowed, fixFor, parse } from "./fixes.js";
import * as host from "./host.js";
/** @import { FromHelper, Page, Rect, SiteSays, ToHelper } from "../shared/helper.ts" */
/** @import { Status } from "../shared/link.ts" */
/** `needs`: how wide its page has to be for its text to be whole, or 0; `fit`: how large it can be here because of that; `scale`:
    how large it is. @typedef {{ id: string, view: any, url: string, page: Page | null, inner: Set<Page>, quiet: boolean, rect?: Rect, needs: number, fit: number, scale: number, lost?: boolean, film?: boolean }} Site */
const root = document.documentElement,
  away = /** @type {HTMLElement} */ (document.querySelector("#away"));
/** @type {Awaited<ReturnType<typeof host.known>>} */
let config = null;
/** @type {Map<string, Site>} */
const sites = new Map(),
  /** @type {Set<Page>} */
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
  host.look(look);
};
try {
  look = { ...look, ...JSON.parse(localStorage.look) };
} catch {}
// The app has painted its buttons by then, by what it remembers.
if (host.app && host.app.dark !== look.dark) look = { dark: host.app.dark, colors: {} };
paint();

/** @returns {Promise<"open" | "away" | "other" | "locked">} */
async function knock() {
  try {
    const is = await host.knock(config);
    return is === 200 ? "open" : is === 401 ? "locked" : "other";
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
  show(title, reason || text, config?.origin.replace("http://", ""));
  away.querySelector("button").hidden = why === "bare";
}
function show(/** @type {string} */ title, /** @type {string} */ text, small = "") {
  if (away.hidden) document.title = "ocsr";
  away.hidden = false;
  away.querySelector("h1").textContent = title;
  away.querySelector("p").textContent = text;
  away.querySelector("small").textContent = small;
}

/* In the app the way to the machine is part of the program (app/link.js), so this page knows how it stands with it, and a machine
   is added here too (connect.js). */
/** @type {typeof import("./connect.js") | undefined} */
let first;
async function connect(asked = false) {
  first ??= await import("./connect.js");
  first.open(host.link, await host.link.status(), asked);
}
/** Since when the desk is waited for. Most of the time it is here within a second, and there is nothing to say. */
let since = 0,
  later = 0;
const standing = async () => stands(await host.link.status());
function stands(/** @type {Status} */ s) {
  if (s.state === "none" || s.add) {
    since = performance.now(); // The waiting begins when the machine has been added.
    return void connect();
  }
  if (!reaching) return;
  const left = since + 1000 - performance.now();
  clearTimeout(later);
  if (left > 0) return void (later = window.setTimeout(standing, left + 1));
  first?.close();
  // What was open belongs to a desk that is not there any more.
  sites.forEach((_, id) => shut(id));
  app?.remove();
  app = undefined;
  const down = s.state === "down",
    [go, other] = away.querySelectorAll("button");
  if (!down) show("Opening your desk", s.text ?? "", s.to);
  else if (s.offer === "start") show("Your desk is not running", `It was stopped on ${s.name}.`, s.to);
  else if (s.offer === "renew") show("Your desk needs its newest version", s.text, s.to);
  else if (s.offer) show("Connect once more", s.text, s.to);
  else show("Your machine is not answering", `${s.text} Your desk opens by itself as soon as it can.`, s.to);
  go.textContent = { start: "Start it", renew: "Bring it up to date", again: "Connect" }[s.offer] ?? "Try now";
  go.onclick = () => host.link.retry(true);
  other.hidden = false;
  away.classList.toggle("opening", !down);
}
if (host.link) {
  away.querySelectorAll("button")[1].onclick = () => connect(true);
  host.link.on(stands);
  addEventListener("online", () => host.link.retry());
}

let wake = () => {},
  reaching = false;
/** Waits until the desk answers, then opens it. Asks often at first, then every few seconds, and at once when there is a reason to. */
async function reach() {
  if (reaching) return wake();
  reaching = true;
  if (host.link) {
    since = performance.now();
    void standing();
  }
  for (let n = 0; ; n++) {
    config = await host.known();
    const is = config?.origin ? await knock() : "bare";
    if (is === "open") break;
    const status = is === "away" ? await host.news() : null;
    if (!host.link) say(is, status?.state !== "up" && status?.text);
    await new Promise((done) => {
      wake = () => done(0);
      setTimeout(done, Math.min(4000, 700 * 1.35 ** n));
    });
  }
  // The rules need the address and the key just read, so they are set each time before the app opens.
  await host.ready().catch((e) => console.error("The rules that let sites open here could not be set.", e));
  reaching = false;
  app?.remove();
  sites.forEach((_, id) => shut(id));
  heard = false;
  const frame = (app = document.createElement("iframe"));
  Object.assign(app, {
    id: "app",
    name: "ocsr-app",
    ariaLabel: "ocsr", // not a title, which would show under a pointer that rests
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
  // The desk brings along what it will need there. What comes after "#" no server hears.
  const at = encodeURIComponent(location.hash.slice(1));
  app.src = `${config.origin}/?key=${encodeURIComponent(config.key)}&at=${at}${location.hash}`;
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
  // In the app every site is a page of its own, and this window hears "focus" with each click that leads from one back to the
  // desk. The click has given the keyboard to the right place by then.
  if (!host.app) pass();
});
addEventListener("hashchange", () => tell({ on: "place", hash: location.hash }));
// A site that was given the keyboard and has no page yet may not have taken it, and then its keys end here. What could be a shortcut is
// for the desk. Anything else was meant for the site, and is not to be written where nobody looks.
addEventListener("keydown", (e) => {
  if (!app || !away.hidden || !e.isTrusted || e.isComposing || /^(Control|Shift|Alt|AltGraph|Meta)$/.test(e.key))
    return;
  if (!(e.ctrlKey || e.metaKey || e.altKey || /^(F\d+|Escape)$/.test(e.key))) return;
  const { key, code, ctrlKey, metaKey, altKey, shiftKey } = e,
    id = [...sites].find(([, s]) => s.view === document.activeElement)?.[0];
  tell({ on: "press", key: { key, code, ctrlKey, metaKey, altKey, shiftKey }, id });
});

/* ── The app's wishes ────────────────────────────────────────────────────── */

/** @param {FromHelper} m */
const tell = (m) => app?.contentWindow.postMessage({ ocsr: true, ...m }, config.origin);
/** @param {string} id @param {SiteSays} say */
const report = (id, say) => tell({ on: "site", id, say });
const all = () => [...sites.values()].flatMap((s) => [...(s.page ? [s.page] : []), ...s.inner]).concat([...players]);
const hostOf = (url) => {
  try {
    return new URL(url).hostname;
  } catch {
    return "";
  }
};

/* In the app the desk's top bar is the window's: the system's buttons lie over it, and where it is empty it moves the window. A
   frame cannot say that of itself, so it tells where, and strips of this page lie there. */
const edges = () => {
  const area = host.app && /** @type {any} */ (navigator).windowControlsOverlay?.getTitlebarAreaRect();
  if (area) tell({ on: "bar", left: Math.round(area.x), right: area.width ? Math.round(innerWidth - area.right) : 0 });
};
if (host.app) /** @type {any} */ (navigator).windowControlsOverlay?.addEventListener("geometrychange", edges);

/** @type {{ [K in ToHelper["do"]]: (m: Extract<ToHelper, { do: K }>) => void }} */
const wishes = {
  hello() {
    heard = true;
    first?.close();
    pass();
    sites.forEach((_, id) => shut(id));
    tell({ on: "hello", protocol: parseInt(host.version), version: host.version, app: host.app });
    edges();
    host.opened();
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
    host.place(hash);
  },
  keys({ chords, links, files }) {
    keys = { chords, links, files };
    all().forEach(settle);
  },
  hosts(m) {
    hosts = m;
    host.mind(m.hosts);
    sites.forEach(size);
    all().forEach(settle);
  },
  async fetch({ url }) {
    const site = (/** @type {string} */ u) => hostOf(u).split(".").slice(-2).join(".");
    let got = {};
    if (led.has(url) || [...sites.values()].some((s) => site(s.url) === site(url)))
      try {
        const r = await host.get(url, { signed: true, ms: 30 * 60_000 }),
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
  open({ id, url, at }) {
    shut(id);
    if (!/^https?:/.test(url)) return;
    url = new URL(url).href;
    const view = host.view(url);
    view.className = "site";
    const s = { id, view, url: "", page: null, inner: new Set(), quiet: false, rect: at, needs: 0, fit: 1, scale: 1 };
    sites.set(id, s);
    arrive(s, url);
    document.body.append(view);
  },
  close({ id }) {
    shut(id);
  },
  go({ id, url, replace }) {
    const s = sites.get(id);
    if (s && /^https?:/.test(url)) host.go(s.view, url, replace);
  },
  lay(m) {
    for (const [id, s] of sites) {
      const r = m.sites[id];
      s.view.classList.toggle("shown", !!r);
      if (r) {
        s.rect = r;
        size(s);
      } else if (document.activeElement === s.view) wishes.focus({ do: "focus" }); // nobody types into what is not to be seen
    }
    document.body.classList.toggle("under", m.over === true || m.over.length > 0);
    host.veil(!!m.veil);
    // Around small things (a tooltip, a message) the app keeps only their places, so the rest of the page can still be used.
    const box = ([x, y, w, h]) => `M${x} ${y}h${w}v${h}h${-w}z`;
    app.style.clipPath =
      m.over === true || !m.over.length
        ? ""
        : `path(evenodd, "${[[0, 0, innerWidth, innerHeight], ...Object.values(m.sites), ...m.over].map(box).join("")}")`;
  },
  bar({ grips }) {
    document.querySelectorAll(".grip").forEach((g) => g.remove());
    for (const [x, y, w, h] of grips) {
      const g = document.body.appendChild(document.createElement("div"));
      g.className = "grip";
      Object.assign(g.style, { left: x + "px", top: y + "px", width: w + "px", height: h + "px" });
    }
  },
  app({ ask }) {
    if (ask.app === "add") void connect(true);
    else host.ask(ask);
  },
  // When the app takes the keyboard by itself, this page may hear of it late and still think that the site has it.
  focus({ id }) {
    // Where a page did not come there is nobody to hear a key. The app says there what else can be done.
    const s = sites.get(id),
      f = s && !s.lost ? s.view : app,
      had = /** @type {HTMLElement | null} */ (document.activeElement);
    // In the app a view takes the keyboard without this page hearing of it, which would go on to think that it is where it was. So it
    // is handed over anew, also to the desk that seems to have it: it asks only when it has not.
    if ((id && f === had) || host.app) had?.blur();
    f?.focus();
  },
  ask({ id, ask }) {
    const s = sites.get(id);
    if (!s) return;
    if (ask.ask === "mute") {
      s.quiet = ask.on;
      for (const p of [s.page, ...s.inner]) p?.post(ask);
    } else if (s.page) {
      if (ask.ask === "film") s.film = true;
      s.page.post(ask);
    } else if (ask.ask === "reload") host.go(s.view, s.url, true);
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
    host.close(s.view);
  }
}
/** How wide the last page of a host had to be: the next one is made alike, most of the time. @type {Map<string, number>} */
const widths = new Map();
function arrive(/** @type {Site} */ s, /** @type {string} */ url) {
  const name = hostOf(url);
  if (name !== hostOf(s.url)) s.needs = widths.get(name) ?? 0;
  s.url = url;
  size(s);
}
/** Puts a page into its place, as large as the reader wants the pages of that site. Without a wish it is as large as it can be with
    its text whole: smaller than usual where a page is wider than its place, as on a phone. */
function size(/** @type {Site} */ s) {
  if (!s.rect) return;
  const fit = Math.max(0.6, Math.min(1, Math.floor((s.rect[2] / s.needs) * 100) / 100)),
    scale = hosts.hosts[hostOf(s.url)]?.zoom ?? fit;
  // In the app all pages of a host have one size between them. A wide one behind another tab must not make the one in front small:
  // it gets its own when it is shown.
  host.lay(s.view, s.rect, s.view.classList.contains("shown") ? scale : undefined);
  if (scale !== s.scale) {
    s.scale = scale;
    s.page?.post({ ask: "size", scale, needs: s.needs });
  }
  if (fit !== s.fit) report(s.id, { say: "fit", scale: (s.fit = fit) });
}

/* ── The pages ───────────────────────────────────────────────────────────── */

/** Tells a page what it needs to know: at its start, and again whenever that changes. */
function settle(/** @type {Page} */ p) {
  const s = p.site,
    name = hostOf(p.url),
    h = hosts.hosts[name]?.dark,
    // What the reader's own program serves (p8080.localhost) shows itself as it is, unless they want it dark.
    dark = !!s && look.dark && (h ?? (hosts.dark && !name.endsWith(".localhost")));
  // The recoloring is large and is loaded only into pages that will use it.
  if (dark && !p.inked) {
    p.inked = true;
    const inked = () => p.post({ ask: "ink" });
    void p.ink().then(inked, inked);
  }
  p.post({
    ask: "settle",
    role: !s ? "player" : s.page === p ? "site" : "inner",
    dark,
    force: h === true,
    mute: !!s?.quiet,
    scale: s?.scale,
    needs: s?.needs,
    ...keys,
    colors: look.colors,
  });
}
/** @param {HTMLElement} view @returns {[string, Site] | undefined} */
const byView = (view) => [...sites].find(([, s]) => s.view === view);

host.listen({
  page(p) {
    const at = p.view && byView(p.view);
    if (p.view && !at) return; // closed meanwhile
    const [id, s] = at ?? [];
    p.site = s;
    if (s && p.top) {
      s.page = p;
      s.view.style.backgroundColor = "";
      arrive(s, p.url);
      p.left = () => {
        if (s.page === p) s.page = null;
      };
    } else {
      const set = s ? s.inner : players;
      set.add(p);
      p.left = () => set.delete(p);
    }
    p.hear = (m) => {
      if (m.say === "key") tell({ on: "key", chord: m.chord, id });
      else if (m.say === "paper") p.top && s && (s.view.style.backgroundColor = m.color);
      else if (m.say === "captions") {
        // From a player inside the desk, or from a page that is only there for its video.
        if (!s || s.film) tell({ on: "captions", video: m.video, lang: m.lang, lines: m.lines });
      } else if (!id) return;
      else if (m.say === "icon") {
        const own = /^data:/.test(m.url) || allowed(m.url, p.url);
        void (own ? picture(m.url) : Promise.resolve("")).then((data) => report(id, { say: "icon", data }));
      } else if (m.say === "wide") {
        // A page that nobody sees may have the size of another tab of its host (app/window/host.js).
        if (!p.top || !s.view.classList.contains("shown")) return;
        widths.set(hostOf(s.url), (s.needs = Math.min(Number(m.needs) || 0, 1e4)));
        size(s);
        p.post({ ask: "size", scale: s.scale, needs: s.needs });
      } else if (p.top || ["open", "take", "zoom", "note", "code"].includes(m.say)) {
        if (m.say === "take" || m.say === "open") led.add(m.url);
        report(id, m);
      }
    };
    settle(p);
  },
  move(view, { at, url, error, name, self, menu }) {
    const [id, s] = byView(view) ?? [];
    if (!s) return;
    if (at === "loading") {
      s.lost = false;
      report(id, { say: "loading", url });
    } else if (at === "arrived") arrive(s, url);
    else if (at === "ready") report(id, { say: "loaded" });
    else if (at === "left") {
      led.add(url);
      report(id, { say: "loaded", saved: url });
    } else if (at === "file") {
      led.add(url);
      report(id, { say: "loaded" });
      report(id, { say: "take", url, name, self });
    } else if (at === "opens") {
      led.add(url);
      report(id, { say: "open", url, quiet: false });
    } else if (at === "runs") tell({ on: "run", id: name, site: id });
    else if (at === "menu") tell({ on: "menu", ...menu, site: id });
    else {
      s.url = url;
      s.lost = true;
      if (document.activeElement === view) wishes.focus({ do: "focus" });
      report(id, { say: "failed", url, error });
    }
  },
  key(view, key) {
    const [id] = byView(view) ?? [];
    if (id) tell({ on: "press", key, id });
  },
  /** What a page asks for its dark look: what it needs to look right, what a picture is, a style sheet from another address.
      That one comes without the reader's sign-in, since the page could read it. */
  asked(m, url) {
    if (m.drawing) return /^data:/.test(m.drawing) || allowed(m.drawing, url) ? kind(m.drawing) : null;
    if (m.fixes) return fixes().then((all) => fixFor(all, m.fixes));
    return m.sheet && allowed(m.sheet, url) ? sheet(m.sheet) : null;
  },
});
/** @type {ReturnType<typeof read> | undefined} */
let known;
const read = () =>
  fetch("fixes.txt")
    .then((r) => r.text())
    .then(parse, () => []);
const fixes = () => (known ??= read());
const sheet = async (/** @type {string} */ url) => {
  const r = await host.get(url, { signed: false }),
    type = r.headers.get("content-type");
  return r.ok && /css|image/.test(type) ? { type, data: await data(await r.blob()) } : null;
};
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
  const r = await host.get(url);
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

host.hear(tell);
// The launcher may move the desk to another port, or bring a new key, while this window is open.
host.follow(async () => {
  if (reaching) return wake();
  const now = await host.known();
  if (reaching || !now?.origin) return;
  if (now.origin !== config?.origin || now.key !== config?.key) void reach();
  // Someone has signed in again, and the desk that is open is the right one.
  else if (first && (await host.link.status()).state === "up") first.close();
});
await reach();

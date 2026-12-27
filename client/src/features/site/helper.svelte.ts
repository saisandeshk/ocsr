// The line to the helper: the page that holds this app and, beside it, every open website. It belongs to the browser extension, or
// to the application on the laptop. The words are in shared/helper.ts. Nothing here runs in an ordinary browser window.
import {
  APP_ORIGIN,
  HELPER_ORIGIN,
  PROTOCOL,
  type AppAsk,
  type AppState,
  type FromHelper,
  type Host,
  type Rect,
  type Shell,
  type SiteAsk,
  type SiteSays,
  type ToHelper,
} from "../../../../shared/helper";
import { enter, plain } from "../../../../shared/ports";
import { saved } from "../../../../shared/take";
import { chord, commands, keysOf, press, run, strong } from "../../core/commands.svelte";
import { openLink } from "../../core/desk.svelte";
import { emit, link } from "../../core/events.svelte";
import { nudge } from "../../core/line";
import { prefs, setPref } from "../../core/prefs.svelte";
import { go, route } from "../../core/router.svelte";
import { signed } from "../../core/signed";
import { fail, toasts } from "../../core/toast.svelte";
import { ide } from "../../ide/ide.svelte";

const around = [HELPER_ORIGIN, APP_ORIGIN].find((o) => parent !== window && o === location.ancestorOrigins?.[0]);
if (around === APP_ORIGIN) document.documentElement.dataset.app = "";
export const helper = $state({
  here: !!around,
  ready: false,
  old: false,
  /** The application, when it is that and not a browser. */
  app: around === APP_ORIGIN ? ({} as Partial<Shell>) : null,
  /** What it says of itself, as soon as it does. */
  state: null as AppState | null,
});
/** Asks the application for something that belongs to the laptop. */
export const shell = (ask: AppAsk) => tell({ do: "app", ask });
/** Whether the keys belong to an editor just now. Shortcuts that an editor also knows (Ctrl+F) look here first. */
export const writing = $state({ on: false });

const waiting: ToHelper[] = [];
function tell(m: ToHelper) {
  if (helper.ready || m.do === "hello") parent.postMessage({ ocsr: true, ...m }, around!);
  else waiting.push(m);
}

/* ── Sites ───────────────────────────────────────────────────────────────── */

type Page = { hole: HTMLElement; shown: boolean; hear: (m: SiteSays) => void };
const pages = new Map<string, Page>();
export const site = {
  /** Opens a site in the room `hole` leaves for it. What it says comes to `hear`. */
  open(id: string, url: string, hole: HTMLElement, hear: Page["hear"]) {
    pages.set(id, { hole, shown: false, hear });
    tell({ do: "open", id, url: enter(url, location.origin), at: place(hole) });
    size.observe(hole);
    return () => {
      size.unobserve(hole);
      pages.delete(id);
      tell({ do: "close", id });
      measure();
    };
  },
  show(id: string, shown: boolean) {
    const p = pages.get(id);
    if (p && p.shown !== shown) {
      p.shown = shown;
      measure();
    }
  },
  go: (id: string, url: string, replace = false) => tell({ do: "go", id, url: enter(url, location.origin), replace }),
  ask: (id: string, ask: SiteAsk) => tell({ do: "ask", id, ask }),
  focus: (id?: string) => tell({ do: "focus", id }),
  /** A file as the reader gets it, signed in where they are. Null when the site gives none to them either. */
  fetch: (url: string) =>
    new Promise<{ data: Blob; name?: string } | null>((done) => {
      fetching.set(url, done);
      tell({ do: "fetch", url });
    }),
};
const fetching = new Map<string, (got: { data: Blob; name?: string } | null) => void>();
export const hostPrefs = (host: string): Host => prefs.sites?.[host] || {};
export function setHost(host: string, change: Host) {
  const { [host]: old, ...rest } = prefs.sites || {};
  const next = Object.fromEntries(Object.entries({ ...old, ...change }).filter(([, v]) => v !== undefined));
  setPref("sites", Object.keys(next).length ? { ...rest, [host]: next } : rest);
}

/* ── Where they lie, and what floats over them ───────────────────────────── */

function place(hole: HTMLElement): Rect | undefined {
  const r = hole.getBoundingClientRect();
  const x = Math.round(r.left);
  const y = Math.round(r.top);
  // Not over the line at its right: that is the edge one drags.
  if (r.width > 1 && r.height > 1) return [x, y, Math.floor(r.right) - x, Math.round(r.bottom) - y];
}
let last = "";
function measure() {
  if (!helper.here) return;
  const sites: Record<string, Rect> = {};
  for (const [id, p] of pages)
    if (p.shown) {
      const at = place(p.hole);
      if (at) sites[id] = at;
    }
  const m: ToHelper = {
    do: "lay",
    sites,
    over: floating(Object.values(sites)),
    veil: !!document.querySelector("dialog[open]"),
  };
  const now = JSON.stringify(m);
  if (now !== last) {
    last = now;
    tell(m);
  }
  grip();
}
/** In the app the top bar is the window's own: where nothing stands in it, it moves the window. */
let held = "";
let bar: Element | null = null;
function grip() {
  if (!helper.app) return;
  if (!bar) {
    // The first word to the app is often said before the desk is drawn.
    bar = document.querySelector("header.bar");
    if (!bar) return;
    new MutationObserver(() => requestAnimationFrame(grip)).observe(bar, { childList: true, subtree: true });
  }
  const r = bar.getBoundingClientRect();
  const taken = [...bar.querySelectorAll("button, a, input, [data-tip]")]
    .map((b) => b.getBoundingClientRect())
    .filter((b) => b.width && b.top < r.bottom && b.bottom > r.top)
    .sort((a, b) => a.left - b.left);
  const over = [...document.querySelectorAll('dialog[open], [popover="auto"]:popover-open')].some(
    (d) => d.getBoundingClientRect().top < r.bottom,
  );
  const grips: Rect[] = [];
  let x = r.left;
  for (const b of over ? [] : [...taken, { left: r.right, right: r.right }]) {
    if (b.left - x > 24) grips.push([Math.ceil(x) + 4, r.top, Math.floor(b.left - x) - 8, r.height]);
    x = Math.max(x, b.right);
  }
  if (JSON.stringify(grips) !== held) {
    held = JSON.stringify(grips);
    tell({ do: "bar", grips });
  }
}
const size = new ResizeObserver(measure);
/** `true` while a menu, a dialog or a moving edge should have every click; otherwise the places of small things over a site. */
function floating(sites: Rect[]): true | Rect[] {
  if (
    document.documentElement.dataset.dragging ||
    document.querySelector('dialog[open], [popover="auto"]:popover-open')
  )
    return true;
  const out: Rect[] = [];
  for (const el of document.querySelectorAll<HTMLElement>(
    '[popover="manual"]:popover-open, .toast, .overflowingContentWidgets > *, .overflowingOverlayWidgets > *, .context-view',
  )) {
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height || el.style.visibility === "hidden") continue;
    const room = 28; // for its shadow
    for (const [x, y, w, h] of sites) {
      let l = Math.max(x, Math.floor(r.left - room));
      let t = Math.max(y, Math.floor(r.top - room));
      let rr = Math.min(x + w, Math.ceil(r.right + room));
      let b = Math.min(y + h, Math.ceil(r.bottom + room));
      if (rr <= l || b <= t || r.left >= x + w || r.right <= x || r.top >= y + h || r.bottom <= y) continue;
      for (let i = out.length; i--;) {
        const [a, c, d, e] = out[i];
        if (a < rr && a + d > l && c < b && c + e > t) {
          l = Math.min(l, a);
          t = Math.min(t, c);
          rr = Math.max(rr, a + d);
          b = Math.max(b, c + e);
          out.splice(i, 1);
        }
      }
      out.push([l, t, rr - l, b - t]);
    }
  }
  return out;
}

/* ── Keys pressed inside a page ──────────────────────────────────────────── */

/** Gives the keyboard to the editor, or just to the app when none is open. What takes the focus brings it over from the page
    by itself; asking the helper too would take it from the editor again. */
export function toEditor() {
  if (ide.editor) ide.editor.focus();
  else site.focus();
}

let from: { id: string; el: Element | null } | null = null;
function key(m: { chord: string; id?: string }) {
  if (m.chord === "Escape") return toEditor();
  inside(m.id, () => press(m.chord));
}
/** Does something as if it had been asked for in the page of a site. */
function inside(id: string | undefined, what: () => unknown) {
  from = id ? { id, el: document.activeElement } : null;
  what();
  // A palette or a menu that opened wants the keyboard; anything else leaves it with the page.
  setTimeout(() => {
    if (floating([]) !== true) from = null;
    else if (!document.hasFocus()) site.focus();
  }, 60);
}
/** In the app a site is a page of its own, in another process than the desk. On a click that leads back from it, the two race: now
 *  and then the desk gets the keys but not the focus, or the focus and nobody in it, and what is typed is lost. Then it takes the
 *  focus, where the click went. */
function retake(e: PointerEvent) {
  const at = (e.target as Element).closest?.(
    ".monaco-editor, .xterm, input, textarea, select, button, a[href], [tabindex], [contenteditable]",
  );
  const inner = at?.querySelector<HTMLElement>(".native-edit-context, textarea.inputarea, .xterm-helper-textarea");
  const field = inner ?? (at?.matches("input, textarea, [contenteditable]") ? at : null);
  const lost = () => !!field?.isConnected && document.activeElement === document.body;
  const take = (n: number) => {
    if ((document.hasFocus() && !lost()) || !n) return;
    // What the click has opened comes first: behind a palette or a dialog nothing can be written.
    const over = [...document.querySelectorAll<HTMLElement>('dialog[open], [popover="auto"]:popover-open')].at(-1);
    const had = over?.contains(document.activeElement) ? (document.activeElement as HTMLElement) : null;
    const el =
      had ??
      over?.querySelector<HTMLElement>("input, textarea, button") ??
      inner ??
      (at as HTMLElement | null) ??
      document.body;
    if (el === document.activeElement) el.blur(); // else it would do nothing
    el.focus();
    // The window thinks that the desk has the keyboard, and has to give it anew.
    if (!document.hasFocus() && (over || el === document.body || n < 7)) site.focus();
    setTimeout(take, 30, n - 1);
  };
  setTimeout(take, 30, 10);
  setTimeout(() => document.hasFocus() && take(+lost()), 400); // on a busy laptop it can go once more
}
/** The page in which the shortcut being run was pressed, if it was one. */
export const pressedIn = () => from?.id;
/** Esc in the palette goes back to the page the reader was on, unless something was chosen that took them elsewhere. */
function closed() {
  measure();
  if (!from || floating([]) === true) return;
  const { id, el } = from;
  from = null;
  requestAnimationFrame(() => {
    if (pages.get(id)?.shown && (document.activeElement === el || document.activeElement === document.body))
      site.focus(id);
  });
}

/* ── Starting ────────────────────────────────────────────────────────────── */

const shades = [
  "bg",
  "surface",
  "raised",
  "hover",
  "press",
  "line",
  "line-2",
  "ink",
  "ink-2",
  "ink-3",
  "ink-4",
  "path",
  "on-path",
];
function look() {
  const s = getComputedStyle(document.documentElement);
  tell({
    do: "look",
    dark: document.documentElement.dataset.theme !== "light",
    colors: Object.fromEntries(shades.map((n) => [n, s.getPropertyValue("--" + n).trim()])),
    title: document.title,
  });
}

export function start() {
  signed.fetch = site.fetch;
  addEventListener("message", (e: MessageEvent<FromHelper & { ocsr?: boolean }>) => {
    if (e.source !== parent || e.origin !== around || !e.data?.ocsr) return;
    const m = e.data;
    if (m.on === "hello") {
      if (m.protocol < PROTOCOL) return void (helper.old = true);
      helper.ready = true;
      helper.old = false;
      if (m.app) helper.app = m.app;
      document.body.style.background = "transparent";
      waiting.splice(0).forEach(tell);
    } else if (m.on === "bar") {
      // What the window's own buttons cover.
      for (const side of ["left", "right"] as const)
        document.documentElement.style.setProperty(`--bar-${side}`, m[side] + "px");
      measure();
    } else if (m.on === "app") {
      helper.state = m.state;
      link.why = m.state.lost?.text ?? "";
      if (!m.state.lost) nudge(); // it says so when the way to the machine is open again
    } else if (m.on === "open") void openLink(m.url).catch(fail);
    else if (m.on === "run") inside(m.site, () => run(m.id));
    else if (m.on === "menu") emit("app-menu", m);
    else if (m.on === "files") emit("app-files", m);
    else if (m.on === "site") pages.get(m.id)?.hear("url" in m.say ? { ...m.say, url: plain(m.say.url) } : m.say);
    else if (m.on === "key") key(m);
    else if (m.on === "press") key({ chord: chord(m.key), id: m.id });
    else if (m.on === "place") go(m.hash.replace(/^#/, "") || "/", { replace: true });
    else if (m.on === "captions") emit("captions", m);
    else if (m.on === "fetched") {
      fetching.get(m.url)?.(m.data ? { data: m.data, name: m.name } : null);
      fetching.delete(m.url);
    }
  });
  tell({ do: "hello" });
  setTimeout(() => {
    if (!helper.ready) helper.old = true;
  }, 4000);
  look();
  new MutationObserver(() => {
    look();
    measure();
  }).observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["data-theme", "data-path", "data-dragging"],
  });
  new MutationObserver(look).observe(document.querySelector("title")!, { childList: true });
  addEventListener("resize", measure);
  if (helper.app) addEventListener("pointerdown", retake, true);
  // Heard before it is drawn, so the page is already behind the app when a menu or a dialog appears.
  document.addEventListener(
    "beforetoggle",
    (e) => {
      const el = e.target as HTMLElement;
      if (e.newState === "open" && (el.localName === "dialog" || el.popover === "auto")) {
        const m = JSON.parse(last || '{"do":"lay","sites":{}}');
        last = "";
        tell({ ...m, over: true, veil: el.localName === "dialog" });
      }
    },
    true,
  );
  document.addEventListener("toggle", (e) => (e.newState === "open" ? measure() : closed()), true);
  document.addEventListener("close", closed, true);
  $effect.root(() => {
    $effect(() => {
      void [route.view, route.id, route.rest, route.query];
      tell({ do: "place", hash: location.hash });
    });
    $effect(() => tell({ do: "hosts", hosts: $state.snapshot(prefs.sites || {}), dark: prefs.darkPages }));
    $effect(() =>
      tell({
        do: "keys",
        chords: Object.values(commands)
          .filter((c) => c.when?.() ?? true)
          .flatMap((c) => keysOf(c.id).split(" "))
          .filter(strong),
        links: own,
        files: takes,
      }),
    );
    $effect(() => {
      for (const t of toasts) void t.text; // a longer text is a wider message
      measure();
      const t = setTimeout(measure, 220);
      return () => clearTimeout(t);
    });
    // The editor's own hints and lists can reach over the page as well.
    $effect(() => {
      const host = ide.editor?.getContainerDomNode();
      if (!host) return;
      const o = new MutationObserver(measure);
      for (const w of host.querySelectorAll(".overflowingContentWidgets, .overflowingOverlayWidgets"))
        o.observe(w, { childList: true, subtree: true, attributes: true, attributeFilter: ["style", "class"] });
      return () => o.disconnect();
    });
  });
}
for (const n of ["focusin", "focusout", "focus", "blur"])
  addEventListener(n, () =>
    setTimeout(() => (writing.on = document.hasFocus() && !!document.activeElement?.closest(".monaco-editor, .xterm"))),
  );

/** Links to files: a click on one puts it into the workspace. */
const takes = [saved.source];
/** Links in a page that are not pages: a click on one opens it as what it is. */
const own = [
  "^[^?#]+\\.pdf([?#]|$)",
  "^https?://(www\\.)?arxiv\\.org/pdf/",
  "^https?://(www\\.)?openreview\\.net/pdf",
  "^https?://((www|m)\\.)?youtube\\.com/(watch\\?|shorts/|live/|playlist\\?)",
  "^https?://youtu\\.be/\\w",
  "^https?://(www\\.)?vimeo\\.com/\\d+",
];

// What the app and the helper (the browser extension in helper/) say to each other.
//
//   page of a site ── port ──▶ desk.html ── postMessage ──▶ app
//                  ◀─────────  (the helper) ◀─────────────
//
// The helper lives on the laptop and is replaced less often than the app, so it only does what a page cannot do for
// itself. Deciding (history, titles, what a link is, where things go) is the app's job.

/** Fixed by the `key` in the helper's manifest. */
export const HELPER_ID = "fmdnogmfnnkpdhemcfpkgcgbehpkfnnn";
export const HELPER_ORIGIN = `chrome-extension://${HELPER_ID}`;
/** The same page in the app (app/). */
export const APP_ORIGIN = "ocsr://window";
/** Raise it, and the first number of the helper's manifest version, when an old helper could no longer follow. */
export const PROTOCOL = 1;

/** x, y, width, height, in the app's own pixels. */
export type Rect = [number, number, number, number];
/** How far down a page is: `y` of `h`, in the scrolling box `box` when it is not the page itself that scrolls. */
export type Place = { y: number; h: number; box?: string };
/** What the reader chose for one site. Unset means the usual. */
export type Host = {
  dark?: boolean;
  zoom?: number;
  /** Leave its advertising alone (only the app keeps any away). */ ads?: boolean;
};
/** Everything around a block of code that hints at its language and name. */
export type CodeHints = {
  names: string;
  near: string;
  title: string;
  url: string;
  /** These are commands for a shell, not a program. */ shell?: boolean;
};
export type Line = { at: number; for: number; text: string };

export type ToHelper =
  | { do: "hello" }
  | { do: "look"; dark: boolean; colors: Record<string, string>; title: string }
  | { do: "place"; hash: string }
  /** The app's shortcuts that must work while a page has the focus, the links it opens in its own way, and those to files, which
   *  are for the workspace and not for the laptop. */
  | { do: "keys"; chords: string[]; links: string[]; files: string[] }
  | { do: "hosts"; hosts: Record<string, Host>; dark: boolean }
  /** `at`: where it will lie, so that its page is laid out for that from the start. */
  | { do: "open"; id: string; url: string; at?: Rect }
  | { do: "close"; id: string }
  | { do: "go"; id: string; url: string; replace?: boolean }
  /** Where the sites are. Those not named are hidden and stay alive. `over`: true while a menu or a dialog is open, or the places of small things that float over a site. */
  | {
      do: "lay";
      sites: Record<string, Rect>;
      over: true | Rect[];
      /** A dialog has darkened all the rest. */ veil?: boolean;
    }
  /** Gives the keyboard to a site, or back to the app. */
  | { do: "focus"; id?: string }
  | { do: "ask"; id: string; ask: SiteAsk }
  /** Fetches a file as the reader, who may have signed in where the machine has not: one that a page here has led to, or that is
   *  on the site of an open page. */
  | { do: "fetch"; url: string }
  /** In the app: the empty places of the top bar, by which the window can be moved. */
  | { do: "bar"; grips: Rect[] }
  | { do: "app"; ask: AppAsk };

/** What the app can be asked: things that belong to the laptop and not to the desk. */
export type AppAsk =
  | { app: "zoom"; by: 1 | 0 | -1 }
  | { app: "full" }
  /** Whether to keep advertising and trackers out of websites. */
  | { app: "quiet"; on: boolean }
  /** Closes the app and opens the new version that lies ready. */
  | { app: "renew" }
  | { app: "use" | "forget"; name: string }
  | { app: "add" }
  /** Try the way to the machine now, and do what it takes: start the desk, or ask to be let in again. */
  | { app: "retry" }
  /** What was chosen in the menu of the right button, or that nothing was. */
  | { app: "pick"; n?: number };
export type MenuLine = { n: number; label: string; keys?: string; off?: boolean } | "line";
export type AppState = {
  version: string;
  zoom: number;
  full: boolean;
  quiet: boolean;
  /** `found`: there is a newer version, but this app cannot bring it itself (Linux, installed from the package). */
  update: { state: "none" | "found" | "fetching" | "ready" | "failed"; version?: string };
  /** `to`: how each is reached; `used`: the one whose desk this is. */
  machines: { name: string; to: string; used: boolean }[];
  /** Why the desk is out of reach, and what only a person can do about it: start it, or be let in again. */
  lost?: { text: string; offer?: "start" | "again" | "renew" };
};

/** The app that holds the window, when it is one. */
export type Shell = { version: string; platform: string; level: number; /** How it began. */ dark: boolean };
export type FromHelper =
  | { on: "hello"; protocol: number; version: string; app?: Shell }
  /** In the app: how much of the top bar the window's own buttons take, on each side. */
  | { on: "bar"; left: number; right: number }
  | { on: "app"; state: AppState }
  /** Something from outside the desk: a link that another program sends here. */
  | { on: "open"; url: string }
  /** Files of the laptop that were opened with the app, or dropped on its icon. */
  | { on: "files"; files: { name: string; data: Uint8Array<ArrayBuffer> }[] }
  /** The right button was pressed, in a site or where the desk has no menu of its own: here is what there is to choose. */
  | { on: "menu"; lines: MenuLine[]; x: number; y: number; site?: string }
  /** A command of the desk, chosen in the menu of a site. */
  | { on: "run"; id: string; site?: string }
  | { on: "place"; hash: string }
  | { on: "key"; chord: string; id?: string }
  /** In the app: a key that could be a shortcut was pressed in a site, and no page there could hear it. */
  | { on: "press"; key: Press; id: string }
  | { on: "site"; id: string; say: SiteSays }
  | { on: "captions"; video: string; lang: string; lines: Line[] }
  /** Without `data`: the site gave no file. */
  | { on: "fetched"; url: string; data?: Blob; name?: string };

/** From the app to the page inside a site's frame. */
export type SiteAsk =
  | { ask: "traverse"; key: string }
  | { ask: "reload" }
  | { ask: "scroll"; at: Place }
  /** Shows a passage: the part of an address after ":~:text=". */
  | { ask: "passage"; text: string }
  | { ask: "find"; text: string; step?: 1 | -1 }
  | { ask: "mute"; on: boolean }
  | { ask: "take"; what: "note" | "code" }
  /** For a question about it: what is selected, or else what is on the screen, or all that the page says. */
  | {
      ask: "look";
      all?: boolean;
      /** Only what stands under this heading, by its number among the parts. */ part?: number;
    }
  /** What its sections are called, and where they begin. */
  | { ask: "parts" }
  /** How it is built, for the desk to find a course in it. */
  | { ask: "page" }
  /** The page is only there for its video: nothing else of it is seen, and it says how the video is getting on. That is for those that
   *  YouTube plays on its own page and nowhere else. `do`: what to do with it. */
  | { ask: "film"; do?: "play" | "pause" | "seek" | "rate" | "words" | "bare"; at?: number };

export type SiteSays =
  | { say: "loading"; url: string }
  /** `saved`: where the page was going when it stopped. That may have been a file, and the browser has saved it. */
  | { say: "loaded"; saved?: string }
  | { say: "failed"; url: string; error: string }
  /** The page arrived somewhere. `key` names the entry of its history; `nav` is how it got there; `status` is what the
   *  server answered, when it was asked; `type`, what kind of document it is. */
  | {
      say: "here";
      url: string;
      key: string;
      nav: "push" | "replace" | "traverse" | "reload";
      status?: number;
      type?: string;
    }
  /** `head`: the heading at the top of the page, once it is there. */
  | { say: "title"; title: string; head?: string }
  | { say: "icon"; data: string }
  | { say: "scroll"; at: Place }
  | { say: "open"; url: string; quiet: boolean }
  /** A link to a file was clicked. `name`: what the page calls it. `self`: nobody has clicked, the page came with it by itself. */
  | { say: "take"; url: string; name?: string; self?: boolean }
  | { say: "note"; text: string; url: string }
  | { say: "looks"; text: string }
  /** How the video of the page is getting on. `at` and `length` in seconds. */
  | {
      say: "film";
      phase: "idle" | "playing" | "paused" | "waiting" | "ended";
      at?: number;
      length?: number;
      item?: string;
      /** What the player says when it plays no more. */ error?: string;
    }
  /** `y`: how far down the page it begins, in pixels. */
  | { say: "parts"; list: { title: string; depth: number; y: number }[] }
  /** Its headings, rows, items and links as they can be seen, in as little HTML as shared/outline.ts needs. */
  | { say: "page"; html: string }
  | { say: "code"; text: string; hints: CodeHints }
  | { say: "found"; n: number; i: number }
  | { say: "zoom"; by: 1 | -1 }
  /** How large the page can be here with its text whole. That is its size, unless the reader has chosen another. */
  | { say: "fit"; scale: number };

/* ── Between the window's page (helper/desk.js) and what carries it: the extension (helper/host.js) or the app (app/window/host.js) ── */

/** A document that has begun: a site's own (`top`), one in a frame inside it, or a player's inside the desk, which has no view. */
export type Page = {
  url: string;
  /** The element that shows it. */ view: any;
  top: boolean;
  post: (m: any) => void;
  hear: (m: any) => void;
  left: () => void;
  /** Loads what recolors a page. */ ink: () => Promise<unknown>;
  site?: any;
  inked?: boolean;
};
/** Where a view is going. "left": it went away before it arrived, or the browser has saved a file instead. "file": here is one,
 *  and nobody has saved it. "opens": a page wants a new tab. "runs": the reader has chosen the desk's command `name` there.
 *  "menu": they have pressed the right button. */
export type Move = {
  at: "loading" | "arrived" | "ready" | "left" | "failed" | "file" | "opens" | "runs" | "menu";
  url?: string;
  menu?: { lines: MenuLine[]; x: number; y: number };
  error?: string;
  name?: string;
  self?: boolean;
};
/** What of a KeyboardEvent tells which key it was. */
export type Press = Record<"key" | "code", string> & Record<"ctrlKey" | "metaKey" | "altKey" | "shiftKey", boolean>;
export type Ears = {
  page: (p: Page) => void;
  move: (view: any, m: Move) => void;
  /** The page of this view cannot hear it: it is not there yet, or hangs. */ key?: (view: any, key: Press) => void;
  asked: (m: any, url: string) => Promise<any> | null;
};

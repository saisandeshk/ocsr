// Where features plug in. A feature's index.ts calls these once at startup and nothing else has to know about it.
import type { Component } from "svelte";
import type { Source, SourceKind } from "../../../shared/types";
type Lazy<P extends Record<string, any>> = () => Promise<{ default: Component<P> }>;
/** Fetches a part before it is shown. Once here, it appears without a gap. */
export const prepare = (load: Lazy<any>) =>
  ready.has(load) ? Promise.resolve(ready.get(load)!) : load().then((m) => (ready.set(load, m.default), m.default));
export const prepared = (load: Lazy<any>) => ready.get(load);
const ready = new WeakMap<Lazy<any>, Component<any>>();

/** Something that can be open on the reading side. The component stays mounted while its tab is open; `active` says whether it is the one showing. */
export type SourceView = {
  kind: SourceKind;
  label: string;
  icon: Component<any>;
  load: Lazy<{ source: Source; active: boolean }>;
  /** Turns a pasted address into this kind, or returns nothing. Higher `rank` is asked first. */ claim?: (
    url: URL,
  ) => Partial<Source> | undefined | Promise<Partial<Source> | undefined>;
  rank?: number;
  /** For what is not looked at but kept: opening it does this, and no tab appears. */ take?: (
    s: Omit<Source, "id">,
  ) => unknown;
};
export const sourceViews = new Map<string, SourceView>();
export const registerSource = (v: SourceView) => void sourceViews.set(v.kind, v);

/** A tab in the panel under (or beside) the editor. */
export type Panel = {
  id: string;
  title: string;
  icon: Component<any>;
  order: number;
  load: Lazy<{ active: boolean }>;
  when?: () => boolean;
  badge?: () => string | number | null | undefined;
  /** Drawn at the right end of the panel's bar while it is open. */ tools?: Lazy<Record<string, never>>;
  /** How much of the height the editor keeps above it, when this panel needs more or less room than the others. It is remembered for this panel alone. */ share?: number;
};
export const panels: Panel[] = [];
export const registerPanel = (p: Panel) => {
  panels.push(p);
  panels.sort((a, b) => a.order - b.order);
};

/** A whole screen, by the first word of the address. */
export type Screen = {
  view: string;
  title: () => string;
  /** The line whose color the screen takes. */ path?: () => string | undefined;
  load: Lazy<Record<string, never>>;
  /** A small number beside its name in the bar. */ badge?: () => number | undefined;
};
export const screens = new Map<string, Screen>();
export const registerScreen = (s: Screen) => void screens.set(s.view, s);

/** Small pieces other features leave room for, by place: "bar" (top bar, right), "status" (status bar), "run" (beside Run), "settings" (a page of the settings), "rail" (a section of the rail), "reading" (a drawer on the reading side; `when` opens and closes it), "guide" (between the tabs of the reading side and what is read), "empty" (under the field of a reading side where nothing is open). */
export type Slot = {
  place: "bar" | "status" | "run" | "settings" | "rail" | "home" | "reading" | "guide" | "empty";
  id: string;
  order: number;
  title?: string;
  /** Other words a page of the settings is looked for with. */ also?: string;
  load: Lazy<any>;
  when?: () => boolean;
};
export const slots: Slot[] = [];
export const registerSlot = (s: Slot) => {
  slots.push(s);
  slots.sort((a, b) => a.order - b.order);
};

/** Results for the palette. `q` is trimmed and, but for `first`, never empty. Return the best few, quickly. */
export type Found = {
  title: string;
  note?: string;
  /** A passage under the title, up to two lines. What matched stands between \\x02 and \\x03. */ text?: string;
  /** The title is one itself: a line that somebody wrote. */ passage?: boolean;
  /** Other words it is looked for with. */ also?: string[];
  icon?: Component<any>;
  path?: string;
  score?: number;
  /** `beside`: chosen with Ctrl, to open in the other group. */ run: (beside?: boolean) => unknown;
  /** How far to indent the title. */ depth?: number;
  /** Two letters in place of the icon: a language. */ sign?: string;
  keys?: string;
  /** Letters of the title that matched. */ marks?: number[];
  /** Starts a new heading in a lookup. */ group?: string;
  /** Called when the row is highlighted, to show it in place. */ peek?: () => void;
};
export type Finder = {
  id: string;
  heading: string;
  order: number;
  /** Has something to offer before anything is typed too. `q` is empty then. */ first?: boolean;
  find: (q: string, signal: AbortSignal) => Found[] | Promise<Found[]>;
  /** What can be done with an address that was pasted, besides opening it. */ link?: (
    url: string,
  ) => Found | undefined;
};
export const finders: Finder[] = [];
export const registerFinder = (f: Finder) => {
  finders.push(f);
  finders.sort((a, b) => a.order - b.order);
};

/** The palette's box used for one thing: files, symbols, a line. Open it with run("palette.open", text, id). `q` may be empty. */
export type Lookup = {
  id: string;
  placeholder: string;
  /** Shown when nothing is found. */ none?: string;
  /** The same before anything is typed, when there is nothing to choose from. */ empty?: string;
  find: (q: string, signal: AbortSignal) => Found[] | Promise<Found[]>;
  /** It closed without a choice: put back what peeking moved. */ leave?: () => void;
};
export const lookups = new Map<string, Lookup>();
export const registerLookup = (l: Lookup) => void lookups.set(l.id, l);

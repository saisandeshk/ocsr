// Where features plug in. A feature's index.ts calls these once at startup and nothing else has to know about it.
import type { Component } from "svelte";
import type { Source, SourceKind } from "../../../shared/types";
type Lazy<P extends Record<string, any>> = () => Promise<{ default: Component<P> }>;
/** Fetches a part before it is shown. Once here, it appears without a gap. */
export const prepare = (load: Lazy<any>) => (ready.has(load) ? Promise.resolve(ready.get(load)!) : load().then((m) => (ready.set(load, m.default), m.default))), prepared = (load: Lazy<any>) => ready.get(load);
const ready = new WeakMap<Lazy<any>, Component<any>>();

/** Something that can be open on the reading side. The component stays mounted while its tab is open; `active` says whether it is the one showing. */
export type SourceView = { kind: SourceKind; label: string; icon: Component<any>; load: Lazy<{ source: Source; active: boolean }>; /** Turns a pasted address into this kind, or returns nothing. Higher `rank` is asked first. */ claim?: (url: URL) => Partial<Source> | undefined | Promise<Partial<Source> | undefined>; rank?: number };
export const sourceViews = new Map<string, SourceView>();
export const registerSource = (v: SourceView) => void sourceViews.set(v.kind, v);

/** A tab in the panel under (or beside) the editor. */
export type Panel = { id: string; title: string; icon: Component<any>; order: number; load: Lazy<{ active: boolean }>; when?: () => boolean; badge?: () => string | number | null | undefined; /** Drawn at the right end of the panel's bar while it is open. */ tools?: Lazy<Record<string, never>> };
export const panels: Panel[] = [];
export const registerPanel = (p: Panel) => { panels.push(p); panels.sort((a, b) => a.order - b.order); };

/** A whole screen, by the first word of the address. */
export type Screen = { view: string; title: () => string; /** The line whose color the screen takes. */ path?: () => string | undefined; load: Lazy<Record<string, never>> };
export const screens = new Map<string, Screen>();
export const registerScreen = (s: Screen) => void screens.set(s.view, s);

/** Small pieces other features leave room for, by place: "bar" (top bar, right), "status" (status bar), "run" (beside Run), "settings" (a page of the settings), "rail" (a section of the rail), "reading" (a drawer on the reading side; `when` opens and closes it). */
export type Slot = { place: "bar" | "status" | "run" | "settings" | "rail" | "home" | "reading"; id: string; order: number; title?: string; load: Lazy<any>; when?: () => boolean };
export const slots: Slot[] = [];
export const registerSlot = (s: Slot) => { slots.push(s); slots.sort((a, b) => a.order - b.order); };

/** Results for the palette. `q` is trimmed and never empty. Return the best few, quickly. */
export type Found = { title: string; note?: string; icon?: Component<any>; path?: string; score?: number; run: () => void };
export type Finder = { id: string; heading: string; order: number; find: (q: string, signal: AbortSignal) => Found[] | Promise<Found[]> };
export const finders: Finder[] = [];
export const registerFinder = (f: Finder) => { finders.push(f); finders.sort((a, b) => a.order - b.order); };

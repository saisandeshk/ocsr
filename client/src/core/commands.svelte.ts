// Everything the app can do, by name. The palette lists them, keys call them, buttons share them.
import type { Component } from "svelte";
import { fail } from "./toast.svelte";
import { prefs } from "./prefs.svelte";
export type Command = { id: string; title: string; group?: string; keys?: string; icon?: Component<any>; /** Hidden and off when this says no. */ when?: () => boolean; /** Works while typing in an editor or a field too. Shortcuts with Ctrl, Alt or an F-key do by default. */ typing?: boolean; run: (...args: any[]) => unknown };
export const commands = $state<Record<string, Command>>({});
export function command(...list: Command[]) { for (const c of list) commands[c.id] = c; return () => list.forEach((c) => commands[c.id] === c && delete commands[c.id]); }
export const can = (id: string) => !!commands[id] && (commands[id].when?.() ?? true);
export async function run(id: string, ...args: any[]) { if (!can(id)) return; try { return await commands[id].run(...args); } catch (e) { fail(e); } }
export const keysOf = (id: string) => prefs.keys[id] ?? commands[id]?.keys ?? "";
/** Whoever returns true here keeps a key for itself before any command sees it: a shell, for the Ctrl keys it lives by. */
export const claims = new Set<(chord: string, e: KeyboardEvent) => boolean>();
export function chord(e: KeyboardEvent) {
  const k = e.code.startsWith("Key") ? e.code.slice(3) : e.code.startsWith("Digit") ? e.code.slice(5) : e.code === "BracketLeft" ? "[" : e.code === "BracketRight" ? "]" : e.code === "Slash" ? "/" : e.code === "Period" ? "." : e.code === "Comma" ? "," : e.code === "Backslash" ? "\\" : e.code === "Backquote" ? "Backquote" : e.key;
  return [(e.ctrlKey || e.metaKey) && "Mod", e.altKey && "Alt", e.shiftKey && "Shift", k].filter(Boolean).join("+");
}
/** Capture phase, so the app's own keys win over the editor's and the page's. */
export function keyboard(e: KeyboardEvent) {
  if (e.defaultPrevented || e.isComposing || ["Control", "Shift", "Alt", "Meta"].includes(e.key)) return;
  const c = chord(e); for (const f of claims) if (f(c, e)) return;
  const typing = (e.target as HTMLElement)?.closest?.("input, textarea, select, [contenteditable], .monaco-editor, .xterm"), strong = /^(Mod|Alt)\+/.test(c) || /^F\d+$/.test(e.key) || /\+F\d+$/.test(c);
  const hit = Object.values(commands).find((x) => keysOf(x.id).split(" ").includes(c) && (x.when?.() ?? true) && (!typing || strong || x.typing));
  if (hit) { e.preventDefault(); e.stopPropagation(); run(hit.id); }
}

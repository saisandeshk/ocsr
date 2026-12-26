// Everything the app can do, by name. The palette lists them, keys call them, buttons share them.
import { untrack, type Component } from "svelte";
import type { Press } from "../../../shared/helper";
import { fail, toast } from "./toast.svelte";
import { prefs } from "./prefs.svelte";
export type Command = {
  id: string;
  title: string;
  group?: string;
  /** Other words it is looked for with, such as its name in another editor. */ also?: string;
  keys?: string;
  icon?: Component<any>;
  /** Hidden and off when this says no. */ when?: () => boolean;
  /** Why it is off, in one sentence, for whoever presses its keys all the same. */ off?: () => string;
  /** Works while typing in an editor or a field too. Shortcuts with Ctrl, Alt or an F-key do by default. */ typing?: boolean;
  /** Its keys work only while the code has the focus, and there they win. */ where?: "code";
  /** Belongs to where the focus is (bold in the notes), so it wins over an app command on the same keys. Needs a `when`. */ here?: boolean;
  /** Gives way to any other command on the same keys. */ last?: boolean;
  run: (...args: any[]) => unknown;
};
export const commands = $state<Record<string, Command>>({});
export function command(...list: Command[]) {
  for (const c of list) commands[c.id] = c;
  // What the list holds is a proxy of what it was given, and only that is equal to itself later.
  const held = untrack(() => list.map((c) => commands[c.id]));
  return () => held.forEach((c) => commands[c.id] === c && delete commands[c.id]);
}
export const can = (id: string) => !!commands[id] && (commands[id].when?.() ?? true);
let count = 0;
/** How many commands were given so far: whoever finishes late can tell whether the owner has gone on to something else. */
export const given = () => count;
export async function run(id: string, ...args: any[]) {
  if (!can(id)) return;
  count++;
  try {
    return await commands[id].run(...args);
  } catch (e) {
    fail(e);
  }
}
export const keysOf = (id: string) => prefs.keys[id] ?? commands[id]?.keys ?? "";
const named: Record<string, string> = {
  BracketLeft: "[",
  BracketRight: "]",
  Slash: "/",
  Period: ".",
  Comma: ",",
  Backslash: "\\",
  Backquote: "Backquote",
  Space: "Space",
  Minus: "-",
  Equal: "=",
  Semicolon: ";",
  Quote: "'",
};
/** Whoever returns true here keeps a key for itself before any command sees it: Vim, for the Ctrl keys it lives by. */
export const claims = new Set<(chord: string, e: KeyboardEvent) => boolean>();
/** The letter printed on the key, whatever the layout. Where it is no Latin letter, the key's place tells; a touch keyboard sends
 *  no place. Plus is "=", the key it shares on most keyboards, wherever it is: on others it has one of its own, and on the numbers. */
export function chord(e: Press & Partial<KeyboardEvent>) {
  if (e.key.length === 1 && e.getModifierState?.("AltGraph")) return e.key; // AltGr types a sign, though it also says Ctrl and Alt
  const k = /^[a-z]$/i.test(e.key)
    ? e.key.toUpperCase()
    : e.key === "+"
      ? "="
      : e.code.startsWith("Key")
        ? e.code.slice(3)
        : e.code.startsWith("Digit")
          ? e.code.slice(5)
          : (named[e.code] ?? { " ": "Space", "`": "Backquote" }[e.key] ?? e.key);
  return [(e.ctrlKey || e.metaKey) && "Mod", e.altKey && "Alt", e.shiftKey && "Shift", k].filter(Boolean).join("+");
}
/** Shortcuts that work while typing: with Ctrl or Alt, or a function key. */
export const strong = (c: string) => /^(Mod|Alt)\+/.test(c) || /(^|\+)F\d+$/.test(c);
/** Does what a shortcut stands for. Says whether there was anything to do. Where two commands share a key, the one made for where the focus is wins.
 *  A command that is off now may say why: but not in a terminal, where the same keys belong to the shell. */
export function press(c: string, typing = false, code = false, shell = false) {
  const all = Object.values(commands).filter(
    (x) => (code || x.where !== "code") && (!typing || strong(c) || x.typing) && keysOf(x.id).split(" ").includes(c),
  );
  const hits = all.filter((x) => x.when?.() ?? true);
  const hit = hits.find((x) => x.here || x.where === "code") ?? hits.find((x) => !x.last) ?? hits[0];
  const off = hit || shell ? undefined : all.find((x) => x.off);
  if (hit) run(hit.id);
  else if (off) toast(off.off!());
  return !!(hit || off);
}
/** Capture phase, so the app's own keys win over the editor's and the page's. */
export function keyboard(e: KeyboardEvent) {
  if (e.defaultPrevented || e.isComposing || ["Control", "Shift", "Alt", "Meta"].includes(e.key)) return;
  const c = chord(e);
  for (const f of claims) if (f(c, e)) return;
  const at = e.target as HTMLElement | null;
  const code = !!at?.matches?.(".monaco-editor .inputarea, .monaco-editor .native-edit-context");
  const typing = !!at?.closest?.("input, textarea, select, [contenteditable], .monaco-editor, .xterm");
  // In a text field Ctrl+Enter finishes the writing, and only the field knows what that means.
  if (c === "Mod+Enter" && at?.tagName === "TEXTAREA" && !at.closest(".monaco-editor, .xterm")) return;
  if (press(c, typing, code, !!at?.closest?.(".xterm"))) {
    e.preventDefault();
    e.stopPropagation();
  }
}

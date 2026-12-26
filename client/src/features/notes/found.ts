// Opening a note where it was written, from anywhere.
import { exported, type NoteGroup } from "../../../../shared/notes";
import type { Found } from "../../core/registry";
import { fail } from "../../core/toast.svelte";
import { iconOf } from "./icons";
import { notes } from "./notes.svelte";
import { enter } from "./place";

export async function openNote(workspace: string, line?: number) {
  try {
    await enter(workspace);
    await notes.show({ line });
  } catch (e) {
    fail(e);
  }
}
/** One line of a block without its signs, for a list: the one that has the words that were looked for, and of a long one the
 *  part where they begin. */
export function gist(text: string, q = "") {
  const words = q.toLowerCase().split(/\s+/).filter(Boolean);
  const lines = bare(text);
  const own = words.length && lines.find((l) => words.every((w) => l.toLowerCase().includes(w)));
  const t = own || lines.join(" ");
  const first = words[0];
  const i = first ? t.toLowerCase().indexOf(first) : -1;
  const from = i > 50 ? t.lastIndexOf(" ", i - 20) + 1 : 0;
  return (from ? "… " : "") + t.slice(from, from + 72).trim() + (t.length > from + 72 ? "…" : "");
}
const bare = (text: string) =>
  exported(text)
    .replace(/^\s*(`{3,}|~{3,}).*$/gm, "")
    .replace(/!?\[((?:\\.|[^\]\\])*)\]\([^)]*\)/g, "$1")
    .replace(/^[\s>]*(#{1,6}\s|[-+*]\s|\d+[.)]\s)?(\[[ xX]\]\s)?/gm, "")
    .replace(/\\([!-/:-@[-`{-~])/g, "$1")
    .replace(/(\*\*|__|~~|`)/g, "")
    .split("\n")
    .filter((l) => l.trim());
export const found = (groups: NoteGroup[], q: string): Found[] =>
  groups
    .flatMap((g) =>
      g.blocks.map((b) => ({
        title: gist(b.text, q),
        passage: true,
        note: g.name,
        icon: iconOf(b.kind === "text" || b.kind === "head" ? "notes" : b.kind),
        path: g.path,
        run: () => void openNote(g.id, b.line),
      })),
    )
    .slice(0, 6);

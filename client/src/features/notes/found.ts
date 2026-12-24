// Opening a note where it was written, from anywhere.
import { exported, type NoteGroup } from "../../../../shared/notes";
import type { Found } from "../../core/registry";
import { fail } from "../../core/toast.svelte";
import { iconOf } from "./icons";
import { notes } from "./notes.svelte";
import { enter } from "./place";

export async function openNote(workspace: string, line?: number) { try { await enter(workspace); await notes.show({ line }); } catch (e) { fail(e); } }
/** One line of a block without its signs, for a list. */
export const gist = (text: string) => exported(text).replace(/^\s*(`{3,}|~{3,}).*$/gm, "").replace(/!?\[((?:\\.|[^\]\\])*)\]\([^)]*\)/g, "$1").replace(/^[\s>]*(#{1,6}\s|[-+*]\s|\d+[.)]\s)?(\[[ xX]\]\s)?/gm, "").replace(/\\([!-/:-@[-`{-~])/g, "$1").replace(/(\*\*|__|~~|`)/g, "").split("\n").filter((l) => l.trim()).join(" ").slice(0, 160);
export const found = (groups: NoteGroup[]): Found[] => groups.flatMap((g) => g.blocks.map((b) => ({ title: gist(b.text), note: g.name, icon: iconOf(b.kind === "text" || b.kind === "head" ? "notes" : b.kind), path: g.path, run: () => void openNote(g.id, b.line) }))).slice(0, 6);

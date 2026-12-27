// What each lesson of a course is about, in one line. Fetched once for each state of the material.
import { api } from "../../core/api";
import { roadmap } from "../../core/atlas.svelte";

type Lines = Record<string, string>;
const kept = new Map<string, Lines>();
let of = "";
export async function linesOf(id: string): Promise<Lines> {
  const { v } = await roadmap.version();
  if (of !== v) kept.clear();
  of = v;
  const had = kept.get(id);
  if (had) return had;
  const { lines } = await api.get<{ lines: Lines }>(`/course/${id}?v=${v}`);
  kept.set(id, lines);
  return lines;
}
/** Those that are here already, so that a page can begin with them. */
export const known = (id: string): Lines => kept.get(id) ?? {};

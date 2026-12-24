// Documents by their ref, kept while the window is open. What you are likely to open next is fetched before you ask for it.
import type { Doc, LessonRef, Source, SourceKind } from "../../../../shared/types";
import { api, enc } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";

const coming = new Map<string, Promise<Doc>>(), here = new Map<string, Doc>();
/** The document, if it has arrived already: then it can be shown in the same frame. */
export const have = (ref: string) => here.get(ref);
export function fetchDoc(ref: string): Promise<Doc> {
  const old = coming.get(ref); if (old) { coming.delete(ref); coming.set(ref, old); return old; }
  const p = api.get<Doc>("/doc/" + enc(ref)).then((d) => { if (coming.get(ref) === p) here.set(ref, d); return d; });
  coming.set(ref, p); p.catch(() => coming.get(ref) === p && coming.delete(ref));
  if (coming.size > 40) { const oldest = coming.keys().next().value!; coming.delete(oldest); here.delete(oldest); } return p;
}
on("content", (e) => { if (!e.source) { coming.clear(); here.clear(); } });

export const kindOf = (ref: string): SourceKind => (ref.startsWith("oser/") ? "exercise" : ref.startsWith("trentorch/") ? "problem" : "lesson");
export const said = (d: Pick<Doc, "kind" | "no">) => (d.kind === "lesson" ? (d.no ? `Lesson ${d.no}` : "") : d.no ? `${d.kind === "problem" ? "Problem" : "Step"} ${d.no}` : "");
export const thing = (d: Doc, at?: Source["at"]): Omit<Source, "id"> => ({ kind: d.kind, ref: d.ref, title: d.title, by: said(d) || undefined, ...(at ? { at } : {}) });

/** Turns a tab to another document, or opens it in a tab of its own. The page turns when the next one is there. */
export async function turnTo(from: Source, to: string, o: { apart?: boolean; back?: boolean } = {}) {
  const [ref, a] = to.split("#"), d = await fetchDoc(ref), next = thing(d, a ? { a, n: 0, f: 0, flash: true } : undefined);
  if (o.apart) return void desk.add(next, { after: from.id });
  // Where the reader was goes on the trail, so that Back leads to the very line.
  const now = desk.sources.find((s) => s.id === from.id) ?? from; desk.turn(from.id, { ...next, trail: [...(now.trail ?? []), { ref: now.ref!, at: now.at }].slice(-40) });
}
export async function turnBack(from: Source) {
  const trail = [...(from.trail ?? [])], last = trail.pop(); if (!last) return; const d = await fetchDoc(last.ref); desk.turn(from.id, { ...thing(d, last.at), trail });
}
export const title = (l: LessonRef) => (l.no && !/^\D/.test(l.no) ? `${l.no} ${l.title}` : l.title);

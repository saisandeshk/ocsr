// Documents by their ref, kept while the window is open. What you are likely to open next is fetched before you ask for it.
import { isWeb } from "../../../../shared/notebooks";
import type { Doc, LessonRef, Source, SourceKind } from "../../../../shared/types";
import { api, enc } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { on } from "../../core/events.svelte";

const coming = new Map<string, Promise<Doc>>();
const here = new Map<string, Doc>();
/** The document, if it has arrived already: then it can be shown in the same frame. */
export const have = (ref: string) => here.get(ref);
export function fetchDoc(ref: string): Promise<Doc> {
  const old = coming.get(ref);
  if (old) {
    coming.delete(ref);
    coming.set(ref, old);
    return old;
  }
  const p = api.get<Doc>("/doc/" + enc(ref)).then(async (d) => {
    if (d.notebook) d = await (await import("./notebook")).dress(d);
    if (coming.get(ref) === p) here.set(ref, d);
    return d;
  });
  coming.set(ref, p);
  p.catch(() => coming.get(ref) === p && coming.delete(ref));
  if (coming.size > 40) {
    const oldest = coming.keys().next().value!;
    coming.delete(oldest);
    here.delete(oldest);
  }
  return p;
}
// What lies in the other tabs is there before one goes to it, and also when the line is gone.
on("desk", ({ id }) =>
  setTimeout(async () => {
    for (const s of desk.sources.slice(0, 8))
      if (desk.ws?.id === id && s.ref && /^(lesson|exercise|problem)$/.test(s.kind))
        await fetchDoc(s.ref).catch(() => {});
  }, 1500),
);
on("content", (e) => {
  if (!e.source) {
    coming.clear();
    here.clear();
  }
});

export const kindOf = (ref: string): SourceKind =>
  /^(oser|desk)\//.test(ref)
    ? "exercise"
    : ref.startsWith("lab/")
      ? "lab"
      : /^(trentorch|made)\//.test(ref)
        ? "problem"
        : isWeb(ref)
          ? "notebook"
          : "lesson";
export const said = (d: Pick<Doc, "kind" | "no" | "notebook">) =>
  d.notebook
    ? (d.no ?? "")
    : d.kind === "lesson"
      ? d.no
        ? `Lesson ${d.no}`
        : ""
      : d.no
        ? d.kind === "lab"
          ? d.no
          : `${d.kind === "problem" ? "Problem" : "Step"} ${d.no}`
        : "";
export const thing = (d: Doc, at?: Source["at"]): Omit<Source, "id"> => ({
  kind: d.notebook ? "notebook" : d.kind,
  ref: d.ref,
  title: d.title,
  by: d.notebook ? d.courseTitle : said(d) || undefined,
  ...(d.notebook ? { url: d.notebook.page } : {}),
  ...(at ? { at } : {}),
});

/** Turns a tab to another document, or opens it in a tab of its own. The page turns when the next one is there. */
export async function turnTo(from: Source, to: string, o: { apart?: boolean; back?: boolean } = {}) {
  const [ref, a] = to.split("#");
  const d = await fetchDoc(ref);
  const next = thing(d, a ? { a, n: 0, f: 0, flash: true } : undefined);
  if (o.apart) return void desk.add(next, { after: from.id });
  desk.turn(from.id, next);
}
export async function turnBack(from: Source) {
  const trail = [...(from.trail ?? [])];
  const last = trail.pop();
  if (!last) return;
  const d = await fetchDoc(last.ref);
  desk.turn(from.id, { ...thing(d, last.at), trail });
}
export const title = (l: LessonRef) => (l.no && !/^\D/.test(l.no) ? `${l.no} ${l.title}` : l.title);

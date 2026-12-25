// What to do in a topic, and opening it: its workspace, a lesson, an exercise, a problem, a book, a video.
import type { LessonRef, Resource, Source, Step, Topic, Workspace } from "../../../../shared/types";
import { finished, lessonsOf, made, type Marks } from "../../../../shared/progress";
import { roadmap } from "../../core/atlas.svelte";
import { api } from "../../core/api";
import { desk, identify } from "../../core/desk.svelte";
import { sourceViews } from "../../core/registry";
import { go } from "../../core/router.svelte";
import { fail, toast } from "../../core/toast.svelte";

export type Thing = Omit<Source, "id">;
export const lesson = (l: LessonRef): Thing => ({ kind: "lesson", ref: l.ref, title: l.title, by: `Lesson ${l.no}` });
export const exercise = (s: Step): Thing => ({ kind: "exercise", ref: s.ref, title: s.title });
export const problem = (p: { ref: string; title: string }): Thing => ({ kind: "problem", ref: p.ref, title: p.title });
/** A book you have opens in the library; anything else, and a book you do not have, at its address. */
export const resource = async (r: Resource): Promise<Thing> =>
  (r.type === "book" && (await owned(r))) ||
  ({ ...((await identify(r.url)) ?? { kind: "site", url: r.url }), title: r.title, by: r.by } as Thing);

async function owned(r: Resource): Promise<Thing | null> {
  if (!sourceViews.has("pdf")) return null;
  const b = await api
    .get<{ id: string; title: string; by?: string; url?: string } | null>(
      `/library/match?${new URLSearchParams({ title: r.title, by: r.by ?? "" })}`,
    )
    .catch(() => null);
  return b && { kind: "pdf", ref: b.id, title: b.title, by: b.by, url: b.url };
}

/** The one next step: the lesson you were in, the next one, something to build, something to solve; without lessons, the main book or course. */
export type Next = { verb: string; title: string; open: () => Thing | Promise<Thing> };
export function nextStep(t: Topic, marks: Marks): Next | null {
  const lessons = lessonsOf(t);
  const left = lessons.filter((l) => !finished(marks[l.ref]));
  const at = left.filter((l) => marks[l.ref]?.opened).sort((a, b) => marks[b.ref].opened! - marks[a.ref].opened!)[0];
  const last = lessons.findLastIndex((l) => finished(marks[l.ref]));
  if (at) return { verb: `Continue ${at.no}`, title: at.title, open: () => lesson(at) };
  const l = lessons.slice(last + 1).find((x) => !finished(marks[x.ref])) ?? left[0];
  if (l) return { verb: last < 0 ? `Start with ${l.no}` : `Read ${l.no}`, title: l.title, open: () => lesson(l) };
  const main =
    t.resources.find((r) => r.role === "primary-course") ??
    t.resources.find((r) => r.role === "primary-text") ??
    t.resources[0];
  if (!lessons.length && main && !t.projects.length)
    return { verb: "Start with", title: main.title, open: () => resource(main) };
  const step = t.projects.flatMap((p) => p.steps).find((s) => !made(marks[s.ref]));
  if (step) return { verb: "Build", title: step.title, open: () => exercise(step) };
  const p = t.practice.flatMap((s) => s.problems).find((x) => !made(marks[x.ref]));
  return p ? { verb: "Solve", title: p.title, open: () => problem(p) } : null;
}

const same = (a: Thing, b: Thing) => a.kind === b.kind && (a.ref ? a.ref === b.ref : a.url === b.url);
const id = () => crypto.randomUUID().slice(0, 8);
/** Opens a topic's workspace, making it the first time, with something in front if you say what. */
export async function openTopic(topic: Topic, o: { path?: string; thing?: Thing } = {}) {
  try {
    if (desk.ws?.topic === topic.id) {
      if (o.thing) openThing(o.thing);
      return;
    }
    const w = await api.post<Workspace>("/workspaces", {
      name: topic.title,
      topic: topic.id,
      path: o.path ?? roadmap.home(topic.id),
      sources: [{ id: id(), kind: "topic", ref: topic.id, title: topic.title }],
    });
    if (o.thing) {
      const s = w.sources.find((x) => same(x, o.thing!));
      const front = s ? { ...s, at: { ...s.at, ...o.thing.at } } : { ...o.thing, id: id() };
      await api.patch(`/workspaces/${w.id}`, {
        active: front.id,
        ...(s && !o.thing.at
          ? {}
          : { sources: s ? w.sources.map((x) => (x === s ? front : x)) : [...w.sources, front] }),
        ...(w.view === "code" ? { view: "both" } : {}),
      });
    }
    go("/w/" + w.id);
  } catch (e) {
    fail(e);
  }
}
const family = (s: { kind: string; ref?: string }) =>
  s.kind +
  ":" +
  (s.ref ?? "")
    .split("/")
    .slice(0, s.kind === "lesson" ? 1 : -1)
    .join("/");
/** Opens something in this workspace. The next lesson of a course takes the tab of the one before; with Ctrl or the middle button it gets its own. */
export function openThing(s: Thing, apart = false) {
  const from = desk.sources.find(
    (x) => !same(x, s) && s.ref && family(x) === family(s) && (x.id === desk.ws?.active || x.kind === "lesson"),
  );
  if (!apart && from && !desk.sources.some((x) => same(x, s))) desk.turn(from.id, s);
  else desk.add(s);
}
export const openResource = (r: Resource) => resource(r).then((s) => void desk.add(s), fail);

export const roles: Record<string, string> = {
  "primary-text": "Main text",
  "primary-course": "Main course",
  practice: "Practice",
  secondary: "Fills a gap",
  reference: "To look things up",
  build: "Build it yourself",
};
export const kinds: Record<string, string> = {
  book: "Book",
  website: "Website",
  course: "Course",
  video: "Lectures",
  "video-series": "Videos",
  "practice-site": "Exercises",
  tool: "Tool",
  docs: "Manual",
  article: "Article",
  paper: "Paper",
  code: "Code",
};
export const said = (known: boolean, title: string, undo: () => void) =>
  toast(known ? `Marked ${title} as known` : `${title} is no longer marked as known`, {
    action: { label: "Undo", run: undo },
  });

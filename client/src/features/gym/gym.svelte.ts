// All there is to practise, as a whole: the sets of problems and the projects of every station, each of them once. What has been begun,
// what comes next, and what goes with a part of a course.
import { coursesOf } from "../../../../shared/courses";
import { nameOf } from "../../../../shared/labs";
import { finished, made } from "../../../../shared/progress";
import type { LessonRef, RouteStage, Topic } from "../../../../shared/types";
import { latest, progress, roadmap, standingOf } from "../../core/atlas.svelte";
import { desk } from "../../core/desk.svelte";
import { fail } from "../../core/toast.svelte";
import { labs } from "../labs/labs.svelte";
import { openDoc } from "../search/open";
import { exercise, openThing, problem } from "../topic/topic";

export type Item = {
  kind: "problem" | "exercise" | "lab";
  ref: string;
  title: string;
  level: string;
  set: Set;
  /** "Lab 6A". */ name?: string;
};
/** Something to do, wherever it was met. */
export type Task = Omit<Item, "set">;
/** A set of problems, a project whose steps are taken in their order, or the labs of a course. */
export type Set = { id: string; title: string; project: boolean; labs?: boolean; topic: Topic; items: Item[] };
export const levels = ["Beginner", "Intermediate", "Advanced", "Mastery"];

const sets = $derived.by(() => {
  const a = roadmap.atlas;
  const all = new Map<string, Set>();
  // Some are at several stations. They count where the lines come by first.
  for (const id of a ? new globalThis.Set(a.paths.flatMap((p) => p.topics)) : []) {
    const topic = a!.topics[id];
    const add = (ref: string, title: string, project: boolean, items: Omit<Item, "set">[]) => {
      const set: Set = all.get(ref) ?? { id: ref, title, project, topic, items: [] };
      all.set(ref, set);
      for (const x of items) if (!set.items.some((y) => y.ref === x.ref)) set.items.push({ ...x, set });
    };
    for (const p of topic.projects)
      add(
        p.ref,
        p.title,
        true,
        p.steps.map((s) => ({ kind: "exercise", ref: s.ref, title: s.title, level: "" })),
      );
    for (const s of topic.practice)
      add(
        s.ref,
        s.title,
        false,
        s.problems.map((p) => ({ kind: "problem", ref: p.ref, title: p.title, level: p.level })),
      );
  }
  return [...all.values()];
});
/** The labs of each course, in the order of its parts. They belong to it more than to a station, and it lends them its color. */
const labSets = $derived.by(() => {
  const a = roadmap.atlas;
  return (a ? coursesOf(a) : []).flatMap((c) => {
    const all = a!.courses.find((x) => x.id === c.id)!.labs;
    const topic = a!.topics[a!.paths.find((p) => p.id === c.path)?.topics[0] ?? ""];
    if (!all.length || !topic) return [];
    const set: Set = { id: "labs/" + c.id, title: c.title, project: false, labs: true, topic, items: [] };
    set.items = all.map((x) => ({ kind: "lab", ref: x.ref, title: x.title, level: "", set, name: nameOf(x.id) }));
    return [set];
  });
});
const items = $derived(new Map([...labSets, ...sets].flatMap((s) => s.items.map((x) => [x.ref, x] as const))));
const stations = $derived(Map.groupBy(sets, (s) => s.topic.id));
/** The lessons that teach what a problem trains, by the problem (content/practice.yaml says which). */
const taught = $derived.by(() => {
  const out = new Map<string, (LessonRef & { course: string })[]>();
  const a = roadmap.atlas;
  for (const c of a?.courses ?? [])
    for (const l of c.parts.flatMap((p) => p.lessons))
      for (const { ref } of a!.practice?.[l.ref] ?? []) out.set(ref, [...(out.get(ref) ?? []), { ...l, course: c.id }]);
  return out;
});

export const isMade = (x: Task) => made(progress.marks[x.ref]);
export const doneIn = (s: Set) => s.items.filter(isMade).length;
export const openedAt = (x: Item) => progress.marks[x.ref]?.opened ?? 0;
/** The one to go on with in a set: the one that was begun, or else the first that is not done. */
export const nextIn = (s: Set) => {
  const left = s.items.filter((x) => !isMade(x));
  return left.filter(openedAt).sort((a, b) => openedAt(b) - openedAt(a))[0] ?? left[0];
};
/** Words that many titles have: two that share one of these need not be about the same. */
const common =
  /^(network|neural|model|data|learning|deep|system|program|programming|design|control|method|library|practice|time|test|training|code|language|scratch)$/;
const words = (s: string) =>
  new globalThis.Set(
    s
      .toLowerCase()
      .split(/[^a-z0-9+#]+/)
      .filter((w) => w.length > 2 && !/^(and|the|for|with|from|your|what|how|part|basics?|of|in|to)$/.test(w))
      .map((w) => w.replace(/(ies)$/, "y").replace(/([^s])s$/, "$1")),
  );

class Gym {
  sets = $derived(sets);
  labs = $derived(labSets);
  /** The stations at which there is something, in the order of the lines. */
  stations = $derived(stations);
  /** What was opened and is not done, the last one first. */
  begun = $derived(
    [...items.values()].filter((x) => openedAt(x) && !isMade(x)).sort((a, b) => openedAt(b) - openedAt(a)),
  );
  done = $derived([...items.values()].filter(isMade).length);
  size = $derived(items.size);
  /** Something for now: at the station where the reader is, or where they were before, or else at the first there is. */
  next = $derived.by((): Item | undefined => {
    const been = [...stations.keys()].filter((id) => ["underway", "known", "fading"].includes(standingOf(id).state));
    been.sort((a, b) => (progress.marks[b]?.opened ?? 0) - (progress.marks[a]?.opened ?? 0));
    for (const id of new globalThis.Set([latest(), ...been, ...stations.keys()]))
      for (const s of stations.get(id) ?? []) {
        const x = nextIn(s);
        if (x) return x;
      }
  });
  of = (ref: string) => items.get(ref);
  /** The problems that train what a lesson teaches, the ones to begin with first. */
  forLesson = (ref: string): Task[] =>
    roadmap.atlas?.practice?.[ref]?.map((x) => ({ kind: "problem", ref: x.ref, title: x.title, level: x.level })) ?? [];
  /** The lesson behind a problem. Taught in several courses, it is the one of the course that was read last. */
  lessonFor(ref: string): LessonRef | undefined {
    const all = taught.get(ref) ?? [];
    const read = (course: string) =>
      Object.entries(progress.marks).reduce(
        (n, [k, m]) => (k.startsWith(course + "/") ? Math.max(n, m.opened ?? 0) : n),
        0,
      );
    return all.length > 1 ? all.map((l) => ({ l, at: read(l.course) })).sort((a, b) => b.at - a.at)[0].l : all[0];
  }
  /** What comes after a problem: another one about the same lesson, or, with all of them solved, that lesson or the one behind it. */
  after(ref: string): { ref: string; title: string } | undefined {
    const from = this.lessonFor(ref);
    if (!from) return;
    const left = this.forLesson(from.ref).find((x) => x.ref !== ref && !isMade(x));
    if (left || !finished(progress.marks[from.ref])) return left ?? from;
    const all = roadmap.atlas!.courses.flatMap((c) => c.parts.flatMap((p) => p.lessons));
    return all[all.findIndex((l) => l.ref === from.ref) + 1];
  }
  /** Any one that is not done, from where the reader has been, or from everywhere. */
  any(level = "") {
    const left = [...items.values()].filter((x) => x.kind !== "lab" && !isMade(x) && (!level || x.level === level));
    const near = left.filter((x) => standingOf(x.set.topic.id).state !== "new");
    const from = near.length > 4 ? near : left;
    return from[Math.floor(Math.random() * from.length)];
  }
  /** What goes with a part of a course: of all that is at its stations, what is called like it or like one of its lessons. */
  forPart(g: RouteStage, most = 4): Set[] {
    const here = new globalThis.Set(g.steps.map((s) => s.topic));
    const title = words(g.title);
    const lessons = words(g.steps.map((s) => s.title).join(" "));
    return sets
      .filter((s) => here.has(s.topic.id))
      .map((s) => {
        const w = [...words(s.title)];
        const worth = (x: string) =>
          title.has(x) ? (common.test(x) ? 1 : 3) : lessons.has(x) ? (common.test(x) ? 0.5 : 1) : 0;
        const own = w.some((x) => !common.test(x) && worth(x));
        return { s, score: own ? w.reduce((n, x) => n + worth(x), 0) / w.length : 0 };
      })
      .filter((x) => x.score >= 0.75)
      .sort((a, b) => b.score - a.score)
      .slice(0, most)
      .map((x) => x.s);
  }
  /** Beside what is open, or where it was begun, or at its station. */
  open(x: Task) {
    if (x.kind === "lab") return labs.open(x.ref);
    if (desk.ws) return openThing(x.kind === "problem" ? problem(x) : exercise(x));
    return openDoc(x.ref).catch(fail);
  }
}
export const gym = new Gym();

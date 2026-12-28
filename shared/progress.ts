// What the reader has done, and what that says about a topic. The server and the client use the same rules.
import type { ProblemSet, Topic } from "./types.ts";

/** Times, in milliseconds. `done`: the reader said so. `passed`: the tests did. `due`: when a review of it falls due. */
export type Mark = { opened?: number; read?: number; done?: number; passed?: number; due?: number };
export type Marks = Record<string, Mark>;
/** `true` means now, `false` takes it back. */
export type Change = { opened?: boolean; read?: boolean; done?: boolean; passed?: boolean; due?: number | null };
export type State = "new" | "underway" | "known" | "fading";
export type Standing = {
  state: State;
  /** The reason, in the reader's words. */ why: string;
  read: number;
  lessons: number;
  made: number;
  tasks: number;
};

/** Read to the end, said to be done, or proven by tests. */
export const finished = (m?: Mark) => !!(m && (m.read || m.done || m.passed));
/** Building and solving count only when finished, not when read. */
export const made = (m?: Mark) => !!(m && (m.done || m.passed));

/** Applies a change to a mark. Returns null when nothing is left of it. */
export function apply(old: Mark | undefined, change: Change, now = Date.now()): Mark | null {
  const m: Mark = { ...old };
  for (const k of ["opened", "read", "done", "passed"] as const)
    if (change[k] === true) m[k] = k === "opened" ? now : (m[k] ?? now);
    else if (change[k] === false) delete m[k];
  if (change.due === null) delete m.due;
  else if (change.due !== undefined) m.due = change.due;
  if ((m.read || m.passed) && !m.opened) m.opened = now;
  return Object.keys(m).length ? m : null;
}

export const lessonsOf = (t: Topic) => t.parts.flatMap((p) => p.lessons);
export const tasksOf = (t: Topic) => [...t.projects.flatMap((p) => p.steps), ...t.practice.flatMap((s) => s.problems)];
const LEVELS = ["Beginner", "Intermediate", "Advanced", "Mastery"];
/** Up to so many problems of a station stand in one list. */
const FEW = 15;
/** The problems of a station in the groups in which it shows them. Few are one list, the first steps first. Of many, those whose
 *  group has only one or two stand together at the end. */
export function setsOf(t: Topic): ProblemSet[] {
  const all: ProblemSet[] = [];
  const seen = new Set<string>();
  for (const s of t.practice) {
    const problems = s.problems.filter((p) => !seen.has(p.ref) && seen.add(p.ref));
    const same = all.find((x) => x.title === s.title);
    if (same) same.problems.push(...problems);
    else if (problems.length) all.push({ ...s, problems });
  }
  const together = (ref: string, title: string, of: ProblemSet[]): ProblemSet => ({
    ref: `${t.id}/${ref}`,
    title,
    problems: of.flatMap((s) => s.problems).sort((a, b) => LEVELS.indexOf(a.level) - LEVELS.indexOf(b.level)),
  });
  if (all.length > 1 && seen.size <= FEW) return [together("problems", "Problems", all)];
  const small = all.filter((s) => s.problems.length < 3);
  return small.length < 2 ? all : [...all.filter((s) => !small.includes(s)), together("others", "Others", small)];
}
const LATE = 3 * 86_400_000;
/** "1 lesson", "12 lessons". */
export const many = (n: number, one: string) => `${n} ${one}${n === 1 ? "" : "s"}`;

/** The rules, whole:
 *  known     you said so; or every lesson is read and, when there is something to build or solve, one of those is done.
 *  fading    known, and a review of it is more than three days late.
 *  underway  you opened it, or finished anything in it.
 *  new       none of these. */
export function standing(t: Topic, marks: Marks, now = Date.now()): Standing {
  const said = marks[t.id];
  const lessons = lessonsOf(t);
  const tasks = tasksOf(t);
  const read = lessons.filter((l) => finished(marks[l.ref])).length;
  const done = tasks.filter((s) => made(marks[s.ref])).length;
  const known = !!said?.done || (lessons.length > 0 && read === lessons.length && (!tasks.length || done > 0));
  const late =
    known &&
    [t.id, ...lessons.map((l) => l.ref), ...tasks.map((s) => s.ref)].some(
      (r) => (marks[r]?.due ?? Infinity) < now - LATE,
    );
  const state: State = late ? "fading" : known ? "known" : said?.opened || read || done ? "underway" : "new";
  const all = many(lessons.length, "lesson");
  const some = read ? (read === lessons.length ? `All ${all}` : `${read} of ${all}`) : "";
  const tried = done ? many(done, "exercise") : "";
  // Both in one line beside a button: then what was done with them goes without saying.
  const parts = some && tried ? `${some}, ${tried}` : some ? some + " read" : tried && tried + " done";
  const why = late
    ? "You knew this, and its reviews are overdue"
    : said?.done
      ? "You said you know this"
      : parts || (state === "underway" ? "Opened, nothing finished yet" : "Not started");
  return { state, why, read, lessons: lessons.length, made: done, tasks: tasks.length };
}

// Today: a few steps that one need not think up. What is about to be forgotten, the next lesson of a course, something to build with it,
// and three questions about it. The marks of the desk say what is done. Only which steps there are today is kept, and what was left out.
import { finished, made } from "../../../../shared/progress";
import { nameOf } from "../../../../shared/labs";
import type { Route } from "../../../../shared/types";
import { mark, progress, roadmap } from "../../core/atlas.svelte";
import { desk } from "../../core/desk.svelte";
import { prefs, setPref } from "../../core/prefs.svelte";
import { go, route } from "../../core/router.svelte";
import { toast } from "../../core/toast.svelte";
import { gym, isMade, nextIn, type Task } from "../gym/gym.svelte";
import { hunts, openHunt } from "../hunt/hunts.svelte";
import { labs } from "../labs/labs.svelte";
import { review } from "../review/review.svelte";
import { current, openStep, placesOf, routeOf } from "../route/route.svelte";
import { shelf } from "../shelf/shelf.svelte";

export type Step = {
  kind: "review" | "lesson" | "lab" | "problem" | "exercise" | "hunt" | "questions";
  /** What it is known by today. */ key: string;
  ref: string;
  title: string;
  /** What stands before the title: "Lesson 3.4". */ name: string;
};
type Plan = {
  day: string;
  course: string;
  steps: Step[];
  /** Finished without a mark of the desk, or left out. */ done: string[];
};

/** The day begins when one gets up, and not at midnight. */
const dayOf = (now = Date.now()) => new Date(now - 4 * 3600_000).toLocaleDateString("en-CA");
let day = $state(dayOf());
setInterval(() => day !== dayOf() && (day = dayOf()), 60_000);

const RECENT = 10 * 864e5;
/** Something to do with one's hands for this lesson: its lab, a problem that trains what it teaches, a lab of an earlier lesson that was
 *  left out, what goes with its part, or the mistake of the day. */
function work(course: Route, ref: string): Step | undefined {
  const lab = labs.forLesson(ref).find((x) => !labs.passed(x.ref));
  if (lab) return { kind: "lab", key: lab.ref, ref: lab.ref, title: lab.title, name: nameOf(lab.id) };
  const solve = (x: Task): Step => ({
    kind: x.kind,
    key: x.ref,
    ref: x.ref,
    title: x.title,
    name: x.kind === "problem" ? "Solve" : "Build",
  });
  const trains = gym.forLesson(ref).find((x) => !isMade(x));
  if (trains) return solve(trains);
  const stage = course.stages[placesOf(course).find((p) => p.at.ref === ref)?.stage ?? -1];
  const own =
    stage &&
    labs
      .forPart(course.id, Number(stage.no))
      .find((x) => !labs.passed(x.ref) && !!x.lesson && finished(progress.marks[x.lesson]));
  if (own) return { kind: "lab", key: own.ref, ref: own.ref, title: own.title, name: nameOf(own.id) };
  const x = stage && gym.forPart(stage).flatMap((s) => nextIn(s) ?? [])[0];
  if (x) return solve(x);
  const h = hunts.today?.hunt;
  return h && h.state !== "found"
    ? { kind: "hunt", key: "hunt/" + h.id, ref: h.id, title: h.title, name: "Find the mistake" }
    : undefined;
}
/** One round: a lab that was left in the middle, or else the next lesson with what goes with it. */
function round(course: Route, taken: Step[]): Step[] {
  const has = (key: string) => taken.some((s) => s.key === key);
  const at = current(course);
  const next = at && !finished(progress.marks[at.at.ref]) ? at : null;
  const left = labs.all
    .filter((x) => x.course === course.id && !labs.passed(x.ref) && !has(x.ref))
    .filter((x) => Date.now() - (progress.marks[x.ref]?.opened ?? 0) < RECENT)
    .sort((a, b) => progress.marks[b.ref]!.opened! - progress.marks[a.ref]!.opened!)[0];
  const out: Step[] = [];
  if (left)
    out.push({ kind: "lab", key: left.ref, ref: left.ref, title: left.title, name: `Go on with ${nameOf(left.id)}` });
  if (next && !has(next.at.ref)) {
    const l = next.at;
    out.push({ kind: "lesson", key: l.ref!, ref: l.ref!, title: l.title, name: `Lesson ${l.no}` });
    const hands = left ? undefined : work(course, l.ref!);
    if (hands && !has(hands.key)) out.push(hands);
    out.push({
      kind: "questions",
      key: "questions/" + l.ref,
      ref: l.ref!,
      title: `about ${l.title}`,
      name: "Three questions",
    });
  }
  return out;
}

class Today {
  /** Which course it goes along: the one that was chosen, the one that was read last, or the first. */
  course = $derived.by(() => {
    const chosen = routeOf(
      (prefs.today as Plan | null | undefined)?.course ?? (prefs.todayCourse as string | undefined),
    );
    return chosen ?? shelf.begun[0]?.route ?? roadmap.courses[0];
  });
  /** What was begun today. */
  private kept = $derived((prefs.today as Plan | null | undefined)?.day === day ? (prefs.today as Plan) : undefined);
  running = $derived(!!this.kept && this.kept.steps.some((s) => !this.isDone(s)));
  /** Today's steps, or what they would be. */
  steps = $derived.by((): Step[] => {
    if (this.kept) return this.kept.steps;
    if (!this.course) return [];
    const n = review.waiting;
    const first: Step[] = n
      ? [
          {
            kind: "review",
            key: "review",
            ref: "",
            title: "from what you have learned",
            name: `${n} ${n === 1 ? "question" : "questions"}`,
          },
        ]
      : [];
    return [...first, ...round(this.course, [])];
  });
  begun = $derived(!!this.kept);
  now = $derived(this.steps.find((s) => !this.isDone(s)));
  done = $derived(this.steps.filter((s) => this.isDone(s)).length);

  isDone(s: Step): boolean {
    if (this.kept?.done.includes(s.key)) return true;
    const m = progress.marks[s.ref];
    if (s.kind === "review") return !!this.kept && !!review.summary && !review.waiting;
    if (s.kind === "lesson") return finished(m);
    if (s.kind === "hunt") return hunts.today?.hunt.id === s.ref && hunts.today.hunt.state === "found";
    return s.kind !== "questions" && made(m);
  }
  /** The step that stands in front now. */
  here = $derived.by((): Step | undefined => {
    if (route.view === "review") {
      const of = route.query.get("of");
      return this.steps.find((s) => (of ? s.kind === "questions" && s.ref === of : s.kind === "review"));
    }
    const tab = route.view === "w" ? desk.source : null;
    return tab ? this.steps.find((s) => s.kind === tab.kind && s.ref === tab.ref) : undefined;
  });

  private save(p: Partial<Plan>) {
    const was = this.kept ?? { day, course: this.course!.id, steps: $state.snapshot(this.steps) as Step[], done: [] };
    setPref("today", { ...($state.snapshot(was) as Plan), ...p });
  }
  /** Another course: what is done today stays, and the rest is made anew. */
  choose(course: Route) {
    if (this.kept) {
      const done = this.steps.filter((s) => this.isDone(s) || s.kind === "review");
      this.save({ course: course.id, steps: [...($state.snapshot(done) as Step[]), ...round(course, done)] });
    } else setPref("todayCourse", course.id);
  }
  async open(s: Step) {
    if (!this.kept) this.save({});
    if (s.kind === "review") return go("/review");
    if (s.kind === "questions") return go("/review?of=" + encodeURIComponent(s.ref));
    if (s.kind === "lab") return labs.start(s.ref);
    if (s.kind === "hunt") return openHunt(s.ref);
    if (s.kind === "lesson") {
      const at = placesOf(this.course!).find((p) => p.at.ref === s.ref);
      // It belongs into the workspace of its course, where the labs are too.
      return at && openStep(at, undefined, true);
    }
    const x = gym.of(s.ref);
    if (x) return gym.open(x);
  }
  /** On to the next step. What stands in front is done with that: a lesson is read, and anything else is enough for today. */
  async on() {
    const s = this.here;
    if (s && !this.isDone(s)) {
      if (s.kind === "lesson") mark(s.ref, { read: true });
      else this.save({ done: [...(this.kept?.done ?? []), s.key] });
    }
    const next = this.now;
    if (next) return this.open(next);
    go("/");
    toast("That was today", { kind: "ok" });
  }
  /** One lesson more, with what goes with it. */
  more() {
    if (!this.course) return;
    const add = round(this.course, this.steps);
    if (!add.length) return void toast("You have been through all of this course.");
    this.save({ steps: [...($state.snapshot(this.steps) as Step[]), ...add] });
    void this.open(add[0]);
  }
  leaveOut = (s: Step) => this.save({ done: [...(this.kept?.done ?? []), s.key] });
  end = () => setPref("today", null);
  /** What comes after the step in front, for whoever is about to finish it. */
  after = $derived(this.here && this.steps.find((s) => s !== this.here && !this.isDone(s)));
}
export const today = new Today();

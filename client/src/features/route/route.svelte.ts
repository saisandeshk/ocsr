// A route, and where the reader is on it. Nothing of its own is kept: what is done says where to go on.
import { finished, made } from "../../../../shared/progress";
import type { Route, RouteStep, Source, Workspace } from "../../../../shared/types";
import { clipOf, clipUrl } from "../../../../shared/web";
import { mark, markAll, progress, roadmap } from "../../core/atlas.svelte";
import { desk, identify } from "../../core/desk.svelte";
import { fail } from "../../core/toast.svelte";
import { openSpace, same, type Thing } from "../topic/topic";

/** A step where it stands: which stage of which route it is in, and the how manieth there. */
export type Place = { route: Route; stage: number; step: number; at: RouteStep };
const all = $derived(
  new Map(
    (roadmap.atlas?.routes ?? []).map((route) => [
      route.id,
      route.stages.flatMap((g, stage) => g.steps.map((at, step): Place => ({ route, stage, step, at }))),
    ]),
  ),
);
export const routeOf = (id?: string) => (id ? all.get(id)?.[0].route : undefined);
export const placesOf = (r: Route) => all.get(r.id) ?? [];

/** What is read or watched is done when the reader says so. What is built or solved is done when it works, or when they say so. */
const reads = (s: RouteStep) => s.kind === "lesson" || s.kind === "link";
export const isDone = (s: RouteStep) => {
  const m = progress.marks;
  return reads(s) ? finished(m[s.key]) || finished(m[s.ref]) : made(m[s.ref]);
};
export const isThrough = (r: Route, stage: number) => r.stages[stage].steps.every(isDone);
export const doneOn = (r: Route) => placesOf(r).filter((p) => isDone(p.at)).length;
export const verb = (s: RouteStep) =>
  ({ lesson: "Read", exercise: "Build", problem: "Solve", link: /youtu/.test(s.url ?? "") ? "Watch" : "Read" })[s.kind];
export function finish(s: RouteStep, done = true) {
  if (done) return mark(s.key, { [reads(s) ? "read" : "done"]: true });
  // A stretch is done also when the whole lesson is, so both are taken back.
  const not = { read: false, done: false, passed: false };
  markAll({ [s.key]: not, ...(finished(progress.marks[s.ref]) ? { [s.ref]: not } : {}) });
}

/** A route has marks of its own for where somebody was on it: the same lesson may have been open elsewhere. */
const openedOn = (p: Place) => `route/${p.route.id}@${p.at.key}`;
export const openedAt = (p: Place) => progress.marks[openedOn(p)]?.opened ?? 0;
/** The step to go on with: the one that was opened last, or the first after it that is not done. Null when nothing is left. */
export function current(r: Route): Place | null {
  const l = placesOf(r);
  const last = l.reduce((a, b) => (openedAt(b) > openedAt(a) ? b : a), l[0]);
  return !isDone(last.at) ? last : after(last);
}
/** The first step after this one that is not done, or one that was passed over. */
export function after(p: Place): Place | null {
  const l = placesOf(p.route);
  const i = l.indexOf(p);
  return l.slice(i + 1).find((x) => !isDone(x.at)) ?? l.slice(0, i).find((x) => !isDone(x.at)) ?? null;
}

const host = (u?: string) => (u && URL.canParse(u) ? new URL(u).hostname.replace(/^www\./, "") : "");
const canon = (u: string) => {
  const c = clipOf(new URL(u));
  return c ? clipUrl(c) : u;
};
/** The step that this source is, on this route. A page of the web stays the step while one reads on in its site. */
export const placeOf = (r: Route | undefined, s: Pick<Source, "kind" | "ref" | "url"> | null) =>
  r &&
  s &&
  placesOf(r).find(({ at }) =>
    at.kind === "link"
      ? !!s.url && (s.kind === "site" ? host(s.url) === host(at.url) : s.url === canon(at.url!))
      : at.kind === s.kind && at.ref === s.ref,
  );
/** Where the reader stands in the workspace that is open: its route, and the step in front, if it is one. */
export const here = {
  get route() {
    return routeOf(desk.ws?.topic ? undefined : desk.ws?.route);
  },
  get place() {
    return placeOf(this.route, desk.source);
  },
};

const pageOf = (r: Route): Thing => ({ kind: "route", ref: r.id, title: r.title });
const space = (r: Route) => ({ name: r.title, route: r.id, path: r.path, front: pageOf(r) });
/** Its workspace, with its page in front. */
export const openRoute = (r: Route) => openSpace(space(r), pageOf(r));
export async function openStep({ route, at }: Place) {
  try {
    const thing: Thing =
      at.kind === "link"
        ? ({ ...((await identify(at.url!)) ?? { kind: "site", url: at.url }), title: at.title, by: at.by } as Thing)
        : { kind: at.kind, ref: at.ref, title: at.title, ...(at.no ? { by: `Lesson ${at.no}` } : {}) };
    // The first time it opens where the stretch begins, and later where the reader left it.
    const begin = at.from ? { a: at.from, n: 0, f: 0, flash: true } : undefined;
    const known = (w: Workspace) => w.sources.some((s) => same(s, thing)) || !!w.left?.[thing.ref ?? ""];
    await openSpace(space(route), (w) => (begin && !known(w) ? { ...thing, at: begin } : thing));
  } catch (e) {
    fail(e);
  }
}
/** On to the next step. What was read is done with that. What is to be built or solved stays as it is, for its tests say when it is done.
 *  Between two stages stands the page of the route: it says what was made, and what comes. */
export function goOn(p: Place) {
  if (reads(p.at) && !isDone(p.at)) finish(p.at);
  const next = after(p);
  return next?.stage === p.stage ? openStep(next) : openRoute(p.route);
}

/** Whatever step stands in front, however it got there, is where somebody is on this route, and at which station of the map. */
export function listen() {
  $effect.root(() => {
    const place = $derived(here.place);
    $effect(() => {
      const p = place;
      if (p) queueMicrotask(() => markAll({ [openedOn(p)]: { opened: true }, [p.at.topic]: { opened: true } }));
    });
  });
}

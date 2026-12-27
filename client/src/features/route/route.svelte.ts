// A route, and where the reader is on it. Nothing of its own is kept: what is done says where to go on. A course is a route as well.
import type { LinkKind } from "../../../../shared/course";
import { finished, made } from "../../../../shared/progress";
import type { Book, Place as Spot } from "../../../../shared/pdf";
import type { Route, RouteLink, RouteStep, Source, Workspace } from "../../../../shared/types";
import { addressOf, clipOf, clipUrl, filmOf, type Look } from "../../../../shared/web";
import { api } from "../../core/api";
import { mark, markAll, progress, roadmap } from "../../core/atlas.svelte";
import { desk, identify, nameOf } from "../../core/desk.svelte";
import { sourceViews } from "../../core/registry";
import { fail, passed } from "../../core/toast.svelte";
import { openSpace, openThing, same, type Thing } from "../topic/topic";

/** A step where it stands: which stage of which route it is in, and the how manieth there. */
export type Place = { route: Route; stage: number; step: number; at: RouteStep };
/** What a link leads to, as a tab knows it. */
const target = (s: { url?: string; ref?: string; kind?: string }) => (s.ref ? `${s.kind}:${s.ref}` : addressOf(s.url!));
const all = $derived(
  new Map(
    [...roadmap.routes, ...roadmap.courses].map((route) => {
      const places = route.stages.flatMap((g, stage) => g.steps.map((at, step): Place => ({ route, stage, step, at })));
      /** On a route of one's own: the steps in which a page, a video or a lesson is linked. */
      const at = new Map<string, { place: Place; link: RouteLink }[]>();
      for (const place of places)
        for (const link of place.at.links ?? []) {
          const to = target({ ...link, kind: link.as });
          at.set(to, [...(at.get(to) ?? []), { place, link }]);
        }
      return [route.id, { route, places, at }];
    }),
  ),
);
export const routeOf = (id?: string) => (id ? all.get(id)?.route : undefined);
export const placesOf = (r: Route) => all.get(r.id)?.places ?? [];

/** What is read or watched is done when the reader says so. What is built or solved is done when it works, or when they say so. */
const reads = (s: RouteStep) => s.kind === "lesson" || s.kind === "link";
export const isSeen = ({ as, key }: RouteLink) =>
  (as === "exercise" || as === "problem" ? made : finished)(progress.marks[key]);
/** What there is to go through in a step of one's own. Whoever has watched the video has seen the slides, and what was written along. The
 *  recording is the lecture itself, and with it its page is done as well. */
const needed = (links: RouteLink[]) => {
  const has = (kind: LinkKind) => links.some((l) => l.kind === kind);
  const along = has("recording") ? ["page", ...beside] : has("video") ? beside : [];
  return links.filter((l) => !along.includes(l.kind));
};
const beside = ["slides", "notes", "code", "solutions"];
export const isDone = (s: RouteStep) => {
  const m = progress.marks;
  if (s.links) return finished(m[s.key]) || (s.links.length > 0 && needed(s.links).every(isSeen));
  return reads(s) ? finished(m[s.key]) || finished(m[s.ref]) : made(m[s.ref]);
};
export const isThrough = (r: Route, stage: number) =>
  r.stages[stage].steps.length > 0 && r.stages[stage].steps.every(isDone);
export const doneOn = (r: Route) => placesOf(r).filter((p) => isDone(p.at)).length;
export const verb = (s: RouteStep) =>
  s.links
    ? /^(assignment|lab|project)$/.test(s.what ?? "")
      ? "Do"
      : /^(video|recording)$/.test(s.links[0]?.kind ?? "")
        ? "Watch"
        : s.links.length
          ? "Read"
          : "Do"
    : { lesson: "Read", exercise: "Build", problem: "Solve", link: /youtu/.test(s.url ?? "") ? "Watch" : "Read" }[
        s.kind
      ];
/** Of a step of one's own, what is opened next. */
export const nextLink = (s: RouteStep) => (s.links && needed(s.links).find((l) => !isSeen(l))) ?? s.links?.[0];
export function finish(s: RouteStep, done = true) {
  if (done) return mark(s.key, { [reads(s) ? "read" : "done"]: true });
  // A stretch is done also when the whole lesson is, so both are taken back.
  const not = { read: false, done: false, passed: false };
  if (s.links) {
    const links = needed(s.links).every(isSeen) ? needed(s.links) : [];
    return markAll(Object.fromEntries([s.key, ...links.map((l) => l.key)].map((key) => [key, not])));
  }
  markAll({ [s.key]: not, ...(finished(progress.marks[s.ref]) ? { [s.ref]: not } : {}) });
}

/** A route has marks of its own for where somebody was on it: the same lesson may have been open elsewhere. In a course that is the
 *  same: whoever has read on at a station goes on from there. */
const openedOn = (p: Place) => (p.route.course ? p.at.ref : `route/${p.route.id}@${p.at.key}`);
export const openedAt = (p: Place) => progress.marks[openedOn(p)]?.opened ?? 0;
/** When somebody was last on it, or 0. */
export const lastOn = (r: Route) => placesOf(r).reduce((n, p) => Math.max(n, openedAt(p)), 0);
/** The step to go on with: the one that was opened last, or the first after it that is not done. Null when nothing is left. */
export function current(r: Route): Place | null {
  const l = placesOf(r);
  if (!l.length) return null;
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
type Tab = Pick<Source, "kind" | "ref" | "url" | "step" | "at">;
/** Where somebody is in a book: on their way to a place, or where they last stood. What is a little below the top edge is being read. */
export function reading(s: Tab | null): { page: number; y: number } | undefined {
  if (s?.kind !== "pdf" || !s.at) return;
  const [page, y] = s.at.page !== undefined ? [s.at.page, s.at.y ?? 0] : (s.at.spot ?? []);
  return page ? { page, y: y + 0.12 } : undefined;
}
/** Later in the book, or at the same place. */
export const reached = (a: Spot, b: Spot) => a.page > b.page || (a.page === b.page && (a.y ?? 0) >= (b.y ?? 0));
/** Of the stretches of one book, the one that is being read. */
function stretch<T extends { link: RouteLink }>(hits: T[], s: Tab): T | undefined {
  const now = reading(s);
  if (!now) return;
  const begun = hits.filter((x) => x.link.at && reached(now, x.link.at));
  return begun.reduce<T | undefined>((a, b) => (a && reached(a.link.at!, b.link.at!) ? a : b), undefined);
}
/** On a route of one's own: the step and the link that this tab is. Where many steps are on one site, only the address tells, and
 *  whoever reads on from a page is still at the step that they opened it for. */
function linkIn(r: Route, s: Tab) {
  const { at, places } = all.get(r.id) ?? {};
  if (!at || !places) return;
  const hits = (s.ref && at.get(target(s))) || (s.url && at.get(target({ url: s.url }))) || [];
  const place = places.find((p) => p.at.key === s.step?.key);
  return (
    stretch(hits, s) ??
    hits.find((x) => x.place === place) ??
    hits[0] ??
    (place && { place, link: place.at.links?.find((l) => l.key === s.step!.link) })
  );
}
/** The step that this source is, on this route. A page of the web stays the step while one reads on in its site. */
export const placeOf = (r: Route | undefined, s: Tab | null) =>
  r?.own
    ? s && linkIn(r, s)?.place
    : r &&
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
  /** On a route of one's own, which of the links of the step is in front. */
  get link() {
    const r = this.route;
    return r?.own && desk.source ? linkIn(r, desk.source)?.link : undefined;
  },
};

const pageOf = (r: Route): Thing => ({ kind: "route", ref: r.id, title: r.title });
const space = (r: Route) => ({ name: r.title, route: r.id, path: r.path, front: pageOf(r) });
/** Something that belongs to it and is no step, in its workspace. */
export const openIt = (r: Route, what: Thing) => openSpace(space(r), what);
/** Its workspace, with its page in front. The page of a course comes to where one is. */
export const openRoute = (r: Route) => (r.course && desk.ws ? openThing(pageOf(r)) : openSpace(space(r), pageOf(r)));
/** `home`: in the workspace of its route, whatever is open. */
export async function openStep(p: Place, link = nextLink(p.at), home = false) {
  const { route, at } = p;
  passed();
  try {
    if (at.links) return await openOwn(p, link);
    const thing: Thing =
      at.kind === "link"
        ? ({ ...((await identify(at.url!)) ?? { kind: "site", url: at.url }), title: at.title, by: at.by } as Thing)
        : { kind: at.kind, ref: at.ref, title: at.title, ...(at.no ? { by: `Lesson ${at.no}` } : {}) };
    // The page of a course can be open beside anything. Whoever is at work there reads the lesson there.
    if (route.course && desk.ws && desk.ws.route !== route.id && !home) return openThing(thing);
    // The first time it opens where the stretch begins, and later where the reader left it.
    const begin = at.from ? { a: at.from, n: 0, f: 0, flash: true } : undefined;
    const known = (w: Workspace) => w.sources.some((s) => same(s, thing)) || !!w.left?.[nameOf(thing)];
    await openSpace(space(route), (w) => (begin && !known(w) ? { ...thing, at: begin } : thing));
  } catch (e) {
    fail(e);
  }
}
/** Many courses have a page for each of their lectures, and the film stands on it. It is opened itself, in the desk's own player. */
async function filmOn(l?: RouteLink) {
  if (l?.kind !== "video" || !l.url || clipOf(l.url)) return null;
  const page = await api.get<Look>("/web/look?url=" + encodeURIComponent(l.url)).catch(() => null);
  const film = filmOf(page?.films ?? []);
  return film ? identify(film) : null;
}
/** Something of a step of one's own. What is only announced has no link yet, and leads to the page of the course. */
async function openOwn({ route, at }: Place, l?: RouteLink) {
  const url = l ? l.url : at.url;
  if (!l?.ref && !url) return openRoute(route);
  const what = l?.ref
    ? { kind: l.as!, ref: l.ref }
    : ((await filmOn(l)) ?? (await identify(url!)) ?? { kind: "site" as const, url });
  const thing: Thing = { ...what, title: l?.title || at.title, step: { key: at.key, link: l?.key ?? "" } };
  if (l?.at && l.ref) return openStretch(route, thing, l);
  // What is no tab but goes among the files is all that there is to open of it.
  if (sourceViews.get(thing.kind)?.take) markAll({ [`route/${route.id}@${at.key}`]: { opened: true } });
  await openSpace(space(route), thing);
}
/** A section of a book opens where it begins, and one that was begun where the reader left it. The tab is called like the book. */
async function openStretch(route: Route, thing: Thing, { at, to, ref }: RouteLink) {
  const book = await api.get<Book>("/library/" + ref);
  const within = (w: Workspace) => {
    const now = reading(w.sources.find((s) => s.kind === "pdf" && s.ref === ref) ?? null);
    return !!now && reached(now, at!) && !(to && reached(now, to));
  };
  const it = { ...thing, title: book.title, by: book.by };
  await openSpace(space(route), (w) => (within(w) ? it : { ...it, at: { page: at!.page, y: at!.y } }));
}
/** On to the next step. What was read is done with that. What is to be built or solved stays as it is, for its tests say when it is done.
 *  Between two stages stands the page of the route: it says what was made, and what comes. */
export function goOn(p: Place) {
  if (reads(p.at) && !isDone(p.at)) finish(p.at);
  const next = after(p);
  return next && (p.route.own || p.route.course || next.stage === p.stage) ? openStep(next) : openRoute(p.route);
}

/** Whatever step stands in front, however it got there, is where somebody is on this route, and at which station of the map. */
export function listen() {
  $effect.root(() => {
    const place = $derived(here.place);
    $effect(() => {
      const p = place;
      if (p)
        queueMicrotask(() =>
          markAll({ [openedOn(p)]: { opened: true }, ...(p.at.topic ? { [p.at.topic]: { opened: true } } : {}) }),
        );
    });
  });
}

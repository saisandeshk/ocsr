// A route of one's own as a file, ~/ocsr/routes/<id>.json: one can read it, change it by hand and take it elsewhere. What comes from
// there, or from a window, is looked through once, here. What cannot be used is left out, and nothing else.
import { inOrder, kindOf, kinds, plain, summary, tokenOf, type Course, type What } from "../../../shared/course.ts";
import type { Route, RouteDraft, RouteLink, SourceKind } from "../../../shared/types.ts";
import { pair } from "../../../shared/recordings.ts";
import { addressOf, clipOf, clipUrl, type VideoFacts } from "../../../shared/web.ts";
import { Fail } from "../../http.ts";
import { named } from "../content/routes.ts";

export type KeptStep = {
  /** What its progress is kept under. It stays when its links change. */ key: string;
  title: string;
  /** What the page calls it, where the reader has given it another name. */ as?: string;
  no?: string;
  what?: What;
  links: RouteLink[];
};
export type KeptStage = { title: string; as?: string; steps: KeptStep[] };
export type Kept = Required<Pick<RouteDraft, "title" | "left" | "without" | "lists">> & {
  /** The page it was made from. */ url?: string;
  /** The line of the map whose color it has. */ path?: string;
  term?: string;
  made: number;
  changed: number;
  stages: KeptStage[];
};

const whats: What[] = [
  "lecture",
  "lesson",
  "chapter",
  "section",
  "video",
  "tutorial",
  "week",
  "module",
  "unit",
  "lab",
  "assignment",
  "project",
  "exam",
];
const own: SourceKind[] = ["lesson", "exercise", "problem", "pdf", "topic", "notebook"];
const line = (v: unknown, max = 300) =>
  typeof v === "string" || typeof v === "number" ? String(v).replace(/\s+/g, " ").trim().slice(0, max).trim() : "";
const list = (v: unknown, max: number): any[] => (Array.isArray(v) ? v.slice(0, max) : []);
/** The one address of a playlist. */
export const listAt = (v: unknown) => {
  const id = typeof v === "string" ? clipOf(v)?.list : undefined;
  return id && clipUrl({ on: "youtube", id: "", list: id });
};
const time = (v: unknown) => (Number.isFinite(v) ? (v as number) : 0);

function link(o: any): RouteLink[] {
  const title = line(o?.title);
  const seconds = o?.seconds > 0 && Number.isFinite(o.seconds) ? { seconds: Math.round(o.seconds) } : {};
  const u = typeof o?.url === "string" && o.url.length < 4000 ? URL.parse(o.url) : null;
  if (u && /^https?:$/.test(u.protocol)) {
    const kind = kinds.includes(o.kind) ? o.kind : (kindOf(u.href, title) ?? "page");
    return [{ key: named(addressOf(u.href)), kind, title, url: u.href, ...seconds }];
  }
  const ref = line(o?.ref, 200);
  if (!own.includes(o?.as) || !/^[a-z0-9][\w.+@:-]*(\/[\w.+@:-]+)*$/i.test(ref)) return [];
  const at = o.as === "pdf" ? spot(o.at) : undefined;
  const to = at && spot(o.to);
  // Each stretch of a book has a mark of its own.
  const key = at ? `${ref}@${at.page}.${Math.round(at.y * 1000)}` : ref;
  const kind = kinds.includes(o.kind) ? o.kind : "page";
  return [{ key, kind, title, as: o.as, ref, ...(at ? { at } : {}), ...(to ? { to } : {}), ...seconds }];
}
/** A place in a book. */
function spot(o: any) {
  if (!Number.isInteger(o?.page) || o.page < 1) return;
  return { page: o.page as number, y: Number.isFinite(o.y) ? Math.max(0, Math.min(1, o.y)) : 0 };
}
const nameOf = (l?: RouteLink) => l?.title || (l?.url ? new URL(l.url).hostname.replace(/^www\./, "") : "");

/** Everything in it is what it says. `id` names what has no address, `old` is what stood there before. */
export function clean(o: any, id: string, old?: Kept): Kept {
  if (!o || typeof o !== "object" || !Array.isArray(o.stages)) throw new Fail(400, "That is not a route.");
  const before = new Map(old?.stages.flatMap((g) => g.steps.map((s) => [s.key, s])));
  const keys = new Set<string>();
  const only = (key: string) => {
    let k = key;
    for (let n = 2; keys.has(k); n++) k = `${key}-${n}`;
    keys.add(k);
    return k;
  };
  const step = (s: any): KeptStep[] => {
    const seen = new Set<string>();
    const links = list(s?.links, 200)
      .flatMap(link)
      .filter((l) => !seen.has(l.key) && seen.add(l.key));
    const title = line(s?.title) || nameOf(links[0]);
    if (!title) return [];
    const what = whats.find((w) => w === s.what);
    const was = before.get(s.key);
    const as = line(s.as) || was?.as || (was && was.title !== title && old?.url ? was.title : "");
    const key = /^(link|own)\/[\w.+@:-]+(\/[\w.+@:-]+)*$/.test(s.key ?? "") && s.key.length < 160 ? s.key : "";
    return [
      {
        key: only(key || (links[0] ? links[0].key + "@all" : `own/${id}/${slug(title)}`)),
        title,
        ...(as && as !== title ? { as } : {}),
        ...(line(s.no, 12) ? { no: line(s.no, 12) } : {}),
        ...(what ? { what } : {}),
        links: inOrder(links, what),
      },
    ];
  };
  const names = new Map(old?.stages.map((g) => [g.steps[0]?.key, g]));
  return {
    title: line(o.title) || "Untitled",
    ...(URL.canParse(o.url) && /^https?:/.test(o.url) ? { url: String(o.url) } : {}),
    ...(line(o.path, 40) ? { path: line(o.path, 40) } : {}),
    made: time(old?.made) || time(o.made) || Date.now(),
    changed: time(o.changed) || Date.now(),
    left: [...new Set(list(o.left, 5000).flatMap((x) => line(x, 4000) || []))],
    without: kinds.filter((k) => list(o.without, 20).includes(k)),
    lists: [...new Set([...(old?.lists ?? []), ...list(o.lists, 20).flatMap((x) => listAt(x) ?? [])])],
    ...(line(o.term, 40) || old?.term ? { term: line(o.term, 40) || old?.term } : {}),
    stages: list(o.stages, 500).map((g): KeptStage => {
      const steps = list(g?.steps, 3000).flatMap(step);
      const title = line(g?.title) || "Untitled";
      const was = names.get(steps[0]?.key);
      const as = line(g?.as) || was?.as || (was && old?.url ? was.title : "");
      return { title, ...(as && as !== title ? { as } : {}), steps };
    }),
  };
}
export const slug = (s: string) =>
  s
    .normalize("NFKD")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 60)
    .replace(/-+$/, "") || "route";

/** As the rest of the desk knows routes. */
export const asRoute = (id: string, k: Kept): Route => ({
  id,
  title: k.title,
  text: summary(k.stages),
  gives: "",
  path: k.path ?? "core",
  own: { ...(k.url ? { url: k.url } : {}), changed: k.changed, without: k.without },
  then: [],
  stages: k.stages.map((g) => ({
    title: g.title,
    text: "",
    gives: "",
    steps: g.steps.map(({ key, title, no, what, links }) => ({
      kind: "link",
      ref: key,
      key,
      // Where nothing is linked yet, the page of the course is where it will be.
      ...(links[0]?.url || k.url ? { url: links[0]?.url ?? k.url } : {}),
      title,
      ...(no ? { no } : {}),
      ...(what ? { what } : {}),
      links,
      topic: "",
      do: "",
    })),
  })),
});

/** What the page has now is put to what the reader has: new lectures where they belong, new links to those that are there. Nothing
 *  goes away, nothing that they have named or moved changes, and what they have left out stays out. `tapes`: the playlists that they have
 *  added themselves, which may have more by now. */
export function renewed(kept: Kept, course: Course, id: string, tapes: VideoFacts[] = []) {
  const next = structuredClone(kept);
  const left = new Set(next.left);
  type At = { stage: KeptStage; step: KeptStep };
  const all = next.stages.flatMap((stage) => stage.steps.map((step): At => ({ stage, step })));
  const at = new Map<string, At>();
  for (const x of all) for (const l of x.step.links) if (l.url) at.set(addressOf(l.url), x);
  const used = new Set<KeptStep>();
  const called = Map.groupBy(all, (x) => plain(x.step.as ?? x.step.title));
  const more = { steps: [] as string[], links: 0 };
  let stage: KeptStage | undefined;
  for (const g of course.stages) {
    let before: At | undefined;
    for (const s of g.steps) {
      const links = s.links.filter((l) => !left.has(addressOf(l.url)) && !next.without.includes(l.kind));
      const had =
        s.links.map((l) => at.get(addressOf(l.url))).find((x) => x && !used.has(x.step)) ??
        called.get(plain(s.title))?.find((x) => !used.has(x.step)) ??
        // One that was only announced: the number is all that is known of it.
        all.find(
          (x) => !!s.no && x.step.no === s.no && x.step.what === s.what && !x.step.links.length && !used.has(x.step),
        );
      const fresh = links.filter((l) => !at.has(addressOf(l.url))).flatMap(link);
      if (had) {
        used.add(had.step);
        if (had.step.as === undefined) had.step.title = s.title;
        else had.step.as = s.title;
        had.step.links = inOrder([...had.step.links, ...fresh], had.step.what);
        more.links += fresh.length;
        for (const l of fresh) at.set(addressOf(l.url!), had);
        before = had;
        stage = had.stage;
        continue;
      }
      if (left.has(tokenOf(s.title)) || (s.links.length && !fresh.length)) continue;
      const step: KeptStep = { ...s, key: "", links: fresh };
      stage = before?.stage ?? next.stages.find((x) => plain(x.as ?? x.title) === plain(g.title));
      if (!stage) {
        stage = { title: g.title, steps: [] };
        next.stages.push(stage);
      }
      stage.steps.splice(before ? stage.steps.indexOf(before.step) + 1 : stage.steps.length, 0, step);
      before = { stage, step };
      for (const l of fresh) at.set(addressOf(l.url!), before);
      used.add(step);
      more.steps.push(s.title);
    }
  }
  next.lists.push(...(course.lists ?? []));
  next.term = course.term ?? next.term;
  for (const facts of tapes)
    for (const { step, links } of pair(
      next.stages.flatMap((g) => g.steps),
      facts,
      next,
    ).found) {
      const fresh = links.filter((l) => !left.has(addressOf(l.url)) && !next.without.includes(l.kind)).flatMap(link);
      step.links = inOrder([...step.links, ...fresh], step.what);
      more.links += fresh.length;
    }
  // It goes through the same hands as everything else, and that gives the new steps their keys.
  return { kept: { ...clean(next, id), changed: Date.now() }, more };
}

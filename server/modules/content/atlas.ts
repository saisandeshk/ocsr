// The roadmap and everything that teaches it, joined by content/links.yaml into one graph.
import { parse as yaml } from "yaml";
import type { Atlas, Part, ProblemSet, Project, Resource, Topic, Unit } from "../../../shared/types.ts";
import type { Course } from "./courses.ts";
import type { Oser } from "./exercise.ts";
import { inline, parse } from "./markdown.ts";
import type { TrenTorch } from "./problem.ts";
import { Show } from "./show.ts";
import type { Tree } from "./sources.ts";

type Pick = string | Record<string, string[] | { not: string[] }>;
export type Links = {
  moved: Record<string, { to: string; say?: string }>;
  builds: Record<string, { title: string; use: string }>;
  topics: Record<
    string,
    {
      lessons?: Record<string, (number | string)[]>;
      projects?: string[];
      problems?: Pick[];
      tests?: Pick[];
      builds?: string[];
    }
  >;
};
type Node = { id: string; title: string; scope: string; paths: string[]; hard?: string[]; soft?: string[] };
export type Library = {
  roadmap: Tree | null;
  courses: Map<string, Course>;
  oser: Oser | null;
  own: Oser | null;
  trentorch: TrenTorch | null;
  units: Record<string, UnitAt[]>;
};
type Units = { units: Record<string, UnitAt[]> };
export type UnitAt = {
  id: string;
  title: string;
  why: string;
  reproduce: string;
  traps: string[];
  selfTest: { q: string; a: string }[];
};

const bare = (dir: string) =>
  dir
    .split("/")
    .map((p) => p.replace(/^\d+-/, ""))
    .join("/");
type Rule = string[] | { not: string[] } | null;
const each = (picks: Pick[] = []): [string, Rule][] =>
  picks.flatMap((p): [string, Rule][] => (typeof p === "string" ? [[p, null]] : Object.entries(p)));
const wanted = (rule: Rule, id: string) => !rule || (Array.isArray(rule) ? rule.includes(id) : !rule.not.includes(id));

export function readUnits(tree: Tree): Record<string, UnitAt[]> {
  const files = tree
    .list("content/units/")
    .filter((f) => f.endsWith(".json") && !/\.project\.json$|_route\.json$/.test(f));
  const out: Record<string, UnitAt[]> = {};
  for (const [f, text] of tree.many(files))
    out[f.slice("content/units/".length, -5)] = (JSON.parse(text).units as any[]).map(
      ({ id, title, why, reproduce, traps, selfTest }) => ({
        id,
        title,
        why,
        reproduce,
        traps: traps ?? [],
        selfTest: selfTest ?? [],
      }),
    );
  return out;
}

/** `missing` lists every name in the links that no longer exists. A source that is absent as a whole is not a mistake. */
export function compile(
  lib: Library,
  links: Links,
): { atlas: Atlas; topicsOf: Record<string, string[]>; missing: string[] } {
  const missing: string[] = [];
  const still = new Set(Object.keys(links.moved));
  const now = (url: string) => (still.delete(url), links.moved[url]?.to ?? url);
  const topicsOf: Record<string, string[]> = {};
  const claim = (ref: string, topic: string) => {
    const l = (topicsOf[ref] ??= []);
    if (!l.includes(topic)) l.push(topic);
  };
  if (!lib.roadmap)
    return {
      atlas: { built: Date.now(), families: [], paths: [], topics: {}, routes: [], courses: [], practice: {} },
      topicsOf,
      missing,
    };
  const skeleton = yaml(lib.roadmap.read("research/skeleton.yaml")) as { paths: Record<string, string>; nodes: Node[] };
  const copy = yaml(lib.roadmap.read("site/content/paths.yaml")) as {
    families: { id: string; title: string; paths: string[] }[];
    paths: Record<string, { short: string; code: string; tagline: string; destination: string }>;
  };
  const nodes = new Map(skeleton.nodes.map((n) => [n.id, n]));
  const files = lib.roadmap.many(skeleton.nodes.map((n) => `research/nodes/${n.id}.yaml`));
  const topics: Record<string, Topic> = {};
  const lessons = new Map(
    [...lib.courses.values()].flatMap((c) =>
      c.parts.flatMap((p) => p.lessons.map((l) => [l.ref, { l, p, c }] as const)),
    ),
  );
  const opens = new Map<string, string[]>();
  for (const n of nodes.values()) for (const h of n.hard ?? []) opens.set(h, [...(opens.get(h) ?? []), n.id]);
  const sections = Object.entries(lib.trentorch?.sections ?? {}).map(([dir, s]) => ({ dir: bare(dir), ...s }));

  for (const n of nodes.values()) {
    const link = links.topics[n.id] ?? {};
    const info = yaml(files.get(`research/nodes/${n.id}.yaml`) ?? "{}") as { level?: string; resources?: any[] };
    const parts: Part[] = [];
    const projects: Project[] = [];
    const practice: ProblemSet[] = [];
    for (const [id, picks] of Object.entries(link.lessons ?? {})) {
      const course = lib.courses.get(id);
      if (!course) {
        if (lib.courses.size) missing.push(`${n.id}: course ${id}`);
        continue;
      }
      if (course.hidden) continue;
      const loose = new Map<string, Part>();
      for (const pick of picks) {
        const whole = typeof pick === "number" ? course.parts.find((p) => p.number === pick) : null;
        const one = typeof pick === "string" ? lessons.get(`${id}/${pick}`) : null;
        if (!whole && !one) {
          missing.push(`${n.id}: ${id}/${pick}`);
          continue;
        }
        const p = whole ?? one!.p;
        const make = (list: typeof p.lessons): Part => ({
          course: id,
          courseTitle: course.title,
          no: p.number,
          title: p.title,
          lessons: list.map((l) => ({ ref: l.ref, no: l.no, title: l.title })),
        });
        if (whole) {
          parts.push(make(p.lessons));
          claim(p.ref, n.id);
          for (const l of p.lessons) claim(l.ref, n.id);
        } else {
          const had = loose.get(p.ref);
          if (had) had.lessons.push(...make([one!.l]).lessons);
          else {
            const x = make([one!.l]);
            loose.set(p.ref, x);
            parts.push(x);
          }
          claim(one!.l.ref, n.id);
        }
      }
    }
    for (const id of link.projects ?? []) {
      const o = id.startsWith("desk/") ? lib.own : lib.oser;
      if (!o) continue;
      const ref = o === lib.own ? id : `oser/${id}`;
      const p = o.projects.find((x) => x.ref === ref);
      const one = o.refs[ref];
      const home = p ?? o.projects.find((x) => x.ref === one?.project);
      if (!home || (!p && !one)) {
        missing.push(`${n.id}: ${ref}`);
        continue;
      }
      const steps = (p ? p.steps : [one!.ref]).map((r) => {
        const s = o.refs[r];
        return { ref: r, title: s.title, ...(s.final ? { final: true } : {}) };
      });
      const same = projects.find((x) => x.ref === home.ref);
      if (same) same.steps.push(...steps.filter((s) => !same.steps.some((x) => x.ref === s.ref)));
      else projects.push({ ref: home.ref, title: home.title, steps });
      claim(home.ref, n.id);
      for (const s of steps) claim(s.ref, n.id);
    }
    for (const [dir, rule] of each(link.problems)) {
      if (!lib.trentorch) break;
      const here = sections.filter((s) => s.dir === dir || s.dir.startsWith(dir + "/"));
      if (!here.length) {
        missing.push(`${n.id}: problems ${dir}`);
        continue;
      }
      const names = Array.isArray(rule) ? rule : rule ? rule.not : [];
      const all = new Set(here.flatMap((s) => s.problems));
      for (const r of names.map((x) => `trentorch/${x}`))
        if (!all.has(r) && !lib.trentorch.problems[r]?.better) missing.push(`${n.id}: ${r}`);
      for (const s of here) {
        const list = s.problems
          .filter((r) => wanted(rule, r.slice(10)))
          .map((r) => ({ ref: r, title: lib.trentorch!.problems[r].title, level: lib.trentorch!.problems[r].level }));
        if (!list.length) continue;
        const same = practice.find((x) => x.ref === s.ref);
        if (same) same.problems.push(...list.filter((x) => !same.problems.some((y) => y.ref === x.ref)));
        else practice.push({ ref: s.ref, title: s.title, problems: list });
        for (const x of list) claim(x.ref, n.id);
      }
    }
    const resources: Resource[] = (info.resources ?? []).flatMap((r: any) => {
      const v = now(r.course?.public_videos_url);
      const one: Resource = {
        title: r.title,
        by: r.by || undefined,
        use:
          [r.use?.replace(/https?:\/\/[^\s;,)]+/g, now), links.moved[r.url]?.say].filter(Boolean).join(" ") ||
          undefined,
        role: r.role,
        type: r.kind || "page",
        free: r.access !== "paid",
        url: now(r.url),
      };
      return v && v !== r.url
        ? [
            one,
            {
              ...one,
              title: `Lectures: ${String(r.title).split(":")[0]}`,
              type: "video",
              free: true,
              url: v,
              use: undefined,
            },
          ]
        : [one];
    });
    for (const b of link.builds ?? []) {
      const x = links.builds[b];
      if (!x) {
        missing.push(`${n.id}: build ${b}`);
        continue;
      }
      resources.push({
        title: x.title,
        by: "implement-from-scratch",
        use: x.use,
        role: "build",
        type: "code",
        free: true,
        url: `https://github.com/implement-from-scratch/${b}`,
      });
    }
    let questions = 0;
    for (const u of unitsFor(lib, link.tests, (x) => missing.push(`${n.id}: ${x}`))) questions += u.selfTest.length;
    topics[n.id] = {
      id: n.id,
      title: n.title,
      scope: n.scope ?? "",
      level: info.level ?? "",
      paths: n.paths,
      needs: (n.hard ?? []).filter((x) => nodes.has(x)),
      helps: (n.soft ?? []).filter((x) => nodes.has(x)),
      opens: opens.get(n.id) ?? [],
      parts,
      projects,
      practice,
      resources,
      questions,
    };
  }
  for (const id of Object.keys(links.topics)) if (!nodes.has(id)) missing.push(`topic ${id}`);
  for (const url of still) missing.push(`the roadmap no longer has ${url}`);

  // A path's topics in the order they can be taken: each after everything on the path that it needs.
  const order = (ids: string[]) => {
    const at = new Map<string, number>();
    const level = (id: string): number => {
      if (!at.has(id)) {
        at.set(id, 0);
        at.set(id, Math.max(0, ...(nodes.get(id)!.hard ?? []).filter((h) => ids.includes(h)).map((h) => level(h) + 1)));
      }
      return at.get(id)!;
    };
    return [...ids].sort((a, b) => level(a) - level(b) || ids.indexOf(a) - ids.indexOf(b));
  };
  const paths = copy.families.flatMap((f) =>
    f.paths.map((id) => ({
      id,
      name: skeleton.paths[id],
      ...pick(copy.paths[id]),
      family: f.id,
      topics: order([...nodes.values()].filter((n) => n.paths.includes(id)).map((n) => n.id)),
    })),
  );
  return {
    atlas: {
      built: Date.now(),
      families: copy.families.map(({ id, title }) => ({ id, title })),
      paths,
      topics,
      routes: [],
      courses: [],
      practice: {},
    },
    topicsOf,
    missing,
  };
}
const pick = ({
  short,
  code,
  tagline,
  destination,
}: {
  short: string;
  code: string;
  tagline: string;
  destination: string;
}) => ({ short, code, tagline, destination });

function unitsFor(lib: Units, tests: Pick[] | undefined, lost: (what: string) => void): UnitAt[] {
  if (!Object.keys(lib.units).length) return [];
  return each(tests).flatMap(([section, rule]) => {
    const all = lib.units[section];
    if (!all) {
      lost(`self-tests ${section}`);
      return [];
    }
    for (const x of Array.isArray(rule) ? rule : rule ? rule.not : [])
      if (!all.some((u) => u.id === x)) lost(`self-test ${section}/${x}`);
    return all.filter((u) => wanted(rule, u.id));
  });
}
/** The self-tests of a topic, ready to show. */
export function topicUnits(lib: Units, links: Links, topic: string): Unit[] {
  const show = new Show({
    link: (href) =>
      /^https?:/.test(href) ? { kind: "web", url: href } : { kind: "dead", why: "This page does not exist." },
  });
  const line = (t: string) => show.line(inline(tex(t)));
  const block = (t: string) => show.blocks(parse(tex(t)));
  return unitsFor(lib, links.topics[topic]?.tests, () => {}).map((u) => ({
    id: u.id,
    title: u.title.replace(/`/g, ""),
    why: line(u.why),
    questions: u.selfTest.map((s, i) => ({ id: `atlas/${u.id}#${i + 1}`, q: block(s.q), a: block(s.a) })),
    reproduce: block(u.reproduce),
    traps: u.traps.map(line),
  }));
}
/** The Atlas writes formulas as \( … \) and \[ … \]. */
const tex = (t = "") =>
  t
    .replace(/\\\((.+?)\\\)/gs, (_, x) => `$${x.trim()}$`)
    .replace(/\\\[(.+?)\\\]/gs, (_, x) => `\n$$\n${x.trim()}\n$$\n`);

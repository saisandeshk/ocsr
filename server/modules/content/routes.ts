// The routes in content/routes: ways through the map that were put together by hand. A file names things by their refs alone; what
// they are called comes from the material. A step whose material is not on this desk is left out, and so is a stage without steps.
import { createHash } from "node:crypto";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { parse as yaml } from "yaml";
import type { Atlas, Route, RouteStage, RouteStep } from "../../../shared/types.ts";
import { root } from "../../config.ts";

/** As it stands in the files. A step has a `ref`, or a `url` with a `title`. */
export type Written = Omit<Route, "id" | "stages" | "then"> & {
  then?: string[];
  stages: (Omit<RouteStage, "steps"> & { steps: WrittenStep[] })[];
};
export type WrittenStep = Pick<RouteStep, "from" | "until" | "url" | "by" | "topic" | "do"> & {
  ref?: string;
  title?: string;
};

const dir = join(root, "content/routes");
const BUILDS = /^(oser|desk|trentorch)\//;
/** Every route file. They are offered in the order of their names: "02-train.yaml" is the route "train". */
export const routeFiles = () =>
  (existsSync(dir) ? readdirSync(dir) : [])
    .filter((f) => f.endsWith(".yaml"))
    .sort()
    .map((f) => join(dir, f));
export const routeId = (file: string) => file.replace(/^.*\/(?:\d+-)?|\.yaml$/g, "");
/** An address as a name that progress can be kept under. */
export function named(url: string) {
  const name = url
    .replace(/^https?:\/\/(www\.)?/, "")
    .replace(/[^\w.-]+/g, "-")
    .replace(/^-|-$/g, "");
  return (
    "link/" +
    (name.length < 200 ? name : name.slice(0, 180) + "-" + createHash("sha1").update(url).digest("hex").slice(0, 10))
  );
}

export function readRoutes(atlas: Atlas): { routes: Route[]; missing: string[] } {
  const missing: string[] = [];
  // Without the map nothing can be said about what is missing.
  if (!Object.keys(atlas.topics).length) return { routes: [], missing };
  type What = Pick<RouteStep, "kind" | "title" | "no">;
  const kinds = new Map<string, What & { at: Set<string> }>();
  const add = (topic: string, ref: string, what: What) => {
    const had = kinds.get(ref);
    if (had) had.at.add(topic);
    else kinds.set(ref, { ...what, at: new Set([topic]) });
  };
  for (const t of Object.values(atlas.topics)) {
    for (const p of t.parts) for (const l of p.lessons) add(t.id, l.ref, { kind: "lesson", title: l.title, no: l.no });
    for (const p of t.projects) for (const s of p.steps) add(t.id, s.ref, { kind: "exercise", title: s.title });
    for (const s of t.practice) for (const x of s.problems) add(t.id, x.ref, { kind: "problem", title: x.title });
  }
  const files = routeFiles();
  const ids = new Set(files.map(routeId));
  const routes = files.flatMap((f): Route[] => {
    try {
      return [read(f)];
    } catch (e: any) {
      console.error(`${f} could not be read:`, e);
      missing.push(`route ${routeId(f)}: ${e.message}`);
      return [];
    }
  });
  function read(f: string): Route {
    const id = routeId(f);
    const lost = (what: string) => (missing.push(`route ${id}: ${what}`), []);
    const w = yaml(readFileSync(f, "utf8")) as Written;
    const step = (s: WrittenStep): RouteStep[] => {
      if (!atlas.topics[s.topic]) return lost(`station ${s.topic}`);
      for (const [, id] of s.do.matchAll(/\]\(#([\w-]+)\)/g)) if (!atlas.topics[id]) lost(`station ${id}`);
      const { topic, from, until } = s;
      const rest = { topic, do: s.do };
      if (s.url) {
        const ref = named(s.url);
        return [{ kind: "link", ref, key: ref, url: s.url, title: s.title ?? s.url, by: s.by, ...rest }];
      }
      const ref = s.ref ?? "";
      const what = kinds.get(ref);
      if (!what) return lost(ref || `a step without ref or url at ${topic}`);
      if (!what.at.has(topic)) lost(`${ref} is not at ${topic}`);
      // A stretch counts on every route that takes one of this lesson, and still does when somebody moves its ends.
      const key = from || until ? ref + "@part" : ref;
      return [{ kind: what.kind, ref, key, title: what.title, no: what.no, from, until, ...rest }];
    };
    for (const to of [...(w.then ?? []), ...w.stages.flatMap((g) => g.onto ?? [])])
      if (!ids.has(to)) lost(`route ${to}`);
    if (!atlas.paths.some((p) => p.id === w.path)) lost(`line ${w.path}`);
    return {
      id,
      title: w.title,
      asked: w.asked,
      text: w.text,
      gives: w.gives,
      path: w.path,
      stages: w.stages.flatMap((g) => {
        const steps = g.steps.flatMap(step);
        // What it gives is made in it. Without that, there is nothing to promise.
        const lost = g.steps.some((s) => BUILDS.test(s.ref ?? "")) && !steps.some((s) => BUILDS.test(s.ref));
        return steps.length && !lost ? [{ ...g, steps }] : [];
      }),
      then: w.then ?? [],
    };
  }
  // One that has lost most of its steps leads nowhere.
  return { routes: routes.filter((r) => r.stages.length > 1), missing };
}

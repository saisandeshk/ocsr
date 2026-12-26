// Routes of one's own. A course on the web is read and becomes one, or one puts it together from what is open.
//   GET    /api/routes             all of them, and the files that could not be read
//   POST   /api/routes             keeps a new one
//   POST   /api/routes/read        { url, html? } or { book }: the course on that page or in that book, before it is kept
//   PUT    /api/routes/:id         as the reader has changed it. `changed` says which state they started from
//   POST   /api/routes/:id/add     { link, title }: one more step at its end
//   POST   /api/routes/:id/again   { html? }: reads its page anew, and adds what is new
//   POST   /api/routes/:id/recordings  { url }: which videos of a playlist are which of its steps. Nothing is kept yet
//   DELETE /api/routes/:id         puts it into the trash. Its workspace stays
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { Worker } from "node:worker_threads";
import { bookOf } from "../../../shared/chapters.ts";
import { playlist, type Course } from "../../../shared/course.ts";
import type { Outline } from "../../../shared/outline.ts";
import { pair, termOf } from "../../../shared/recordings.ts";
import type { Atlas, Route, RouteDraft, Workspace } from "../../../shared/types.ts";
import { addressOf, type VideoFacts } from "../../../shared/web.ts";
import type { App } from "../../app.ts";
import { home } from "../../config.ts";
import { Fail } from "../../http.ts";
import type { Content } from "../content/index.ts";
import type { Library } from "../library.ts";
import { routeFiles, routeId } from "../content/routes.ts";
import { get, tagsOf, text } from "../web.ts";
import type { Workspaces } from "../workspaces.ts";
import { asRoute, clean, listAt, renewed, slug, type Kept } from "./kept.ts";
import { lineOf } from "./line.ts";
import type { Found, Page } from "./look.ts";
import { noteOn, recorded, type Playlists } from "./recordings.ts";

const dir = join(home, "routes");
const file = (id: string) => join(dir, id + ".json");
const big = 8 << 20;

export class Courses {
  /** Counts every change, for whoever keeps something that was made from them. */
  stamp = 0;
  read(id: string): Kept {
    if (!/^[a-z0-9][a-z0-9-]*$/.test(id) || !existsSync(file(id))) throw new Fail(404, "This route is no longer here.");
    return clean(JSON.parse(readFileSync(file(id), "utf8")), id);
  }
  /** The newest first. One file that somebody has damaged harms no other. */
  all() {
    const routes: { route: Route; made: number }[] = [];
    const broken: { file: string; why: string }[] = [];
    for (const f of existsSync(dir) ? readdirSync(dir) : []) {
      const id = /^([a-z0-9][a-z0-9-]*)\.json$/.exec(f)?.[1];
      if (!id) continue;
      try {
        const k = this.read(id);
        routes.push({ route: asRoute(id, k), made: k.made });
      } catch (e: any) {
        broken.push({ file: "routes/" + f, why: e.message });
      }
    }
    return { routes: routes.sort((a, b) => b.made - a.made).map((r) => r.route), broken };
  }
  keep(id: string, k: Kept): Route {
    mkdirSync(dir, { recursive: true });
    writeFileSync(file(id) + ".new", JSON.stringify(k, null, 1) + "\n");
    renameSync(file(id) + ".new", file(id));
    this.stamp++;
    return asRoute(id, k);
  }
}

/** The course in these pages. A long page takes a second to read, and somebody can write one that would never end: so it is done in a
 *  thread of its own, and not for ever. */
const look = (pages: Page[]) =>
  new Promise<Found>((done, fail) => {
    const w = new Worker(new URL("./look.ts", import.meta.url), {
      workerData: pages,
      resourceLimits: { maxOldGenerationSizeMb: 1024 },
    });
    const end = (f: () => void) => {
      clearTimeout(late);
      void w.terminate();
      f();
    };
    const no = () => end(() => fail(new Fail(502, "This page is too long, or too tangled, to find a course in it.")));
    const late = setTimeout(no, 10_000);
    w.on("message", (m: Found) => end(() => done(m)));
    w.on("error", (e) => (console.error("A page could not be read:", e), no()));
  });
/** A page, and the others on which its course goes on: what is in them together, and each as it was read. */
async function pages(url: string, html?: string): Promise<{ course: Course; read: Outline[] }> {
  const page = async (at: string, sent = 0): Promise<Page> => {
    const r = await get(at, { limit: 4 << 20, ms: 9000, want: /html|^$/ });
    if (r.status >= 400)
      throw new Fail(502, `${new URL(at).hostname} does not have this page, or shows it only to those who sign in.`);
    const html = text(r);
    // The address of a course often only sends on to this term's.
    const to = tagsOf(html, "meta").find((a) => /^refresh$/i.test(a["http-equiv"] ?? ""))?.content;
    const on = /^\s*[0-5]\s*;\s*url=([^"'>\s]+)/i.exec(to ?? "")?.[1];
    return on && sent < 3 ? page(new URL(on, r.url).href, sent + 1) : { url: r.url, html };
  };
  const first = html ? { url, html } : await page(url);
  const { course: alone, more, read } = await look([first]);
  const only = { course: { ...alone, url }, read };
  if (!more.length) return only;
  const others = await Promise.all(more.map((at) => page(at).catch(() => null))); // one that does not come is only less
  const whole = await look([first, ...others.filter((x) => x !== null)]).catch(() => null);
  return whole && whole.course.sure >= alone.sure ? { course: { ...whole.course, url }, read: whole.read } : only;
}

export default function (app: App) {
  const courses = new Courses();
  const spaces = app.use<Workspaces>("workspaces");
  app.offer("courses", courses);
  const atlas = (): Atlas => app.use<Content>("content").atlas;

  const playlists: Playlists = {
    read: (url) =>
      app
        .use<(url: string) => Promise<VideoFacts | null>>("video")(url)
        .catch(() => null),
    of: (channel) => app.use<(channel: string) => Promise<{ id: string; title: string }[]>>("shelf")(channel),
  };
  async function listed(url: string): Promise<VideoFacts> {
    const facts = await playlists.read(url);
    if (!facts?.items?.length) throw new Fail(502, "YouTube does not show this playlist. It may be private.");
    return facts;
  }
  async function read(url: unknown, html?: unknown): Promise<Course> {
    if (typeof url !== "string" || !URL.canParse(url) || !/^https?:/.test(url))
      throw new Fail(400, "That is not an address.");
    const list = listAt(url);
    if (list) {
      const facts = await listed(list);
      return { ...playlist(list, facts), ...noteOn(facts) };
    }
    const { course, read } = await pages(url, typeof html === "string" && html ? html : undefined);
    return recorded(course, read, playlists);
  }
  /** A name that no other route has, the ones of the desk included. */
  const free = (title: string) => {
    const taken = new Set(routeFiles().map(routeId));
    const stem = slug(title);
    let id = stem;
    for (let n = 2; taken.has(id) || existsSync(file(id)); n++) id = `${stem}-${n}`;
    return id;
  };
  const said = (route: Route) => {
    app.emit("routes");
    return route;
  };

  app.route("GET", "/api/routes", () => courses.all());
  app.route("POST", "/api/routes/read", async (c) => {
    const { url, html, book } = await c.json<{ url: string; html?: string; book?: string }>(big);
    if (book !== undefined) {
      const library = app.use<Library>("library");
      // Its pages know more headings than its file says, and their numbers. The first time, that takes a moment.
      await library.words(String(book)).catch(() => {});
      const course = bookOf(await library.info(String(book)));
      return { course, path: lineOf(atlas(), course) };
    }
    const course = await read(url, html);
    return { course, path: lineOf(atlas(), course) };
  });
  app.route("POST", "/api/routes", async (c) => {
    const o = await c.json<RouteDraft>(big);
    const id = free(String(o?.title ?? ""));
    return said(courses.keep(id, { ...clean(o, id), made: Date.now(), changed: Date.now() }));
  });
  app.route("PUT", "/api/routes/:id", async (c) => {
    const { id } = c.params;
    const o = await c.json<RouteDraft & { changed?: number }>(big);
    // Read only now: while this was on its way another window may have changed it.
    const old = courses.read(id);
    if (o.changed !== undefined && o.changed !== old.changed)
      throw new Fail(409, "This route was changed in another window meanwhile. Open it again to go on from there.");
    // What was left out earlier stays out as well.
    const left = [...old.left, ...(Array.isArray(o.left) ? o.left : [])];
    return said(courses.keep(id, { ...clean({ ...o, url: old.url, left }, id, old), changed: Date.now() }));
  });
  app.route("POST", "/api/routes/:id/add", async (c) => {
    const { id } = c.params;
    const { link, title } = await c.json();
    const k = courses.read(id);
    const [step] = clean({ stages: [{ steps: [{ title, links: [link] }] }] }, id).stages[0].steps;
    if (!step?.links.length) throw new Fail(400, "Only what has an address can be added.");
    const had = k.stages.flatMap((g) => g.steps).find((s) => s.links.some((l) => l.key === step.links[0].key));
    if (had) return { route: asRoute(id, k), key: had.key, had: true };
    if (!k.stages.length) k.stages.push({ title: "To do", steps: [] });
    k.stages.at(-1)!.steps.push(step);
    // Whoever adds something that they had left out wants it back.
    const mine = step.links[0].url && addressOf(step.links[0].url);
    const next = clean({ ...k, left: k.left.filter((x) => x !== mine) }, id, k);
    const route = said(courses.keep(id, { ...next, changed: Date.now() }));
    return { route, key: route.stages.at(-1)!.steps.at(-1)!.key };
  });
  app.route("POST", "/api/routes/:id/again", async (c) => {
    const { id } = c.params;
    const { url, lists } = courses.read(id);
    if (!url) throw new Fail(400, "This route was not made from a page.");
    const { html } = await c.json<{ html?: string }>(big);
    const course = await read(url, html);
    if (!course.stages.length)
      throw new Fail(502, "The page does not show a course at the moment. Nothing was changed.");
    const own = await Promise.all(lists.filter((l) => !course.lists?.includes(l)).map(playlists.read));
    // It may have been changed while the page was on its way.
    const { kept, more } = renewed(
      courses.read(id),
      course,
      id,
      own.filter((x) => x !== null),
    );
    return { route: said(courses.keep(id, kept)), ...more };
  });
  app.route("POST", "/api/routes/:id/recordings", async (c) => {
    const { title, url, term, stages } = courses.read(c.params.id);
    const list = listAt((await c.json()).url);
    if (!list) throw new Fail(400, "That is not a playlist on YouTube. The address of one has “list=” in it.");
    // A route that was made before terms were kept has it on its page.
    const page = !term && url && !listAt(url) ? pages(url).then((p) => termOf(p.read[0])) : term;
    const [facts, held] = await Promise.all([listed(list), Promise.resolve(page).catch(() => undefined)]);
    const steps = stages.flatMap((g) => g.steps);
    const { found, rest, from } = pair(steps, facts, { title, term: held });
    const pairs = found.map(({ step, ...x }) => ({ key: step.key, ...x }));
    return { list, title: facts.title, term: held, pairs, rest, ...noteOn(facts, from) };
  });
  app.route("DELETE", "/api/routes/:id", (c) => {
    const { id } = c.params;
    if (!/^[a-z0-9][a-z0-9-]*$/.test(id) || !existsSync(file(id))) throw new Fail(404, "This route is no longer here.");
    mkdirSync(join(home, "trash"), { recursive: true });
    renameSync(file(id), join(home, "trash", `route-${id}-${Date.now()}.json`));
    courses.stamp++;
    // The workspace stays, with everything in it but the page of the route.
    for (const { id: w, route } of spaces.list())
      if (route === id) {
        const { route: _, ...space }: Workspace = spaces.get(w);
        const sources = space.sources.filter((s) => s.kind !== "route");
        const active = sources.some((s) => s.id === space.active) ? space.active : (sources[0]?.id ?? null);
        spaces.save({ ...space, sources, active });
      }
    app.emit("workspaces");
    app.emit("routes");
    return {};
  });
}

// Everything there is to learn from, in one object: found on disk, indexed once, rendered when asked.
// It has no web server in it, so worker threads (plans, search, the audit) can hold one of their own.
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, statSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join, posix } from "node:path";
import { threadId } from "node:worker_threads";
import { parse as yaml } from "yaml";
import type { Atlas, Case, Doc, Question, Unit } from "../../../shared/types.ts";
import { readable } from "../../../shared/tex.ts";
import { root, type SourceRepo } from "../../config.ts";
import { Fail } from "../../http.ts";
import { compile, readUnits, topicUnits, type Links, type UnitAt } from "./atlas.ts";
import { readRoutes, routeFiles } from "./routes.ts";
import { planCourse, recordOf, type CellFiles, type Plan } from "./cells.ts";
import { readCourse, resolve, type Course, type CoursePart, type Lesson, type Page } from "./courses.ts";
import { exerciseDoc, projectDoc, readOser, readOwn, type ExerciseAt, type Extras, type Oser } from "./exercise.ts";
import { darken, measure, type Figure } from "./figure.ts";
import { lettered } from "./lettering.ts";
import { fences, lessonDoc, linesOf, nodesOf, pageDoc, type Faults } from "./lesson.ts";
import { nameOf } from "../../../shared/labs.ts";
import { labDoc, readLabs, type LabAt } from "./labs.ts";
import { judgingOf, mended, pictureAt, problemDoc, readTrenTorch, solutionOf, type TrenTorch } from "./problem.ts";
import { find, Folder, specs, type Spec, type Tree } from "./sources.ts";

/** Raise when what is saved between runs changes shape. */
const FORMAT = 15;
const listing = (dir: string, which: RegExp) => (existsSync(dir) ? readdirSync(dir).filter((f) => which.test(f)) : []);
/** content/tests/<exercise>/: about.md says what the tests expect, start.* is what the exercise begins with. */
function extras(at: ExerciseAt): Extras {
  const dir = join(root, "content/tests", at.ref);
  const read = (which: RegExp) =>
    listing(dir, which).map((path) => ({ path, text: readFileSync(join(dir, path), "utf8") }));
  return { about: read(/^about\.md$/)[0]?.text, starters: read(/^start\.\w+$/), data: dataOf(at)?.files };
}
/** What the programs of one of the desk's own projects read lies in the folder data beside its pages. */
export function dataOf(at: ExerciseAt) {
  if (!at.ref.startsWith("desk/")) return;
  const dir = join(root, dirname(at.file), "data");
  return { dir, files: listing(dir, /^[^.]/) };
}
/** What we wrote to try the tests of an exercise with: for whoever is stuck, or has done it and wants to compare. */
export function referencesOf(ref: string): { path: string; text: string }[] {
  const dir = join(root, "content/tests", ref, "reference");
  return listing(dir, /^solution\.\w+$/).map((f) => ({
    path: f.replace("solution", ref.split("/").pop()!),
    text: readFileSync(join(dir, f), "utf8"),
  }));
}
type Index = {
  courses: Course[];
  /** By their refs, in the order of their courses. */ labs: Record<string, LabAt>;
  oser: Oser | null;
  /** The exercises that were written for this desk. */ own: Oser | null;
  trentorch: TrenTorch | null;
  units: Record<string, UnitAt[]>;
  atlas: Atlas;
  topicsOf: Record<string, string[]>;
  missing: string[];
};
type Place = { page: Page | CoursePart; lesson?: Lesson; course: Course };
export type Known = { ref: string; kind: Doc["kind"]; title: string; no?: string; under: string; topics: string[] };
type Plans = Record<string, (Plan | null)[]>;

export class Library {
  specs: Spec[];
  trees: Record<string, Tree | null> = {};
  index!: Index;
  courses = new Map<string, Course>();
  links: Links;
  stamp = "";
  /** What could not be read this time, and why. The rest is there all the same. */
  hurt: string[] = [];
  private dir: string;
  private places = new Map<string, Place>();
  private docs = new Map<string, Promise<Doc & Faults>>();
  private plans = new Map<string, Promise<Plans>>();
  private lines = new Map<string, string[]>();
  private figures = new Map<string, Figure | null>();
  private saidOf = new Map<string, Record<string, string>>();
  private cases: Record<string, Case[]>;
  readonly own = new Folder(root, ["content/exercises", "content/problems"], true);
  /** How to work out a course's plans. The desk hands this to a worker thread; elsewhere it is done in place. */
  planner: (course: string) => Promise<Plans> = (id) => this.plan(id);

  constructor(cache: string, own: Record<string, Partial<SourceRepo>> = {}) {
    this.dir = join(cache, "content");
    this.specs = specs(own);
    mkdirSync(this.dir, { recursive: true });
    this.links = yaml(readFileSync(join(root, "content/links.yaml"), "utf8"));
    this.cases = JSON.parse(readFileSync(join(root, "content/cases.json"), "utf8"));
    this.load();
  }
  private saved<T>(name: string, make: () => T): T {
    const f = join(this.dir, name);
    if (existsSync(f))
      try {
        return JSON.parse(readFileSync(f, "utf8"));
      } catch {
        /* written again below */
      }
    const v = make();
    // What could not be read may only have been in the middle of being written. Next time it is tried again.
    if (this.hurt.length) return v;
    const tmp = `${f}.${process.pid}.${threadId}`;
    writeFileSync(tmp, JSON.stringify(v));
    renameSync(tmp, f);
    if (name.startsWith("index-")) this.tidy();
    return v;
  }
  /** Every change of the material leaves an index and plans of its own. The latest three stay: two desks may be reading. */
  private tidy() {
    const age = new Map<string, number>();
    const all = readdirSync(this.dir).flatMap((f) => {
      const of = /^(?:index|plans-.+)-([0-9a-f]{16})\.json/.exec(f)?.[1];
      const at = of ? (statSync(join(this.dir, f), { throwIfNoEntry: false })?.mtimeMs ?? 0) : 0;
      if (of) age.set(of, Math.max(at, age.get(of) ?? 0));
      return of ? [{ f, of }] : [];
    });
    const keep = new Set(
      [...age]
        .sort((a, b) => b[1] - a[1])
        .slice(0, 3)
        .map(([k]) => k),
    ).add(this.stamp);
    for (const { f, of } of all) if (!keep.has(of)) rmSync(join(this.dir, f), { force: true });
  }
  /** Reads one part. When that fails, the others go on without it. */
  private sure<T>(what: string, read: () => T): T | null {
    try {
      return read();
    } catch (e: any) {
      this.hurt.push(what);
      console.error(`${what} could not be read:`, e);
      return null;
    }
  }
  /** Finds the sources and reads their shape. Quick when nothing changed since last time. Returns whether anything did. */
  load(): boolean {
    for (const s of this.specs) this.trees[s.id] = find(s, this.dir);
    const { trentorch } = this.trees;
    if (trentorch) this.trees.trentorch = mended(trentorch, this.own);
    const h = createHash("sha1").update(String(FORMAT));
    for (const s of this.specs)
      h.update(`${s.id} ${this.trees[s.id]?.where ?? "-"} ${this.trees[s.id]?.stamp() ?? ""}\n`);
    const mine = ["links.yaml", "practice.yaml", "sources.json"].map((f) => join(root, "content", f));
    for (const f of [...mine, ...routeFiles()]) h.update(readFileSync(f));
    h.update(this.own.stamp());
    const stamp = h.digest("hex").slice(0, 16);
    if (stamp === this.stamp && !this.hurt.length) return false;
    this.stamp = stamp;
    this.hurt = [];
    this.index = this.saved(`index-${stamp}.json`, () => this.read());
    this.courses = new Map(this.index.courses.map((c) => [c.id, c]));
    this.places.clear();
    this.docs.clear();
    this.plans.clear();
    this.lines.clear();
    this.figures.clear();
    this.saidOf.clear();
    for (const course of this.index.courses)
      if (!course.hidden) {
        for (const p of course.pages) this.places.set(p.ref, { page: p, course });
        for (const p of course.parts) {
          this.places.set(p.ref, { page: p, course });
          for (const l of p.lessons) this.places.set(l.ref, { page: p, lesson: l, course });
        }
      }
    return true;
  }
  private read(): Index {
    const { roadmap, courses: c, oser: o, trentorch: t, atlas: a } = this.trees;
    const hidden = new Set(this.specs.find((s) => s.id === "courses")?.hidden);
    const ids = c
      ? [
          ...new Set(
            c
              .list("courses")
              .map((f) => f.split("/"))
              .filter((p) => p.length === 3 && p[2] === "README.md")
              .map((p) => p[1]),
          ),
        ].sort()
      : [];
    const courses = ids.flatMap((id) => this.sure(`The course ${id}`, () => readCourse(c!, id, hidden.has(id))) ?? []);
    const oser = o && this.sure("OSER", () => readOser(o));
    const own = this.sure("The exercises of this desk", () => readOwn(this.own));
    const trentorch = t && this.sure("TrenTorch", () => readTrenTorch(t, this.own));
    const units = (a && this.sure("AI Atlas", () => readUnits(a))) ?? {};
    const parts = { courses: new Map(courses.map((x) => [x.id, x])), oser, own, trentorch, units };
    const made =
      this.sure("The roadmap", () => compile({ roadmap, ...parts }, this.links)) ??
      compile({ roadmap: null, ...parts }, this.links);
    const ways = this.sure("The routes", () => readRoutes(made.atlas));
    made.atlas.routes = ways?.routes ?? [];
    const labs = Object.fromEntries(
      courses
        .filter((x) => !x.hidden)
        .flatMap((x) => this.sure(`The labs of ${x.title}`, () => readLabs(c!, x)) ?? [])
        .map((x) => [x.ref, x]),
    );
    for (const x of Object.values(labs)) made.topicsOf[x.ref] = (x.lesson && made.topicsOf[x.lesson]) || [];
    made.atlas.courses = courses
      .filter((c) => !c.hidden)
      .map((c) => ({
        id: c.id,
        title: c.title,
        text: c.text,
        parts: c.parts.map((p) => ({
          no: p.number,
          title: p.title,
          text: p.text,
          lessons: p.lessons.map(({ ref, no, title }) => ({ ref, no, title })),
        })),
        more: c.pages.map((p) => ({
          ref: p.ref,
          title: p.letter && !/^appendix/i.test(p.title) ? `Appendix ${p.letter}: ${p.title}` : p.title,
        })),
        labs: Object.values(labs)
          .filter((x) => x.course === c.id)
          .map(({ dir: _, target: __, visible: ___, limit: ____, main: _____, ...x }) => x),
      }));
    made.missing.push(...(ways?.missing ?? []));
    this.sure("What there is to practice after a lesson", () => {
      const lessons = new Set(courses.flatMap((x) => x.parts.flatMap((p) => p.lessons.map((l) => l.ref))));
      const all = yaml(readFileSync(join(root, "content/practice.yaml"), "utf8")) as Record<
        string,
        Record<string, string[]>
      >;
      if (!trentorch) return;
      for (const [course, map] of Object.entries(all))
        for (const [name, problems] of parts.courses.get(course) ? Object.entries(map) : []) {
          const lesson = `${course}/${name}`;
          if (!lessons.has(lesson)) made.missing.push(`practice after ${lesson}`);
          made.atlas.practice[lesson] = problems.flatMap((p) => {
            const at = trentorch.problems[`trentorch/${p}`];
            if (!at) made.missing.push(`${p}, to practice after ${lesson}`);
            return at ? [{ ref: at.ref, title: at.title, level: at.level }] : [];
          });
        }
    });
    return { courses, labs, oser, own, trentorch, units, ...made };
  }
  get atlas() {
    return this.index.atlas;
  }
  topics(ref: string) {
    return this.index.topicsOf[ref] ?? [];
  }

  /** Every document, with enough to list or search it. */
  known(): Known[] {
    const out: Known[] = [];
    for (const c of this.index.courses)
      if (!c.hidden)
        for (const p of c.parts)
          for (const l of p.lessons)
            out.push({
              ref: l.ref,
              kind: "lesson",
              title: l.title,
              no: l.no,
              under: `${c.title} · ${p.title}`,
              topics: this.topics(l.ref),
            });
    for (const x of Object.values(this.index.labs))
      out.push({
        ref: x.ref,
        kind: "lab",
        title: x.title,
        no: nameOf(x.id),
        under: `${this.courses.get(x.course)!.title} · ${nameOf(x.id)}`,
        topics: this.topics(x.ref),
      });
    for (const o of [this.index.own, this.index.oser])
      for (const p of o?.projects ?? []) {
        out.push({ ref: p.ref, kind: "exercise", title: p.title, under: o!.title, topics: this.topics(p.ref) });
        for (const r of p.steps) {
          const s = o!.refs[r];
          out.push({
            ref: r,
            kind: "exercise",
            title: s.title,
            no: s.final ? "Final" : String(s.no),
            under: p.title,
            topics: this.topics(r),
          });
        }
      }
    for (const s of Object.values(this.index.trentorch?.sections ?? {}))
      s.problems.forEach((r, i) =>
        out.push({
          ref: r,
          kind: "problem",
          title: this.index.trentorch!.problems[r].title,
          no: String(i + 1),
          under: [...s.under, s.title].join(" · "),
          topics: this.topics(r),
        }),
      );
    return out;
  }

  private text(course: Course, file: string) {
    const k = `${course.id}/${file}`;
    let l = this.lines.get(k);
    if (!l) {
      l = this.trees.courses!.read(`courses/${k}`).split("\n");
      this.lines.set(k, l);
      if (this.lines.size > 24) this.lines.delete(this.lines.keys().next().value!);
    }
    return l;
  }
  figure(path: string): Figure | null {
    let f = this.figures.get(path);
    if (f === undefined) {
      const [c, ...r] = path.split("/");
      const at = `courses/${c}/assets/${r.join("/")}`;
      f = path.endsWith(".svg") && this.trees.courses?.has(at) ? measure(this.trees.courses.read(at)) : null;
      this.figures.set(path, f);
    }
    return f;
  }
  /** A figure as it is shown: in the colors of the theme, and with the font of its words. */
  drawing(path: string, dark: boolean): string {
    const svg = this.drawn(path);
    return lettered(dark ? darken(svg) : svg);
  }
  private drawn(path: string): string {
    const ours = pictureAt(path);
    if (ours && this.own.has(ours)) return this.own.read(ours);
    const [c, ...r] = path.split("/");
    const at = posix.normalize(`courses/${c}/assets/${r.join("/")}`);
    if (!at.startsWith(`courses/${c}/assets/`) || !this.trees.courses?.has(at))
      throw new Fail(404, "This figure does not exist.");
    return this.trees.courses.read(at);
  }

  /** What each block of a course needs before it can run: worked out once per version of the course. */
  coursePlans(id: string) {
    let p = this.plans.get(id);
    if (!p) {
      p = this.planner(id);
      this.plans.set(id, p);
      p.catch(() => this.plans.delete(id));
    }
    return p;
  }
  async plan(id: string): Promise<Plans> {
    const course = this.courses.get(id)!;
    // Another number when the rules in cells.ts change. 5: a program runs behind those that write its files or build its library.
    const name = `plans-${id}-5-${this.stamp}.json`;
    const f = join(this.dir, name);
    if (existsSync(f))
      try {
        return JSON.parse(readFileSync(f, "utf8"));
      } catch {
        /* made again */
      }
    const tree = this.trees.courses!;
    const record = recordOf(tree.has("tools/site/cells.json") ? tree.read("tools/site/cells.json") : null);
    const text = new Map(course.parts.map((p) => [p.file, tree.read(`courses/${id}/${p.file}`).split("\n")]));
    const plans = await planCourse(
      id,
      course.parts.flatMap((p) =>
        p.lessons.map((l) => ({ ref: l.ref, fences: fences(nodesOf(text.get(p.file)!, l)) })),
      ),
      record,
    );
    writeFileSync(f + ".new", JSON.stringify(plans));
    renameSync(f + ".new", f);
    return plans;
  }

  /** What each lesson of a course is about, in one line. */
  linesOf(id: string) {
    const course = this.courses.get(id);
    if (!course || course.hidden) throw new Fail(404, "There is no such course.");
    let l = this.saidOf.get(id);
    if (!l) {
      const link = () => ({ kind: "dead" as const, why: "" });
      l = linesOf({ course, link, figure: () => null, topics: [] }, (file) => this.text(course, file));
      this.saidOf.set(id, l);
    }
    return l;
  }

  /** Those that were made for the reader come from their own folder (modules/made). */
  made?: () => {
    doc: (ref: string) => Promise<Doc>;
    solution: (ref: string) => { files: { path: string; text: string }[]; html: string };
  };
  doc(ref: string): Promise<Doc & Faults> {
    if (ref.startsWith("made/") && this.made) return this.made().doc(ref);
    const old = this.docs.get(ref);
    if (old) {
      this.docs.delete(ref);
      this.docs.set(ref, old);
      return old;
    }
    // Anchors are only unique inside a document; everything that keeps a question (reviews, notes) needs its full name.
    const full = (l: Question[] = []) => l.map((q) => (q.id.includes("#") ? q : { ...q, id: `${ref}#${q.id}` }));
    const p = this.render(ref).then((d) => ({
      ...d,
      questions: full(d.questions),
      ...(d.faults ? { faults: { ...d.faults, predictions: full(d.faults.predictions) } } : {}),
    }));
    this.docs.set(ref, p);
    p.catch(() => this.docs.delete(ref));
    if (this.docs.size > 60) this.docs.delete(this.docs.keys().next().value!); // each takes a few megabytes
    return p;
  }
  /** Where a link in a page of a course leads. The folder of a lab is its page here. */
  private linked(course: string, file: string, href: string) {
    const to = resolve(this.courses, this.trees.courses!, { course, file }, href);
    const dir = to.kind === "file" && /^([^/]+)\/(labs\/[^/]+)(?:\/README\.md)?$/.exec(to.path);
    const lab = dir && Object.values(this.index.labs).find((x) => x.dir === `courses/${dir[1]}/code/${dir[2]}`);
    return lab ? { kind: "doc" as const, ref: lab.ref, title: lab.title } : to;
  }
  private async render(ref: string): Promise<Doc & Faults> {
    const at = this.places.get(ref);
    const topics = this.topics(ref);
    const credit = (id: string) => {
      const s = this.specs.find((x) => x.id === id)!;
      return s.credit && s.home ? { credit: { text: s.credit, url: s.home } } : {};
    };
    if (at) {
      const { course, page, lesson } = at;
      const lines = this.text(course, page.file);
      const where = {
        course,
        labs: Object.values(this.index.labs).filter((x) => x.lesson === ref),
        link: (h: string) => this.linked(course.id, page.file, h),
        figure: (p: string) => this.figure(p),
        topics,
      };
      return lesson
        ? lessonDoc(where, page as CoursePart, lesson, lines, (await this.coursePlans(course.id))[ref] ?? [])
        : pageDoc(where, page, lines);
    }
    const lab = this.index.labs[ref];
    if (lab) {
      const course = this.courses.get(lab.course)!;
      const file = `${lab.dir.slice(`courses/${course.id}/`.length)}/README.md`;
      const all = Object.values(this.index.labs).filter((x) => x.course === lab.course);
      const k = all.indexOf(lab);
      return labDoc(course, lab, this.trees.courses!.read(`${lab.dir}/README.md`), {
        link: (h) => this.linked(course.id, file, h),
        topics,
        prev: all[k - 1],
        next: all[k + 1],
      });
    }
    for (const [o, tree] of [
      [this.index.oser, this.trees.oser],
      [this.index.own, this.own],
    ] as const) {
      const e = o?.refs[ref];
      if (e && tree)
        return {
          ...(o.projects.some((p) => p.ref === ref)
            ? await projectDoc(o, e, tree, topics)
            : await exerciseDoc(o, e, tree, this.cases, topics, extras(e))),
          ...(tree === this.own ? {} : credit("oser")),
        };
    }
    const t = this.index.trentorch;
    const q = t?.problems[ref];
    if (q)
      return {
        ...(await problemDoc(t!, q, this.trees.trentorch!, this.own, topics)),
        ...(q.ours ? {} : credit("trentorch")),
      };
    const id = ref.split("/")[0];
    const lost = this.specs.find(
      (s) => !this.trees[s.id] && (s.id === id || (s.id === "courses" && !["oser", "desk", "trentorch"].includes(id))),
    );
    throw new Fail(404, lost ? `${lost.title} is not on this machine yet.` : "This page does not exist.");
  }
  async solution(ref: string): Promise<{ files: { path: string; text: string }[]; html: string }> {
    if (ref.startsWith("made/") && this.made) return this.made().solution(ref);
    if ([this.index.oser, this.index.own].some((o) => o?.refs[ref])) {
      const files = referencesOf(ref);
      if (files.length) return { files, html: "" };
    }
    const t = this.index.trentorch;
    const q = t?.problems[ref];
    if (!q) throw new Fail(404, "There is no reference solution here.");
    const { files, html } = await solutionOf(t!, q, this.trees.trentorch!, this.own);
    return { files, html };
  }
  judging(ref: string) {
    const p = this.index.trentorch?.problems[ref];
    return p ? judgingOf(p, this.trees.trentorch!, this.own) : null;
  }
  units(topic: string): Unit[] {
    if (!this.atlas.topics[topic]) throw new Fail(404, "No such topic.");
    return topicUnits(this.index, this.links, topic);
  }
  /** Any question by its id, "<ref>#<anchor>" or "atlas/<unit>#<n>", with where it comes from. */
  async question(id: string): Promise<Question & { ref: string; title: string }> {
    const [ref, anchor] = id.split("#");
    if (ref.startsWith("atlas/")) {
      const unit = ref.slice(6);
      const topic = Object.keys(this.links.topics).find((t) => this.units(t).some((u) => u.id === unit));
      const u = topic && this.units(topic).find((x) => x.id === unit);
      const q = u && u.questions.find((x) => x.id === id);
      if (q) return { ...q, ref: topic!, title: u!.title };
      throw new Fail(404, "This question no longer exists.");
    }
    const d = await this.doc(ref);
    const full = `${ref}#${anchor}`;
    const q = [...d.questions, ...(d.faults?.predictions ?? [])].find((x) => x.id === full);
    if (!q) throw new Fail(404, "This question no longer exists.");
    return { ...q, ref, title: d.title };
  }

  /** Everything needed to run a cell in an empty folder. */
  async cell(ref: string, id: string): Promise<CellFiles> {
    const at = this.places.get(ref);
    if (!at?.lesson) return this.plainCell(ref, id);
    const plans = await this.coursePlans(at.course.id);
    const code = async (cell: string, from: string) => {
      const [r, c] = cell.includes("#") ? cell.split("#") : [from, cell];
      const d = await this.doc(r);
      const x = d.cells.find((k) => k.id === c);
      const p = plans[r]?.find((k) => k?.id === c);
      if (!x || !p) throw new Fail(404, "A block this one needs no longer exists.");
      return { x, p };
    };
    const { x, p } = await code(id, ref);
    const files = new Map<string, string>();
    const copy: CellFiles["copy"] = [];
    const put = (path: string, text: string) => files.set(path, text.endsWith("\n") || !text ? text : text + "\n");
    for (const w of p.work ?? [])
      if ("copy" in w) copy.push({ from: posix.join(at.course.id, w.copy), to: posix.basename(w.copy) });
      else put(w.path, joined(await code(w.cell, ref)));
    const run: CellFiles["run"] = { options: { lesson: at.course.id } };
    const a = x.attrs;
    const equipped = !!this.runner(at.course.id);
    const out: CellFiles = {
      files: [],
      copy,
      main: "",
      run,
      ...(p.packages ? { packages: p.packages } : {}),
      ...(p.note && !(equipped && /data set/.test(p.note)) ? { note: p.note } : {}),
    };
    const earlier = await Promise.all((p.uses ?? []).map((u) => code(u, ref)));
    if (a.args) run.args = a.args;
    if (a.stdin && files.has(a.stdin)) run.stdin = files.get(a.stdin);
    if (x.mode === "file") {
      out.main = x.file!;
      put(x.file!, x.code);
    } else if (x.lang === "c" || x.lang === "cpp") {
      out.main = x.file ?? (x.lang === "c" ? "prog.c" : "prog.cpp");
      Object.assign(run.options!, {
        std: x.lang === "c" ? "c17" : "c++23",
        flags: a.cflags || "",
        ...("warnings" in a ? { warnings: true } : {}),
      });
      put(out.main, x.code);
    } else if (x.lang === "bash") {
      out.main = "run.sh";
      const did = earlier.map((e) =>
        e.x.lang === "bash"
          ? `(\n${e.x.code.trimEnd()}\n)`
          : `cat > prog.c <<'C'\n${e.x.code.trimEnd()}\nC\ngcc -std=c17 -O0 -g -Wall -Wextra ${e.x.attrs.cflags ?? ""} -o prog prog.c -lm && timeout 10 ./prog ${e.x.attrs.args ?? ""} < ${e.x.attrs.stdin || "/dev/null"}`,
      );
      if (did.length) {
        put(
          "earlier.sh",
          `# What the lesson did before this block. It is done once, and again when you delete .earlier\n[ -e .earlier ] && exit\n${did.join("\n\n")}\ntouch .earlier\n`,
        );
        put(out.main, `bash earlier.sh > /dev/null 2>&1  # what the lesson did before\n\n${x.code}`);
      } else put(out.main, x.code);
    } else if (x.lang === "sql") {
      out.main = "query.sql";
      put(out.main, x.code);
      Object.assign(run.options!, { db: p.db ?? "empty" });
      if (earlier.length) {
        put("earlier.sql", earlier.map((e) => e.x.code.trimEnd()).join("\n\n"));
        out.setup = ["earlier.sql"];
      }
    } else if (x.lang === "python") {
      out.main = "main.py";
      const own = joined({ x, p });
      if (earlier.length) {
        const shell = earlier.filter((e) => e.x.lang === "bash");
        if (shell.length) put("earlier.sh", shell.map((e) => e.x.code.trimEnd()).join("\n\n"));
        const first = shell.length
          ? `import subprocess\n\nsubprocess.run(["bash", "earlier.sh"], stdout=subprocess.DEVNULL)  # what the lesson builds in a shell\n\n`
          : "";
        put(
          "earlier.py",
          `# What this lesson defined before the block you are running. Its own printing is off.\nprint = lambda *args, **kwargs: None\n\n${first}${earlier
            .filter((e) => e.x.lang !== "bash")
            .map((e) => joined(e).trimEnd())
            .join("\n\n\n")}\n\n\ndel print\n__all__ = [name for name in dir() if not name.startswith("__")]\n`,
        );
        const future = /^(?:from __future__ import .*\n)+/.exec(own)?.[0] ?? "";
        put(
          out.main,
          `${future}from earlier import *  # what the lesson defined before\n\n${own.slice(future.length)}`,
        );
      } else put(out.main, own);
    } else {
      out.main = `block.${x.lang}`;
      put(out.main, x.code);
    }
    out.files = [...files].map(([path, text]) => ({ path, text }));
    return out;
  }
  /** How a course's own programs are run: its Python, its environment, and the paths it hides (code/runner.toml). Null when that Python is not here. */
  runner(
    course: string,
  ): { python: string; path: string[]; env: Record<string, string>; masks: [string, string][] } | null {
    if (!this.courses.has(course)) return null;
    const tree = this.trees.courses;
    const file = `courses/${course}/code/runner.toml`;
    if (!tree?.has(file)) return null;
    const home = (s: string) => s.replace(/^~(?=\/)/, homedir());
    const out = {
      python: "python3",
      path: [] as string[],
      env: {} as Record<string, string>,
      masks: [] as [string, string][],
    };
    let part = "";
    for (const line of tree.read(file).split("\n")) {
      const head = /^\s*\[([\w.]+)\]/.exec(line);
      if (head) {
        part = head[1];
        continue;
      }
      const m = /^\s*(?:"([^"]+)"|([\w.-]+))\s*=\s*(.+?)\s*(?:#.*)?$/.exec(line);
      if (!m) continue;
      const k = m[1] ?? m[2];
      const v = [...m[3].matchAll(/"([^"]*)"/g)].map((x) => home(x[1]));
      if (!part && k === "python" && v[0]) out.python = v[0];
      else if (!part && k === "path") out.path = v;
      else if (part === "env" && v[0] !== undefined) out.env[k] = v[0];
      else if (part === "masks" && v[0] !== undefined) out.masks.push([home(k), v[0]]);
    }
    return out.python.startsWith("/") && !existsSync(out.python) ? null : out;
  }
  private async plainCell(ref: string, id: string): Promise<CellFiles> {
    const d = await this.doc(ref);
    const x = d.cells.find((c) => c.id === id);
    if (!x) throw new Fail(404, "This block no longer exists.");
    const main =
      x.file ||
      `main.${({ python: "py", bash: "sh", cpp: "cpp", rust: "rs", sql: "sql" } as Record<string, string>)[x.lang] || x.lang}`;
    return { files: [{ path: main, text: x.code + "\n" }], copy: [], main, run: {} };
  }
  /** A file or folder of a course's code, on disk. */
  courseFile(path: string) {
    const [c, ...r] = path.split("/");
    const at = posix.normalize(`courses/${c}/code/${r.join("/")}`);
    const tree = this.trees.courses;
    if (!at.startsWith(`courses/${c}/code`) || !tree) throw new Fail(404, "This file does not exist.");
    const full = join(tree.where, at);
    const s = statSync(full, { throwIfNoEntry: false });
    if (!s) throw new Fail(404, "This file does not exist.");
    return { full, dir: s.isDirectory(), size: s.size };
  }

  /** A document as plain text, section by section, for search. */
  async sections(ref: string): Promise<{ id: string; title: string; text: string }[]> {
    const d = await this.doc(ref);
    const out: { id: string; title: string; text: string }[] = [];
    const html = worded(d.html).replace(/<svg[\s\S]*?<\/svg>/g, " ");
    let id = "";
    let title = d.title;
    let from = 0;
    const push = (to: number) => {
      const text = strip(html.slice(from, to));
      if (text) out.push({ id, title, text });
    };
    for (const m of html.matchAll(/<h([23]) id="([^"]+)"[^>]*>([\s\S]*?)<\/h\1>/g)) {
      push(m.index);
      id = m[2];
      title = strip(m[3]);
      from = m.index + m[0].length;
    }
    push(html.length);
    return out;
  }
}
/** Methods shown on their own belong to the class the blocks above began. */
const joined = ({ x, p }: { x: { code: string }; p: Plan }) =>
  p.cls && /^\s/.test(x.code) ? `class ${p.cls}(${p.cls}):\n${x.code}` : x.code;
/** Formulas as plain text. A drawn formula is a tree of spans, so its end is found by counting. */
export function worded(html: string): string {
  let out = "";
  let from = 0;
  const open = /<(span|div) class="math(?:-block)?"[^>]*data-tex="([^"]*)"[^>]*>/g;
  for (let m = open.exec(html); m; m = open.exec(html)) {
    const tag = new RegExp(`<(/?)${m[1]}\\b`, "g");
    tag.lastIndex = m.index + m[0].length;
    let deep = 1;
    let t;
    while (deep && (t = tag.exec(html))) deep += t[1] ? -1 : 1;
    out +=
      html.slice(from, m.index) +
      " " +
      readable(m[2].replace(/&(lt|gt|amp|quot);/g, (_, e) => ({ lt: "<", gt: ">", amp: "&", quot: '"' })[e as "lt"]!))
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;") +
      " ";
    from = open.lastIndex = html.indexOf(">", tag.lastIndex) + 1;
    if (!from) return out;
  }
  return out + html.slice(from);
}
const strip = (html: string) =>
  html
    .replace(/<(?:annotation|script|style)[^>]*>[\s\S]*?<\/(?:annotation|script|style)>/g, " ")
    .replace(/<[^>]+>/g, " ")
    .replace(
      /&(lt|gt|amp|quot|#39|nbsp);/g,
      (_, e) => ({ lt: "<", gt: ">", amp: "&", quot: '"', "#39": "'", nbsp: " " })[e as "lt"]!,
    )
    .replace(/\s+/g, " ")
    .trim();

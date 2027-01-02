// The labs of the courses, worked on in the desk. Those of a course share one workspace, which is a workspace of labkit too, the
// courses' own program: labs/<id>/ for each, src/ for the library that grows, .lab/ for the scoreboard. So what is done here and what
// `lab` does in a terminal is the same, and the tests that are hidden, the budgets and the scores are labkit's business alone (bridge.py).
import { execFile, spawn, type ChildProcess } from "node:child_process";
import { chmodSync, existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { brief, coursesOf } from "../../../shared/courses.ts";
import { blankLab, type LabAction, type LabState } from "../../../shared/labs.ts";
import type { App } from "../../app.ts";
import { home } from "../../config.ts";
import { Fail } from "../../http.ts";
import type { Pythons } from "../../python.ts";
import { ranHere } from "../../ran.ts";
import type { Content } from "../content/index.ts";
import type { LabAt } from "../content/labs.ts";
import { FULL } from "../practice/unit.ts";
import type { Progress } from "../progress.ts";
import { launch } from "../run/guard.ts";
import type { Workspaces } from "../workspaces.ts";
import { begins, named } from "./begins.ts";

/** How the programs of a course are run here: labkit, its Python and the environment that the course asks for. */
export type Setting = { python: string; env: Record<string, string> };
export type Labs = {
  /** The lab that a file belongs to: by its folder, or, in the library that grows, the one that is open beside it. */
  at(workspace: string, path: string): LabAt | null;
  /** Where a lab lies in the material. */ folder(x: LabAt): string;
  /** Its files that are to be written, the one to go on with first. */ opens(workspace: string, x: LabAt): string[];
  setting(course: string): Promise<Setting>;
};
const ACTIONS = ["test", "submit", "final", "grade"] as const;
const JUDGES: string[] = [...ACTIONS, "reveal"];

export default function (app: App) {
  const lib = app.use<Content>("content");
  const spaces = app.use<Workspaces>("workspaces");
  const pythons = () => app.use<Pythons>("pythons");
  const running = new Map<string, { action: LabAction; since: number; p?: ChildProcess; stopped?: boolean }>();
  /** How often each has been judged to its end. */ const ended = new Map<string, number>();
  /** What the last action said, and the attempt that it left: with another one, from a terminal, it is out of date. */
  const said = new Map<string, { text: string; attempt?: number; refused: boolean }>();
  const code = (course: string) => join(lib.trees.courses!.where, "courses", course, "code");
  const where = (x: LabAt) => join(lib.trees.courses!.where, x.dir);
  const lab = (ref: string) => {
    const x = lib.index.labs[ref];
    if (!x) throw new Fail(404, "There is no such lab.");
    return x;
  };
  /** labkit lies in one of the courses, and serves them all. */
  const kit = () => {
    const c = lib.index.courses.find((x) => existsSync(join(code(x.id), "labkit/src/labkit/cli.py")));
    if (!c) throw new Fail(404, "The program that runs the labs, labkit, is not among the courses here.");
    return c.id;
  };
  /** What is to be typed for a Python that is not here: the course says what belongs into it. */
  const lacking = (course: string) => {
    const at = code(course);
    if (!existsSync(join(at, "uv.lock")) || lib.runner(course)) return;
    const to = /^python\s*=\s*"(.+)\/bin\/python/m.exec(readFileSync(join(at, "runner.toml"), "utf8"))?.[1];
    return to && `cd "${at}" && UV_PROJECT_ENVIRONMENT=${to.replace(/^~/, "$HOME")} uv sync --locked --extra cpu`;
  };
  /** For a course that needs no Python of its own: any that has what labkit asks for, or the desk's, which gets it now. labkit starts
   *  what it runs with -s, without what somebody has installed for themselves alone. */
  let plain: Promise<string> | undefined;
  const ordinary = (from: string) =>
    (plain ??= (async () => {
      const wants = [
        "pytest",
        ...(existsSync(join(code(from), "labkit/src/labkit/crypto.py")) ? ["cryptography"] : []),
      ];
      const { python } = await pythons().pick(home, wants);
      if (wants.length < 2) return python;
      const fits = (p: string) =>
        new Promise<boolean>((done) =>
          execFile(p, ["-s", "-c", "import " + wants], { timeout: 15_000 }, (e) => done(!e)),
        );
      for (const p of new Set([python, ...pythons().every()])) if (await fits(p)) return p;
      await pythons().add(wants);
      return (await pythons().pick(home, wants)).python;
    })().catch((e) => {
      plain = undefined;
      throw e;
    }));
  /** The machine with the graphics card, by the name that the course has for it, if ssh does not know that name. */
  const away = (course: string) =>
    new Promise<string | undefined>((done) => {
      const file = join(code(course), "runner.toml");
      const text = existsSync(file) ? readFileSync(file, "utf8") : "";
      const name = /^\[hosts\.gpu\]\s*$[^[]*?^ssh\s*=\s*"([^"]+)"/m.exec(text)?.[1];
      if (!name || name.startsWith("-")) return done(name);
      execFile("ssh", ["-G", name], { timeout: 5000 }, (e, out) => {
        const host = /^hostname (.+)$/m.exec(String(out))?.[1];
        done(!e && host && (host !== name.toLowerCase() || /[.:]/.test(name)) ? undefined : name);
      });
    });
  async function setting(course: string): Promise<Setting> {
    if (lacking(course))
      throw new Fail(
        409,
        "The Python of this course is not on this machine yet. The pages of its labs have the command that gets it.",
      );
    const from = kit();
    const own = lib.runner(course) ?? lib.runner(from);
    return {
      python: own?.python ?? (await ordinary(from)),
      env: { ...own?.env, PYTHONPATH: join(code(from), "labkit/src"), BMS_CODE: code(course) },
    };
  }

  /** Its lessons may have been read there before: the workspace of the course as a route. */
  const placeOf = (course: string) => {
    const all = spaces.list();
    return (all.find((w) => w.labs === course) ?? all.find((w) => !w.topic && w.route === course))?.id;
  };
  /** The workspace of a course, made with the first lab. In its terminals there is the command `lab`, as the lessons have it. */
  async function place(course: string) {
    const old = placeOf(course);
    const c = coursesOf(lib.atlas).find((x) => x.id === course)!;
    const { python, env } = await setting(course);
    const id =
      old ??
      spaces.create({
        name: brief(c.title),
        route: course,
        path: c.path || undefined,
        sources: [{ id: "course", kind: "route", ref: course, title: c.title }],
      }).id;
    const dir = spaces.dir(id);
    const now = spaces.get(id);
    if (!now.labs) spaces.save({ ...now, labs: course, python: now.python ?? python });
    const bin = join(dir, ".ocsr/bin");
    mkdirSync(bin, { recursive: true });
    const vars = { ...env, LAB_HOME: dir };
    writeFileSync(
      join(bin, "lab"),
      `#!/bin/sh\n# The course's own program for its labs, for the workspace that this folder is.\n${Object.entries(
        vars,
      )
        .map(([k, v]) => `export ${k}='${v.replaceAll("'", `'\\''`)}'\n`)
        .join("")}exec '${python}' -m labkit "$@"\n`,
    );
    chmodSync(join(bin, "lab"), 0o755);
    await bridge(course, id, ["home"]);
    if (!old) app.emit("workspaces");
    return id;
  }

  /** What changes the workspace of a course takes turns: two windows, or two quick clicks, would be in each other's way, in git too. */
  const turns = new Map<string, Promise<unknown>>();
  function inTurn<T>(course: string, f: () => Promise<T>): Promise<T> {
    const mine = (turns.get(course) ?? Promise.resolve()).then(f, f);
    turns.set(course, mine);
    return mine;
  }
  /** One answer of labkit. What it says besides goes to the desk's log. What runs the reader's code runs under the guard, as Check does:
   *  labkit gives its children sessions of their own, and nothing that they start outlives the answer, or a stop. */
  async function bridge(
    course: string,
    workspace: string,
    args: string[],
    on?: (p: ChildProcess) => void,
  ): Promise<any> {
    const { python, env } = await setting(course);
    const dir = spaces.dir(workspace);
    const call = [join(import.meta.dirname, "bridge.py"), ...args];
    const own = { ...env, LAB_HOME: dir };
    const l = JUDGES.includes(args[0]) ? await launch(python, call, { dir, env: own }) : null;
    return new Promise((done, fail) => {
      const p = spawn(l?.file ?? python, l?.args ?? call, {
        cwd: dir,
        env: l?.env ?? { ...process.env, ...own },
        stdio: ["ignore", "pipe", "pipe"],
        detached: true,
      });
      on?.(p);
      let out = "";
      let err = "";
      p.stdout!.on("data", (d) => (out += d));
      p.stderr!.on("data", (d) => (err = (err + d).slice(-4000)));
      p.on("error", fail);
      p.on("close", () => {
        const full = l?.report()?.why === "memory";
        try {
          done(JSON.parse(out));
        } catch {
          const last = err.trim().split("\n").at(-1);
          fail(new Fail(500, full ? FULL : last || "The labs' own program ended without an answer."));
        }
      });
    });
  }
  const end = (p: ChildProcess) => {
    try {
      process.kill(-p.pid!, "SIGTERM");
    } catch {}
  };
  app.onClose(() => {
    for (const r of running.values()) if (r.p) end(r.p);
  });

  async function state(ref: string, known?: Partial<LabState>): Promise<LabState> {
    const x = lab(ref);
    const w = placeOf(x.course);
    const lacks = lacking(x.course);
    const before = ended.get(ref);
    const s =
      known ??
      (w && !lacks && existsSync(join(spaces.dir(w), ".lab")) ? await bridge(x.course, w, ["state", x.id]) : {});
    // It was judged to its end while this was asked. The answer may be from before, and would pass for how it ended.
    if (!known && ended.get(ref) !== before) return state(ref);
    // It may have been passed in a terminal.
    if (s.passed && !app.use<Progress>("progress").all()[ref]?.passed)
      app.use<Progress>("progress").mark(ref, "passed");
    const now = running.get(ref);
    const [last] = s.attempts ?? [];
    const own = said.get(ref);
    const mine = own && own.attempt === last?.id;
    return {
      ...blankLab,
      ...s,
      workspace: w,
      said: mine ? own.text : (last?.said ?? undefined),
      ...(mine && own.refused ? { refused: true } : {}),
      ...(now ? { running: { action: now.action, since: now.since } } : {}),
      ...(lacks ? { lacks } : {}),
      ...(x.gpu && !lacks ? { away: await away(x.course) } : {}),
    };
  }

  app.offer("labs", {
    at(workspace, path) {
      const w = spaces.get(workspace);
      if (!w.labs) return null;
      const id = /^labs\/([A-Z0-9]{2,4})(?:\/|$)/.exec(path)?.[1];
      if (id) return lib.index.labs[`lab/${w.labs}/${id}`] ?? null;
      if (!/^(src|tests)\//.test(path)) return null;
      const open = [w.sources.find((s) => s.id === w.active), ...w.sources.toReversed()];
      const ref = open.find((s) => s?.kind === "lab" && lib.index.labs[s.ref!]?.target === "forge")?.ref;
      return ref ? lib.index.labs[ref] : null;
    },
    folder: where,
    opens: (workspace, x) => begins(spaces.dir(workspace), x, where(x)),
    setting,
  } satisfies Labs);

  app.route("GET", "/api/lab/state", (c) => state(String(c.query("ref"))));
  app.route("POST", "/api/lab/start", async (c) => {
    const { ref, again } = await c.json();
    const x = lab(String(ref));
    return inTurn(x.course, async () => {
      const w = await place(x.course);
      const dir = spaces.dir(w);
      let forge: string | null = null;
      if (again || !existsSync(join(dir, "labs", x.id))) {
        const r = await bridge(x.course, w, ["start", x.id, ...(again ? ["again"] : [])]);
        if (r.code) throw new Fail(400, r.text.replace(/^error: /, ""));
        forge = r.forge;
      } else if (named(x).some((f) => !existsSync(join(dir, f)))) await bridge(x.course, w, ["make", x.id]);
      app.use<Progress>("progress").mark(x.ref, "opened");
      return { workspace: w, open: begins(dir, x, where(x)), forge };
    });
  });
  app.route("POST", "/api/lab/do", async (c) => {
    const { ref, action } = await c.json();
    const x = lab(String(ref));
    if (!ACTIONS.includes(action)) throw new Fail(400, "A lab is tested, submitted, scored or graded.");
    const w = placeOf(x.course);
    if (!w) throw new Fail(409, "Start the lab first.");
    if (running.has(x.ref)) throw new Fail(409, "This lab is being judged just now.");
    ranHere(spaces.dir(w));
    said.delete(x.ref);
    const since = Date.now();
    const job: { action: LabAction; since: number; p?: ChildProcess; stopped?: boolean } = { action, since };
    running.set(x.ref, job);
    const tell = async (text: string, known?: Partial<LabState>, before?: number | null) => {
      running.delete(x.ref);
      ended.set(x.ref, (ended.get(x.ref) ?? 0) + 1);
      const now: Partial<LabState> =
        known ?? (await bridge(x.course, w, ["state", x.id]).catch(() => ({ begun: true })));
      const last = now.attempts?.[0];
      // Without an answer, the time tells whether it has left one. labkit keeps whole seconds.
      const left = before === undefined ? last && Date.parse(last.started) > since - 1000 : last && last.id !== before;
      if (text) said.set(x.ref, { text, attempt: last?.id, refused: !left });
      app.emit("lab", { ref: x.ref, state: await state(x.ref, now) });
    };
    void bridge(x.course, w, [action, x.id], (p) => {
      job.p = p;
      if (job.stopped) end(p);
    })
      .then(
        (r) => tell(String(r.text ?? ""), r.state, r.before),
        // One that was stopped has left an attempt that says so.
        (e) => tell(job.stopped ? "" : (e as Error).message),
      )
      .catch((e) => app.log("Labs:", (e as Error).message));
    return { since };
  });
  app.route("POST", "/api/lab/stop", async (c) => {
    const r = running.get(String((await c.json()).ref));
    if (r) {
      r.stopped = true;
      if (r.p) end(r.p);
    }
    return {};
  });
  /** The course's library in place of one's own, which git keeps. */
  app.route("POST", "/api/lab/forge", async (c) => {
    const x = lab(String((await c.json()).ref));
    return inTurn(x.course, async () => {
      const r = await bridge(x.course, await place(x.course), ["forge", x.id]);
      return { stage: r.forge };
    });
  });
  app.route("POST", "/api/lab/unlock", async (c) => {
    const x = lab(String((await c.json()).ref));
    const w = placeOf(x.course);
    if (!w) throw new Fail(409, "Start the lab first.");
    const r = await bridge(x.course, w, ["unlock", x.id]);
    if (r.code) throw new Fail(403, r.text.replace(/^error: /, ""));
    return { files: (r.files as string[]).map((f) => `labs/${x.id}/solution/${f}`) };
  });
  /** Which hidden tests fail, by name: none of them, when the code has been mended since. */
  app.route("POST", "/api/lab/reveal", async (c) => {
    const x = lab(String((await c.json()).ref));
    const w = placeOf(x.course);
    if (!w) throw new Fail(409, "Start the lab first.");
    if (running.has(x.ref)) throw new Fail(409, "This lab is being judged just now.");
    ranHere(spaces.dir(w));
    const r = await bridge(x.course, w, ["reveal", x.id]);
    if (r.code) throw new Fail(r.code === 4 ? 403 : 500, r.text.replace(/^error: /, ""));
    return { names: r.names };
  });
  /** The open tests of a lab, to read. */
  app.route("GET", "/api/lab/tests", (c) => {
    const x = lab(String(c.query("ref")));
    if (!x.visible) return { files: [] };
    const dir = join(where(x), x.visible);
    return {
      files: readdirSync(dir)
        .filter((f) => /\.py$/.test(f))
        .sort((a, b) => Number(!/^test_/.test(a)) - Number(!/^test_/.test(b)) || (a < b ? -1 : 1))
        .map((path) => ({ path, text: readFileSync(join(dir, path), "utf8") })),
    };
  });
}

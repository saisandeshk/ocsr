// Run: build a file, start it, show what it prints, and say how it ended. The windows of a workspace share one run,
// over /ws/run/:workspace. Other modules use `app.use<Run>("run")` and get the same without a window.
import { randomUUID } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { basename, dirname, join } from "node:path";
import { stripVTControlCharacters } from "node:util";
import type { WebSocket } from "ws";
import { langOf } from "../../../shared/syntax.ts";
import type { Problem, RunRequest, RunState, Shapes as Told } from "../../../shared/types.ts";
import type { App } from "../../app.ts";
import { cache, home } from "../../config.ts";
import { Fail, full, inside } from "../../http.ts";
import { Once } from "../../once.ts";
import { libraryOf } from "../../headers.ts";
import type { Libs } from "../../libs.ts";
import { kindOf, type Packages } from "../../packages.ts";
import type { Counter } from "../cost/index.ts";
import type { Kernel } from "../kernel/index.ts";
import type { Pythons } from "../../python.ts";
import { ranHere } from "../../ran.ts";
import type { Workspaces } from "../workspaces.ts";
import asm from "./asm.ts";
import { Builder, checked, type Build } from "./build.ts";
import { guard, launch, PATH, pipes, which, words } from "./guard.ts";
import { misnamed } from "../lsp/headers.ts";
import { lacks } from "./lacks.ts";
import { bookshop, Postgres } from "./sql.ts";
import { Curves, Runs, type More } from "./curves.ts";
import { Plots } from "./plots.ts";
import { Files, fromText } from "./problems.ts";
import { Shapes } from "./shapes.ts";
import { sweep } from "./sweep.ts";
import { Show, Tty } from "./tty.ts";
import { verdict } from "./verdict.ts";

export type RunEvent =
  | { state: RunState }
  | { out: Buffer; err?: boolean }
  /** What came in addition: the shapes that its lines made, the rows of its curves. */
  | { shapes: Told }
  | { curves: More[] };
type Live = {
  id: string;
  workspace: string;
  state: RunState;
  show: Show;
  tty?: Tty;
  stop: () => void;
  stopped: boolean;
  done: Promise<RunState>;
  lesson?: string;
  shapes?: Shapes;
  curves?: Curves;
  /** What it was started with, and its text. */ program?: string;
};
export type StartOptions = {
  cols?: number;
  rows?: number;
  /** Without a terminal: standard error comes apart, marked `err`. */ plain?: boolean;
  /** SQL: only this part of the file. */ only?: [number, number];
};
export type Run = {
  /** With `test`, the tests in a file of Rust, Go or Zig, as programs that run them. */
  build(workspace: string, request: RunRequest, signal?: AbortSignal, test?: boolean): Promise<Build>;
  /** Builds and starts. `on` hears every change of state and all output. */
  start(
    workspace: string,
    request: RunRequest,
    on: (e: RunEvent) => void,
    o?: StartOptions,
  ): { id: string; done: Promise<RunState>; write(text: string): void; resize(cols: number, rows: number): void };
  stop(id: string): Promise<void>;
  /** The end of what the last program in a workspace printed, as plain text. */
  said(workspace: string, most?: number): string;
};
/** What a terminal does to a line break, for programs that have none. */
const returns = (b: Buffer) =>
  b.includes(10) ? Buffer.from(b.toString("latin1").replace(/\r?\n/g, "\r\n"), "latin1") : b;
const says = (s: string) => Buffer.from(s.replace(/\r?\n/g, "\r\n"));

export default function (app: App) {
  const spaces = app.use<Workspaces>("workspaces");
  const builder = new Builder(app);
  const pg = new Postgres(app);
  const plots = new Plots(app);
  const runs = new Runs(app, (workspace, path) => {
    const l = rooms.get(workspace)?.now;
    return l?.program && l.state.began && l.state.path === path && l.state.phase === "running"
      ? { at: l.state.began, program: l.program }
      : null;
  });
  const live = new Map<string, Live>();
  void guard();
  // Once a day, and a while after the start.
  // What the tests of the exercises were built with belongs to all workspaces.
  const there = (id: string) => id === "practice" || existsSync(join(home, "workspaces", id));
  const clean = () => {
    void sweep([join(cache, "build"), join(cache, "debug")], there);
    runs.clean(there);
  };
  const often = [setTimeout(clean, 120_000).unref(), setInterval(clean, 86_400_000).unref()];
  app.onClose(() => often.forEach((t) => clearInterval(t)));

  function start(workspace: string, request: RunRequest, on: (e: RunEvent) => void, o: StartOptions = {}): Live {
    const dir = spaces.dir(workspace);
    const entry = inside(dir, request.path);
    const lang = langOf(request.path);
    const abort = new AbortController();
    // Counting or watching and checking exclude each other, and a lesson's surroundings have no room for any of them.
    const watches = !!request.options?.watch && lang !== "sql";
    const counts = !watches && !!request.options?.count && ["c", "cpp", "asm", "rust", "zig", "python"].includes(lang);
    if (counts || watches)
      request = {
        ...request,
        options: {
          ...request.options,
          sanitize: "",
          lesson: undefined,
          flags: request.options!.flags?.replace(/-fsanitize=\S+/g, ""),
        },
      };
    // Which line a call came from is read out of the program itself. Go would pack what it says about that, and in what Zig makes
    // without LLVM strace cannot find its way.
    const plain = watches && { go: "-ldflags=-compressdwarf=false", zig: "-fllvm" }[lang as string];
    if (plain) request.options!.flags = `${request.options!.flags ?? ""} ${plain}`;
    let drawing: ReturnType<Plots["begin"]> | undefined;
    const id = randomUUID().slice(0, 8);
    const l: Live = {
      id,
      workspace,
      state: { id, path: request.path, lang, phase: "building" },
      stopped: false,
      lesson: request.options?.lesson,
      stop: () => {},
      done: undefined!,
      show: new Show({
        skip: true,
        onFlood: (flood) => set({ flood }),
        onBehind: (b) => l.tty?.hold(b),
        onData: (b) => l.curves?.push(b),
      }),
    };
    const set = (change: Partial<RunState>) => {
      l.state = { ...l.state, ...change };
      on({ state: l.state });
    };
    const out = (b: Buffer, err?: boolean) => {
      l.show.push(b);
      on({ out: b, err });
    };
    l.stop = () => {
      l.stopped = true;
      abort.abort();
    };

    /** What the compiler or the linker did not find on this machine, and how it can be had. */
    const wanting = (text: string, tool?: string) => {
      const what = tool ? "=" + tool : lacks(text);
      const libs = app.use<Libs>("libs");
      // One that is misspelled, or that only Windows has, is in no library.
      if (!what || (!/^[-:=]/.test(what) && misnamed(what, request.path))) return {};
      const libraryName = libraryOf(what)?.name;
      return { library: what, libraryName, ...(libs.able ? {} : { libraryBy: libs.command(what) }) };
    };
    /** The packages it did not find. */
    const lacking = (text: string) => {
      const kind = kindOf(request.path);
      return kind ? app.use<Packages>("packages").want(kind, text, entry, dir) : {};
    };
    const run = async (): Promise<Partial<RunState>> => {
      const tables = lang === "sql" && existsSync(join(dirname(entry), "sql_runtime.py"));
      if (lang === "sql" && !tables) return sql(l, dir, entry, request, o, set, out);
      if (tables)
        request = { ...request, args: "", options: { flags: o.only && o.only[1] > o.only[0] ? o.only.join() : "" } };
      const b = await builder.build(workspace, request, abort.signal);
      const built = { buildMs: b.ms, cached: b.cached, files: b.files, problems: b.problems };
      if (!b.ok) {
        out(says(b.text));
        const n = b.problems.filter((p) => p.severity === "error").length;
        return {
          ...built,
          ...wanting(b.text, b.wants),
          ...lacking(b.text),
          ok: false,
          code: null,
          message: b.message || (n ? `Did not build: ${n} ${n === 1 ? "error" : "errors"}` : "Did not build"),
        };
      }
      const native = ["c", "cpp", "asm", "rust", "zig"].includes(lang);
      const lesson = request.options?.lesson;
      const sanitize = native ? checked(request.options) : "";
      const args = [...b.args, ...words(request.args)];
      const counting =
        counts &&
        (await app.use<Counter>("cost").wrap(
          {
            file: b.file,
            args,
            own: b.args.length - (b.args.at(-2) === "-m" ? 2 : 1),
            lang,
            path: request.path,
            cwd: b.cwd,
            dir,
            options: request.options!,
          },
          (message) => set({ message }),
        ));
      const files = new Files(dir, b.cwd);
      if (request.options?.warnings && b.text) out(says(b.text));
      if (lang === "python" && !lesson && !o.plain) {
        drawing = plots.begin(workspace, b.env ?? {}, (list) => set({ plots: list }));
        if (!counts && !watches) l.shapes = new Shapes(drawing.dir, dir, files, (shapes) => on({ shapes }));
      }
      const program = (l.program = `${request.args ?? ""}\n${readFileSync(entry, "utf8")}`);
      if (!lesson && !o.plain) l.curves = new Curves(program, (curves) => on({ curves }));
      const name = b.exe && "./" + basename(b.files[0]).replace(/\.\w+$/, "");
      const watching =
        watches &&
        (await app.use<Kernel>("kernel").wrap(
          {
            ...{ file: b.file, args, name, workspace, path: request.path, lang, cwd: b.cwd, dir },
            terminal: lesson ? [] : [request.stdin === undefined, true, true],
            env: { ...b.env, ...drawing?.env, OCSR_WORKSPACE: workspace },
          },
          (message) => set({ message }),
        ));
      const seen = counting || watching;
      // LeakSanitizer and the debugger's way of watching exclude each other; sanitized programs explain their own crashes.
      const how = await launch(seen ? seen.file : b.file, seen ? seen.args : args, {
        stdin: request.stdin,
        name: seen ? undefined : name,
        watch: native && !sanitize && !seen,
        // ThreadSanitizer keeps its notes at fixed addresses. Where the kernel scatters memory widely, it loses its way now and
        // then, and never ends.
        fixed: request.options?.fixed || !!lesson || sanitize === "thread",
        clean: !!lesson,
        exact: lesson && (lang === "c" || lang === "bash") && !builder.course(lesson) ? b.cwd : undefined,
        env: {
          ...b.env,
          ...drawing?.env,
          ...l.shapes?.env,
          ...(lesson
            ? await recorded(lesson, b.cwd, lang === "python" ? b.file : "", lang)
            : { OCSR_WORKSPACE: workspace }),
          ...(watching ? watching.env : {}),
        },
        dir,
      });
      if (l.stopped) throw new DOMException("", "AbortError");
      set({
        ...built,
        phase: "running",
        began: Date.now(),
        message: counting ? "Counting" : undefined,
        ...(watching ? { kernel: watching.id } : {}),
      });
      const exit = await new Promise<{ code: number; signal: number }>((done) => {
        if (lesson) {
          const p = pipes(how, b.cwd, {
            joined: true,
            out: (x) => out(returns(x)),
            err: () => {},
            exit: (code) => done({ code, signal: 0 }),
          });
          l.stop = () => {
            l.stopped = true;
            p.kill("SIGTERM");
          };
          return;
        }
        if (o.plain) {
          const p = pipes(how, b.cwd, {
            out: (x) => out(x),
            err: (x) => out(x, true),
            exit: (code) => done({ code, signal: 0 }),
          });
          l.stop = () => {
            l.stopped = true;
            p.kill("SIGTERM");
          };
          return;
        }
        l.tty = new Tty({
          file: how.file,
          args: how.args,
          cwd: b.cwd,
          env: how.env,
          cols: o.cols,
          rows: o.rows,
          show: l.show,
          onExit: (code, signal) => done({ code, signal }),
        });
        l.stop = () => {
          l.stopped = true;
          l.tty!.kill("SIGTERM");
        };
        if (request.stdin === undefined) {
          const look = (after: number) =>
            setTimeout(() => {
              if (!l.tty!.alive || l.state.phase !== "running") return;
              const waiting = l.tty!.asks();
              if (waiting !== !!l.state.waiting) set({ waiting });
              look(250);
            }, after).unref();
          look(60);
        }
      });
      const cost = counting ? await counting.done() : null;
      const trouble = counting && !cost ? counting.trouble() : "";
      if (trouble) out(says(trouble + "\n"));
      if (watching) await watching.done();
      const text = l.show.tape.text().toString();
      drawing?.look();
      l.shapes?.look();
      l.curves?.look();
      const drew = !!l.state.plots?.length;
      const report = how.report();
      const end = verdict(watching ? watching.report(report) : report, exit, text, files, {
        lang,
        sanitize,
        asked: l.stopped,
        drew,
        built: b.problems,
      });
      if (end.crash) l.shapes?.explain(end.crash);
      if (l.curves) runs.keep(workspace, request.path, l.state.began ?? Date.now(), !!end.ok, program, l.curves.tables);
      const more =
        lang === "make"
          ? fromText(text, files)
          : lang === "java" && end.code
            ? fromText(text, files, "javac")
            : tables
              ? fromText(text, files, "sqlite")
              : [];
      const module =
        lang === "python" && end.code
          ? // Not `sklearn.cross_validation`: sklearn is there, and has no such part any more.
            /ModuleNotFoundError: No module named '(\w+)'/.exec(text.replace(/\x1b\[[\d;]*m/g, ""))?.[1]
          : undefined;
      const pythons = app.use<Pythons>("pythons");
      const missing = module && {
        missing: module,
        ...(pythons.offers(module) ? {} : { install: pythons.command([module], dirname(entry), dir) }),
      };
      return {
        ...end,
        ...(cost ? { cost } : {}),
        ...missing,
        ...(lang === "make" && end.code ? wanting(text) : {}),
        ...(end.code ? lacking(text) : {}),
        ...(tables && more.length ? { message: "Finished, with 1 error" } : {}),
        problems: [...b.problems, ...end.problems, ...more],
      };
    };
    on({ state: l.state });
    l.done = run()
      .catch((e): Partial<RunState> => {
        if (e?.name === "AbortError") return { ok: false, code: null, message: "Stopped" };
        if (!(e instanceof Fail)) console.error(e);
        const why = full(e) ? "The disk is full." : `ocsr could not run this: ${e?.message || e}`;
        out(says((e instanceof Fail ? e.message : why) + "\n"));
        return { ok: false, code: null, message: "Could not run" };
      })
      .then((end) => {
        l.shapes?.end();
        drawing?.end();
        l.show.end();
        set({ ...end, phase: "done", flood: undefined, waiting: undefined });
        live.delete(id);
        return l.state;
      });
    live.set(id, l);
    return l;
  }

  /** The surroundings the programs of a course were recorded in: its Python first on the path, plain English, a home of their own. */
  async function recorded(lesson: string, cwd: string, own: string, lang: string): Promise<Record<string, string>> {
    const c = builder.course(lesson);
    // Only a script may want Python too, with its packages, and only it waits for them.
    const python =
      own ||
      (lang === "bash" &&
        (await builder.python(lesson).then(
          (p) => p.python,
          () => "",
        ))) ||
      which("python3") ||
      "/usr/bin/python3";
    const path = c?.path.length ? c.path : [dirname(python)];
    return {
      LANG: "C.UTF-8",
      LC_ALL: "C.UTF-8",
      TZ: "UTC",
      TERM: "dumb",
      ...c?.env,
      HOME: cwd,
      PATH: [...path, PATH].join(":"),
    };
  }

  async function sql(
    l: Live,
    dir: string,
    entry: string,
    request: RunRequest,
    o: StartOptions,
    set: (c: Partial<RunState>) => void,
    out: (b: Buffer) => void,
  ): Promise<Partial<RunState>> {
    const text = readFileSync(entry, "utf8");
    const only = o.only && o.only[1] > o.only[0] ? o.only : null;
    const code = only ? text.slice(0, only[0]).replace(/[^\n]/g, " ") + text.slice(...only) : text;
    const own = request.options?.db;
    const name = own ? `${l.workspace}:lesson` : l.workspace;
    const first = !own && !existsSync(join(dir, ".ocsr", "pg"));
    const job = {
      t: "run" as const,
      sql: code,
      cols: own ? 400 : o.cols || 80,
      cwd: dirname(entry),
      setup: request.options?.setup,
      ...(own ? { nil: "" } : {}),
    };
    l.stop = () => {
      l.stopped = true;
      pg.stop(name);
    };
    set({
      phase: "running",
      began: Date.now(),
      ...(first ? { message: "Making a PostgreSQL database for this workspace" } : {}),
    });
    const r = await (own ? pg.once(name, own, job, (t) => out(says(t))) : pg.do(name, dir, job, (t) => out(says(t))));
    if (r.t !== "done")
      return {
        ok: false,
        code: null,
        message: l.stopped ? "Stopped" : `PostgreSQL stopped: ${r.t === "broken" ? r.text : ""}`,
      };
    const at = (i: number) => {
      const before = text.slice(0, i).split("\n");
      return { line: before.length, column: before.at(-1)!.length + 1 };
    };
    const problems = r.errors.map((e): Problem => {
      const a = at(e.from);
      const b = at(e.to);
      return {
        path: l.state.path,
        ...a,
        endLine: b.line,
        endColumn: b.column,
        severity: "error",
        message: e.message + (e.detail ? `\n${e.detail}` : "") + (e.hint ? `\n${e.hint}` : ""),
        source: "postgres",
        code: e.code,
      };
    });
    const n = r.errors.length;
    const missing =
      !r.bookshop &&
      r.errors.some((e) =>
        bookshop.has(/^(?:relation|schema) "(?:\w+\.)?(\w+)" does not exist/.exec(e.message)?.[1] || ""),
      );
    return {
      ok: !n,
      code: n ? 1 : 0,
      runMs: r.ms,
      problems,
      message: n ? `Finished, with ${n} ${n === 1 ? "error" : "errors"}` : "Finished",
      ...(missing && pg.bookshop() ? { offer: "bookshop" as const } : {}),
    };
  }

  // A program that listens on a port must be gone before its next version starts, so this waits for the end.
  const stop = async (id: string) => {
    const l = live.get(id);
    if (!l) return;
    l.stop();
    await l.done;
  };
  const api: Run = {
    build: (w, r, s, t) => builder.build(w, r, s, t),
    stop,
    start: (w, r, on, o) => {
      const l = start(w, r, on, o);
      return { id: l.id, done: l.done, write: (t) => l.tty?.write(t), resize: (c, r) => l.tty?.resize(c, r) };
    },
    said: (workspace, most = 6000) => {
      const all = rooms.get(workspace)?.now?.show.tape.text().toString("utf8") ?? "";
      const plain = stripVTControlCharacters(all).replace(/\r\n/g, "\n");
      return plain.length > most ? `(only the end)\n${plain.slice(-most)}` : plain;
    },
  };
  app.offer("run", api);
  app.route("GET", "/api/run/:workspace/said", (c) => ({ text: api.said(c.params.workspace) }));
  app.onClose(() => Promise.all([...live.keys()].map(stop)));
  asm(app, builder);

  /* ── The windows of a workspace ────────────────────────────────────────── */
  type Seat = { ws: WebSocket; watching?: ReturnType<Show["watch"]> };
  type Room = { seats: Set<Seat>; now?: Live; turn: number; once: Once };
  const rooms = new Map<string, Room>();
  const room = (id: string) => {
    let r = rooms.get(id);
    if (!r) rooms.set(id, (r = { seats: new Set(), turn: 0, once: new Once() }));
    return r;
  };
  app.socket("/ws/run/:workspace", (ws, c) => {
    const id = c.params.workspace;
    try {
      spaces.dir(id);
    } catch {
      return ws.close();
    }
    const r = room(id);
    const seat: Seat = { ws };
    const all = (m: object) => {
      const s = JSON.stringify(m);
      for (const x of r.seats) x.ws.send(s);
    };
    r.seats.add(seat);
    const sit = (s: Seat) => {
      s.watching?.leave();
      s.watching = r.now?.show.watch(s.ws);
    };
    if (r.now) {
      ws.send(JSON.stringify({ state: r.now.state }));
      if (r.now.shapes) ws.send(JSON.stringify({ shapes: r.now.shapes.all }));
      if (r.now.curves) ws.send(JSON.stringify({ curves: r.now.curves.all }));
      sit(seat);
    }
    ws.on("close", () => {
      seat.watching?.leave();
      r.seats.delete(seat);
    });
    const begin = async (make: () => Live) => {
      const turn = ++r.turn;
      if (r.now) await stop(r.now.id);
      if (turn !== r.turn) return;
      try {
        r.now = make();
      } catch (e: any) {
        ws.send(JSON.stringify({ error: e.message }));
        return;
      }
      r.seats.forEach(sit);
    };
    ws.on("message", (raw) => {
      let m: any;
      try {
        m = JSON.parse(String(raw));
      } catch {
        return;
      }
      if (!r.once.take(ws, m)) return;
      const l = r.now;
      if (m.drawn) seat.watching?.drawn(m.drawn);
      else if (m.in !== undefined) l?.tty?.write(String(m.in));
      else if (m.size) l?.tty?.resize(m.size[0], m.size[1]);
      else if (m.do === "run") {
        ranHere(spaces.dir(id));
        void begin(() =>
          start(id, m.request, (e) => !("out" in e) && all(e), {
            cols: m.cols,
            rows: m.rows,
            only: m.only,
          }),
        );
      } else if (m.do === "stop") {
        r.turn++;
        l?.stop();
      }
      // Building when a file is saved makes the next run immediate and keeps its problems up to date.
      else if (m.do === "build")
        void builder.build(id, m.request).then(
          (b) => all({ built: { path: m.request.path, problems: b.problems, ok: b.ok } }),
          () => {},
        );
      else if (m.do === "bookshop" || m.do === "empty")
        void begin(() => database(id, m.do, String(m.path || ""), (e) => "state" in e && all({ state: e.state })));
    });
  });
  /** What the last run printed, as text: a lesson lays it beside what it promised. */
  app.route("GET", "/api/run/:workspace/output", (c) => {
    const l = rooms.get(c.params.workspace)?.now;
    if (!l) throw new Fail(404, "Nothing has run here yet.");
    const cwd = dirname(inside(spaces.dir(c.params.workspace), l.state.path));
    const hide: [string | RegExp, string][] = [
      [cwd + "/", ""],
      [cwd, "."],
      [/\/tmp\/ocs-run-[0-9a-f]{8}\//g, ""],
      [/\/tmp\/ocs-run-[0-9a-f]{8}/g, "."],
      ...(l.lesson ? (builder.course(l.lesson)?.masks ?? []) : []),
    ];
    return {
      id: l.id,
      path: l.state.path,
      text: hide.reduce((t, [a, b]) => t.replaceAll(a, b), l.show.tape.text().toString()),
    };
  });
  function database(workspace: string, what: "bookshop" | "empty", path: string, on: (e: RunEvent) => void): Live {
    const dir = spaces.dir(workspace);
    const id = randomUUID().slice(0, 8);
    const l: Live = {
      id,
      workspace,
      show: new Show({ skip: true }),
      stopped: false,
      stop: () => {
        l.stopped = true;
        pg.stop(workspace);
      },
      done: undefined!,
      state: {
        id,
        path,
        lang: "sql",
        phase: "running",
        began: Date.now(),
        message: what === "empty" ? "Emptying the database" : "Loading the Bookshop",
      },
    };
    const set = (s: Partial<RunState>) => {
      l.state = { ...l.state, ...s };
      on({ state: l.state });
    };
    const out = (t: string) => l.show.push(says(t));
    const go = async (): Promise<Partial<RunState>> => {
      if (what === "empty") {
        pg.empty(workspace, dir);
        out("The database of this workspace is empty.\n");
        return { ok: true, message: "Emptied" };
      }
      const script = pg.bookshop();
      if (!script) {
        out("The Bookshop's script comes with the Databases course, which is not on this machine.\n");
        return { ok: false, message: "Could not load" };
      }
      const r = await pg.do(workspace, dir, { t: "load", name: "bookshop", sql: script }, out);
      return r.t === "done"
        ? { ok: !r.errors.length, runMs: r.ms, message: r.errors.length ? "Did not load" : "Loaded" }
        : { ok: false, message: l.stopped ? "Stopped" : "PostgreSQL stopped" };
    };
    on({ state: l.state });
    l.done = go().then((s) => {
      l.show.end();
      set({ ...s, phase: "done" });
      live.delete(id);
      return l.state;
    });
    live.set(id, l);
    return l;
  }
}

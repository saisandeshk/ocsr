// The time machine: runs a program once and sends everything it did to the window, which can then move through it.
import { readFileSync } from "node:fs";
import { basename, dirname, extname, join } from "node:path";
import type { ChildProcess } from "node:child_process";
import type { WebSocket } from "ws";
import { langOf } from "../../../shared/syntax.ts";
import { traced, type Ask, type Tell } from "../../../shared/trace/protocol.ts";
import type { App } from "../../app.ts";
import { Fail } from "../../http.ts";
import type { Pythons, Start } from "../../python.ts";
import { ranHere } from "../../ran.ts";
import { build, NotBuilt, which, type Built } from "../debug/build.ts";
import type { Trial } from "../practice/index.ts";
import { linked } from "../run/build.ts";
import { words } from "../run/guard.ts";
import type { Workspaces } from "../workspaces.ts";
import { flagsFor, packets, recordNative, TraceError } from "./native.ts";
import { lines, recordPython, textOf } from "./python.ts";
import type { End } from "./start.ts";

type Recorder = { process: ChildProcess; ended: Promise<End>; more: () => void; stop: () => void };
const STEPS = 50_000;
const PYTHON_STEPS = 20_000;

export default function (app: App) {
  const spaces = app.use<Workspaces>("workspaces");
  const running = new Set<Recorder>();
  const tools = {
    linked: (systems: Iterable<string>) => linked(app, systems),
    zig: async () =>
      which("zig") ??
      (await app.use("tools").ensure?.("zig"))?.path ??
      Promise.reject(new Fail(400, "Zig is not installed on this machine.")),
  };

  async function record(
    ws: WebSocket,
    id: string,
    m: Ask & { do: "record" },
    current: () => boolean,
  ): Promise<Recorder | undefined> {
    const r = m.request;
    const dir = spaces.dir(id);
    const lang = langOf(r.path);
    const say = (m: Tell) => {
      if (current() && ws.readyState === 1) ws.send(JSON.stringify(m));
    };
    if (!traced.has(lang)) throw new Fail(400, "The time machine records C, C++, Rust, Zig and Python.");
    say({ say: "building", path: r.path });
    // One of its tests: the same program, with the input, the folder or the call that the test gives it.
    const t: Trial | undefined = m.test && (await app.use("practice").trial(id, r.path, m.test.id, m.test.cases));
    const args = words(t?.kind === "program" ? t.args : r.args);
    const stdin = (t?.kind === "program" ? t.stdin : r.stdin) ?? "";
    const place = t?.kind === "program" ? t.cwd : undefined;
    if (!current()) return void t?.end();
    let begun = false;
    try {
      let recorder: Recorder;
      let source: NodeJS.ReadableStream;
      let problem = () => "";
      let rest = () => "";
      const send = (d: string | Buffer) => {
        if (!current() || ws.readyState !== 1) return;
        ws.send(d);
        // A slow line must not fill the memory: the program waits until the window has caught up.
        if (ws.bufferedAmount > 8 << 20) {
          source.pause();
          const t = setInterval(() => {
            if (ws.bufferedAmount > 1 << 20 && ws.readyState === 1) return;
            clearInterval(t);
            source.resume();
          }, 30);
        }
      };
      if (lang === "python") {
        const file = join(dir, r.path);
        const {
          python,
          env,
          package: of,
        }: Start = t?.kind === "pytest" ? t : await app.use<Pythons>("pythons").start(file, dir);
        if (!current()) return;
        const p = await recordPython({
          python,
          env: { ...env, ...(of ? { OCSR_PACKAGE: of } : {}) },
          dir,
          path: r.path,
          args,
          stdin,
          limit: PYTHON_STEPS,
          cwd: place,
          test: t?.kind === "pytest" ? t : undefined,
        });
        if (!current()) return void p.stop();
        say({ say: "python", path: r.path, sources: { [r.path]: readFileSync(file, "utf8") } });
        let said = "";
        p.process.stderr?.on("data", (d) => (said = (said + d).slice(-2000)));
        problem = () => said.trim();
        const state = { rest: "" };
        p.data.setEncoding("utf8");
        p.data.on("data", (d: string) => {
          for (const text of lines(state, d)) send(JSON.stringify({ say: "lines", text } satisfies Tell));
        });
        rest = p.rest;
        recorder = p;
        source = p.data;
      } else {
        const { sanitize: _, opt: __, ...options } = r.options ?? {};
        options.flags = flagsFor(lang, options.flags);
        const built: Built =
          t?.kind === "built"
            ? { kind: "native", lang, program: t.exe, args: "", cwd: t.cwd, files: [], env: t.env }
            : await build(id, dir, { ...r, args: "", options }, tools);
        if (!current()) return;
        if (built.kind !== "native") throw new Fail(400, "This program cannot be recorded.");
        const p = await recordNative({
          exe: built.program,
          name: "./" + basename(r.path, extname(r.path)),
          dir,
          cwd: place ?? built.cwd,
          args: [...words(built.args), ...args],
          stdin,
          limit: STEPS,
          env: built.env,
        });
        problem = p.problem;
        if (!current()) return void p.stop();
        say({ say: "native", path: r.path, program: p.program, sources: textOf(dir, p.program.files) });
        const state = { rest: Buffer.alloc(0) };
        p.process.stdout!.on("data", (d: Buffer) => {
          const all = [...packets(state, d)];
          if (all.length) send(all.length === 1 ? all[0] : Buffer.concat(all));
        });
        recorder = p;
        source = p.process.stdout!;
      }
      running.add(recorder);
      recorder.process.on("error", (e) => say({ say: "failed", message: e.message }));
      void recorder.ended.then((how) => {
        running.delete(recorder);
        t?.end();
        const text = rest();
        if (text) say({ say: "lines", text });
        say({ say: "end", ...how, problem: problem() || undefined });
      });
      begun = true;
      return recorder;
    } finally {
      if (!begun) t?.end();
    }
  }

  app.socket("/ws/trace/:workspace", (ws, c) => {
    const id = c.params.workspace;
    let turn = 0;
    let now: Recorder | undefined;
    const stop = () => {
      now?.stop();
      now = undefined;
    };
    ws.on("message", async (d) => {
      let m: Ask;
      try {
        m = JSON.parse(String(d));
      } catch {
        return;
      }
      if (m.do === "more") return now?.more();
      stop();
      const mine = ++turn;
      if (m.do !== "record") return;
      try {
        ranHere(spaces.dir(id));
        const r = await record(ws, id, m, () => mine === turn && ws.readyState === 1);
        if (mine === turn) now = r;
        else r?.stop();
      } catch (e: any) {
        if (mine !== turn || ws.readyState !== 1) return;
        if (!(e instanceof Fail || e instanceof NotBuilt || e instanceof TraceError)) console.error(e);
        const log =
          e instanceof NotBuilt
            ? e.output.replaceAll(spaces.dir(id) + "/", "")
            : e instanceof TraceError
              ? e.log
              : undefined;
        ws.send(
          JSON.stringify({ say: "failed", message: e.message || "It could not be recorded.", log } satisfies Tell),
        );
      }
    });
    ws.on("close", () => {
      turn++;
      stop();
    });
  });
  app.onClose(() => {
    for (const r of running) r.stop();
  });
}

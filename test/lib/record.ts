// Records a program from its source text, without a server or a browser, and gives back its timeline.
import { existsSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { basename, dirname, join } from "node:path";
import { NativeTimeline } from "../../shared/trace/native.ts";
import { langOf } from "../../shared/syntax.ts";
import type { Program } from "../../shared/trace/program.ts";
import type { State, Timeline, Value } from "../../shared/trace/timeline.ts";
import { scratch } from "./scratch.ts";
// The server reads where its cache is when it is loaded, so that has to be settled first.
process.env.OCSR_CACHE = process.env.OCSR_TEST_CACHE || join(homedir(), ".cache/ocsr-work/cache");
process.env.OCSR_HOME = join(tmpdir(), "ocsr-trace-home");
const { flagsFor, packets, recordNative } = await import("../../server/modules/trace/native.ts");
const { build, which } = await import("../../server/modules/debug/build.ts");
const { alone } = await import("../../server/modules/practice/unit.ts");
const kept = join(process.env.OCSR_CACHE, "tools/zig/0.17.1/zig");
/** The Zig that is here, if one is. */
export const zig = which("zig") ?? (existsSync(kept) ? kept : "");

/** The programs built here belong to nobody's workspace, and go when the tests end. */
const mine = "tests-" + process.pid;
process.on("exit", () => rmSync(join(process.env.OCSR_CACHE!, "debug", mine), { recursive: true, force: true }));

export type Recording = {
  t: NativeTimeline;
  program: Program;
  dir: string;
  exe: string;
  env: Record<string, string>;
  ms: number;
  bytes: number;
  problem: string;
};
export async function record(
  files: Record<string, string>,
  o: {
    main?: string;
    stdin?: string;
    args?: string[];
    limit?: number;
    options?: Record<string, any>;
    more?: number;
    dir?: string;
    env?: Record<string, string>;
    /** Build with the flags as they are, also those the time machine leaves out. */
    exact?: boolean;
    /** What the program is told it is called. */
    name?: string;
    /** It is built already. */
    exe?: string;
    /** How long it may take, in ms: a program that is wrong on purpose may wait for ever. */
    most?: number;
  } = {},
): Promise<Recording> {
  const dir = o.dir ?? scratch("ocsr-trace");
  for (const [name, text] of Object.entries(files)) {
    mkdirSync(dirname(join(dir, name)), { recursive: true });
    writeFileSync(join(dir, name), text);
  }
  const main = o.main ?? Object.keys(files)[0];
  const built = o.exe
    ? { program: o.exe, env: {} }
    : await build(
        join(mine, basename(dir)),
        dir,
        {
          path: main,
          options: { ...o.options, flags: o.exact ? o.options?.flags : flagsFor(langOf(main) ?? "", o.options?.flags) },
        },
        { python: async () => "python3", zig: async () => zig },
      );
  const exe = built.program;
  const env = { ...built.env, ...o.env };
  const from = performance.now();
  const r = await recordNative({ exe, name: o.name, dir, stdin: o.stdin, args: o.args, limit: o.limit, env });
  const t = new NativeTimeline(r.program, files);
  const state = { rest: Buffer.alloc(0) };
  let bytes = 0;
  let more = o.more ?? 0;
  const late = o.most && setTimeout(() => r.stop(), o.most);
  await new Promise<void>((done, fail) => {
    r.process.stdout!.on("data", (d: Buffer) => {
      bytes += d.length;
      try {
        for (const p of packets(state, d)) t.add(p);
      } catch (e) {
        fail(e as Error);
        r.stop();
      }
      if (t.paused) {
        if (more-- > 0) {
          t.paused = false;
          r.more();
        } else r.stop();
      }
    });
    void r.ended.then((how) => {
      if (how.why) t.broke(how.why);
      done();
    });
  });
  if (late) clearTimeout(late);
  return { t, program: r.program, dir, exe, env, ms: performance.now() - from, bytes, problem: r.problem() };
}

/** Builds one of the tests in the file `tests`, for the reader's `files`, the way the app does it to record that test. */
export async function tested(tests: string, id: string, files: Record<string, string>) {
  const dir = scratch("ocsr-tested");
  for (const [name, text] of Object.entries(files)) writeFileSync(join(dir, name), text);
  const t = await alone(tests, id, { dir, path: Object.keys(files)[0], signal: new AbortController().signal });
  if ("exe" in t) return { dir, exe: t.exe as string, env: t.env, end: t.end };
  t.end();
  throw new Error("It does not build: " + t.broken);
}

/** Records a Python program from its source text. */
export async function recordPy(
  files: Record<string, string>,
  o: { main?: string; stdin?: string; args?: string[]; limit?: number; python?: string } = {},
) {
  const { recordPython, lines } = await import("../../server/modules/trace/python.ts");
  const { ObjectTimeline } = await import("../../shared/trace/objects.ts");
  const dir = scratch("ocsr-trace");
  for (const [name, text] of Object.entries(files)) {
    mkdirSync(dirname(join(dir, name)), { recursive: true });
    writeFileSync(join(dir, name), text);
  }
  const from = performance.now();
  const t = new ObjectTimeline(files);
  const r = await recordPython({
    python: o.python ?? "python3",
    dir,
    path: o.main ?? Object.keys(files)[0],
    args: o.args,
    stdin: o.stdin,
    limit: o.limit,
  });
  const state = { rest: "" };
  let bytes = 0;
  let begun = 0;
  await new Promise<void>((done) => {
    r.data.setEncoding("utf8");
    r.data.on("data", (d: string) => {
      begun ||= performance.now() - from;
      bytes += d.length;
      for (const text of lines(state, d)) t.add(text);
      if (t.paused) r.stop();
    });
    void r.ended.then((how) => {
      t.add(r.rest());
      if (how.why) t.broke(how.why);
      else if (!t.paused) t.end(how.code, how.signal);
      done();
    });
  });
  return { t, dir, ms: performance.now() - from, begun, bytes };
}

/** Finds "q.c.r", "m[1][2]" or "p->next" in what a state shows. */
export function find(s: State, path: string, frame = 0): Value | undefined {
  const parts = path
    .replace(/^\w+::/, "")
    .replaceAll("->", ".")
    .replace(/\[('?\w+'?)\]/g, ".$1")
    .split(".");
  const follow = (v: Value | undefined) =>
    v?.kind === "pointer" && v.to?.id ? s.objects.find((o) => o.id === v.to!.id)?.value : v;
  let v = s.frames[frame]?.vars.find((x) => x.name === parts[0]) ?? s.globals.find((x) => x.name === parts[0]);
  for (const p of parts.slice(1)) {
    const o = follow(v);
    const x = o?.items?.find((x) => x.name === p);
    v = x?.kind === "table" && x.items?.length === 2 ? x.items[1] : x;
  }
  return v;
}
const same = (v: Value, printed: string) =>
  v.text === printed ||
  (/^(const )?float\b/.test(v.type) && Math.fround(Number(v.text)) === Math.fround(Number(printed))) ||
  (/e[+-]?\d{3,}$/.test(printed) && v.text === printed.replace(/e\+?/, "e+")) ||
  String(v.num) === printed ||
  (/^[-+]?[.\d]/.test(printed) && Object.is(Number(v.text), Number(printed)));
/** Programs print "@name=value" for their own variables; at that moment the recording has to show the same. Names that are not places, such as calls, are left out. */
export function check(t: Timeline) {
  let equal = 0;
  let rest = "";
  const different: string[] = [];
  for (const o of t.printedBefore(Infinity)) {
    const lines = (rest + o.text).split("\n");
    rest = lines.pop()!;
    for (const line of lines) {
      const m = /^@([^=]+)=(.*)$/.exec(line);
      if (!m || /[()*]| - |size/.test(m[1])) continue;
      const s = t.state(o.step - 1);
      const v = find(s, m[1]);
      if (v && same(v, m[2])) equal++;
      else
        different.push(
          `line ${s.line}: ${m[1]} ${v ? `shows ${v.text} (${v.type})` : "is not shown"}, printed ${m[2]}`,
        );
    }
  }
  return { equal, different };
}
export const show = (s: State) =>
  s.frames
    .map(
      (f) =>
        `${f.name}:${f.line} ${f.vars.map((v) => `${v.name}=${v.set || v.items ? v.text : "?"}`).join(" ")}${f.result ? ` returns ${f.result}` : ""}`,
    )
    .join(" | ") + (s.returned ? ` [${s.returned.name} returned ${s.returned.text}]` : "");

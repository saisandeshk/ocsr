// What the desk finds out about an answer to a problem with cases (TrenTorch's DSA sheet) beside its tests: the smallest input on which
// it goes wrong (smallest.py), and how it does on inputs of the reader's own (own.py). Both hold it against the problem's own solution.
import { spawn } from "node:child_process";
import { copyFileSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import type { Checked, Growth, OwnCase, Result } from "../../../shared/practice.ts";
import { wipe } from "../../plain.ts";
import { picture } from "../content/examples.ts";
import type { Judging } from "../content/problem.ts";
import { CALM, launch } from "../run/guard.ts";
import { grown, type Measured } from "./growth.ts";
import { ended } from "./unit.ts";

/** The answer to be judged. `path`: the reader's file, here and in the workspace. */
export type Answer = {
  python: string;
  /** Folders with more modules of the project. */ above: string[];
  file: string;
  path: string;
  judging: Judging;
  signal: AbortSignal;
};
type Told = {
  how: "right" | "wrong" | "error" | "endless" | "none";
  call?: string;
  want?: unknown;
  wanted?: string;
  got?: unknown;
  gave?: string;
  error?: string | null;
  message?: string | null;
  line?: number | null;
  printed?: string | null;
  why?: string[];
  input?: Record<string, unknown>;
  text?: string;
  ms?: number;
};

/** Asks one of the programs here, in the box and with the memory of every other run, and gives what it says line by line. */
async function ask<T>(script: string, a: Answer, more: object, most: number): Promise<T[]> {
  const { problem, runtime, solution, brute, name, limit } = a.judging;
  const stdin = JSON.stringify({
    path: a.file,
    above: a.above,
    problem,
    runtime,
    solution,
    brute,
    name,
    limit,
    ...more,
  });
  const l = await launch(a.python, ["-I", join(import.meta.dirname, script)], {
    stdin,
    dir: dirname(a.file),
    env: { PYTHONDONTWRITEBYTECODE: "1", MPLBACKEND: "Agg", ...CALM },
  });
  return new Promise((done) => {
    const p = spawn(l.file, l.args, {
      cwd: dirname(a.file),
      env: l.env,
      detached: true,
      stdio: ["ignore", "pipe", "ignore"],
    });
    let said = "";
    const stop = () => ended(p);
    const timer = setTimeout(stop, most);
    if (a.signal.aborted) stop();
    a.signal.addEventListener("abort", stop);
    p.stdout.setEncoding("utf8").on("data", (d) => {
      said += d;
      if (said.length > 4 << 20) stop();
    });
    p.on("error", () => {});
    p.on("close", () => {
      clearTimeout(timer);
      a.signal.removeEventListener("abort", stop);
      l.report();
      done(
        said.split("\n").flatMap((x) => {
          try {
            return [JSON.parse(x) as T];
          } catch {
            return []; // it was stopped in the middle of a line
          }
        }),
      );
    });
  });
}

function resultOf(t: Told, id: string, name: string, a: Answer): Result {
  if (t.how === "none") return { id, name, ok: null, message: t.message ?? undefined };
  const { problem } = a.judging;
  const drawn =
    t.input &&
    picture(a.judging.name, problem.function, t.input, [
      { value: t.want, label: "right", as: "ok" },
      ...(t.got === undefined ? [] : [{ value: t.got, label: "yours", as: "bad" as const }]),
    ]);
  return {
    id,
    name,
    ok: t.how === "right",
    ms: t.ms,
    call: t.call,
    got: t.how === "right" ? t.wanted : t.gave,
    want: t.wanted,
    error: t.error ?? undefined,
    message: t.message ?? undefined,
    out: t.printed ?? undefined,
    own: t.line ? { path: a.path, line: t.line } : undefined,
    why: t.why?.length ? t.why : undefined,
    given: t.input && { input: t.input, text: t.text!, drawn: drawn || undefined },
  };
}

/** An answer that is right and only too slow has no smallest input on which it goes wrong. One that was stopped may never end. */
const isSlow = (t: Result) =>
  /^(The answer is right, but|Right answer, but|Skipped: |Time limit exceeded)/.test(t.message ?? "");
const halted = (t: Result) => /^Stopped after/.test(t.message ?? "");
/** Deep in itself on a large input only, where Python gives up. On small ones it is right. */
const deep = (t: Result, { problem }: Judging) =>
  t.error === "RecursionError" && !!problem.cases.find((c) => c.id === caseOf(t))?.perf;
const failing = (r: Checked) => r.results.filter((t) => t.ok === false);
type Found = { result: Result; endless: boolean } | null;
async function smallest(a: Answer, failing: string[]): Promise<Found> {
  const [r] = await ask<{ found?: Told }>("smallest.py", a, { failing, budget: 2 }, 6000);
  return r?.found
    ? {
        result: resultOf(r.found, "smallest", "The smallest input that goes wrong", a),
        endless: r.found.how === "endless",
      }
    : null;
}
async function owned(a: Answer, list: OwnCase[]): Promise<Result[]> {
  if (!list.length) return [];
  const all = await ask<Told>("own.py", a, { cases: list.map((c) => c.args ?? "") }, 12_000);
  return list.map((c, i) => {
    const name = c.name || `Your case ${i + 1}`;
    return all[i]
      ? resultOf(all[i], `own-${i}`, name, a)
      : { id: `own-${i}`, name, ok: null, message: "It was not run: the ones before it took too long." };
  });
}

const python = (v: unknown): string =>
  v === null
    ? "None"
    : typeof v === "boolean"
      ? v
        ? "True"
        : "False"
      : Array.isArray(v)
        ? `[${v.map(python).join(", ")}]`
        : JSON.stringify(v);
const count = (n: number) => n.toLocaleString("en");
/** What a parameter of a test holds. Of a large one its size says more than its first thousand numbers. */
function holds(kind: string, v: any): string {
  const { n, rows, cols, count: some } = v?.$gen ?? {};
  const nodes = /Node/.test(kind);
  if (rows) return `${count(rows)} rows of ${count(cols)}`;
  if (v?.$gen) return n || some ? `${count(n ?? some)} ${nodes ? "nodes" : "long"}` : "a large one";
  const of = nodes && Array.isArray(v?.values) ? v.values : v;
  const all =
    (kind === "ListNode" && of.length ? of.join(" -> ") : python(of)) +
    (v?.cycle >= 0 ? `, and the last points back at position ${v.cycle}` : "");
  return all.length > 400 ? `${count(of.length)} long, ${all.slice(0, 60)} …` : all;
}
/** The call of a test as one would type it, with what does not fit into a line, and lists and trees, below it. */
function callOf({ problem: { function: f, cases } }: Judging, id: string): string | undefined {
  const input = cases.find((c) => c.id === id)?.input;
  if (!input) return;
  const below = f.params.filter(
    (p) => /Node/.test(p.type) || input[p.name]?.$gen || python(input[p.name]).length > 400,
  );
  return [
    `${f.name}(${f.params.map((p) => (below.includes(p) ? p.name : python(input[p.name]))).join(", ")})`,
    ...below.map((p) => `${p.name} = ${holds(p.type, input[p.name])}`),
  ].join("\n");
}
const caseOf = (t: Result) => /\[(.*)\]$/.exec(t.id)?.[1] ?? "";
const address = (s?: string | null) => / object at 0x/.test(s ?? "");
/** A test of the sheet, in words that say something: the runtime makes nodes of lists and trees, and Python writes where they lie. */
function readable(t: Result, a: Answer): Result {
  const call = callOf(a.judging, caseOf(t)) ?? (address(t.call) ? undefined : t.call);
  const name = t.name.replace(/^Perf (?=\d)/, "Large input ");
  const why = deep(t, a.judging)
    ? [
        "It calls itself about a thousand times deep, and there Python stops it. A loop has no such limit, and neither has a list of what is still to be done.",
      ]
    : isSlow(t) && (t.out?.length ?? 0) > 1000
      ? ["It prints on the way, and that takes time too. Take the `print` out before you look for anything else."]
      : undefined;
  const out = { ...t, name, call, why, returned: address(t.returned) ? undefined : t.returned };
  // One of many random inputs. The call holds it already, and what came back belongs beside that.
  const [, at, of, gave] =
    /^Wrong answer on random case (\d+) of (\d+)\.\nInput: [^]*\nGot: ([^]*)$/.exec(t.message ?? "") ?? [];
  if (!at || !call) return out;
  return { ...out, message: `Wrong on the random input ${at} of ${of}.`, returned: said(gave) };
}
function said(json: string) {
  try {
    return python(JSON.parse(json));
  } catch {
    return json; // it was too long, and ends in the middle
  }
}

/** The tests of a problem, with what helps more than they do before them. The search for the smallest input runs beside them. It begins
 *  at the first that fails, or when one of them takes long: a loop without end would hold up each of them for seconds. */
export async function judged(
  a: Answer,
  own: OwnCase[],
  tests: (signal: AbortSignal, seen: (t?: Result) => void) => Promise<Checked>,
): Promise<Checked> {
  const stop = new AbortController();
  const quit = new AbortController();
  const searcher = { ...a, signal: AbortSignal.any([a.signal, quit.signal]) };
  let search: Promise<Found> | undefined;
  let running = false;
  let known = "";
  let late = false;
  // An answer that is wrong on a small input is not worth trying on a large one, and those are what takes long.
  let count = 0;
  let wrong = false;
  const { cases } = a.judging.problem;
  let timer: NodeJS.Timeout | undefined;
  const seek = (failing: string[]) => {
    running = true;
    const mine: Promise<Found> = (search ?? Promise.resolve(null)).then(async (f) => f ?? smallest(searcher, failing));
    search = mine;
    void mine.then((f) => {
      if (search !== mine) return;
      running = false;
      if (f?.endless || late) stop.abort();
    });
  };
  const tried = owned(a, own);
  // A loop outside of the function does not even let the tests begin.
  timer = setTimeout(seek, 3000, []);
  const r = await tests(AbortSignal.any([a.signal, stop.signal]), (t) => {
    clearTimeout(timer);
    if (!search) timer = setTimeout(seek, 700, []);
    if (t) count++;
    if (t?.ok === false && !cases[count - 1]?.perf && !isSlow(t) && !halted(t)) wrong = true;
    if (wrong && cases[count]?.perf) stop.abort();
    if (t?.ok !== false || isSlow(t)) return;
    if (halted(t)) late = true;
    if (halted(t) ? !search : !known) seek([(known = caseOf(t))]);
    else if (late && !running) stop.abort();
  });
  clearTimeout(timer);
  // What passes, or is right and too slow, is not to wait for a search that began because it took long.
  if (!stop.signal.aborted && r.results.every((t) => t.ok !== false || isSlow(t))) quit.abort();
  const found = (!quit.signal.aborted && (await search)) || null;
  const mine = await tried;
  const left = r.total - r.results.length;
  const rest = r.results.map((t) => readable(t, a));
  // Where there is an endless loop, a faster way is not what it wants.
  if (found?.endless)
    for (const t of rest.filter(halted))
      t.message = t.message!.replace(/\. .*/, ". On the input above it does not come to an end either.");
  const results = [...(found ? [found.result] : []), ...mine, ...rest];
  if (stop.signal.aborted && left > 0) {
    const [one, more] =
      wrong && cases.slice(-left).every((c) => c.perf)
        ? ["One large input", "large inputs"]
        : ["One more test", "more tests"];
    results.push({
      id: "rest",
      name: left === 1 ? one : `${left} ${more}`,
      ok: null,
      message:
        wrong && !late
          ? "Not run: the answer is wrong on smaller ones already."
          : found?.endless
            ? "Not run: on the input above it was still going when it was stopped."
            : "Not run, because the one before took too long already.",
    });
  }
  const sized = a.judging.problem.cases.some(
    (c) =>
      Object.values(c.input ?? {}).some((v: any) => v?.$gen) ||
      (c.perf && Object.values(c.input ?? {}).every((v) => typeof v === "number")),
  );
  return {
    ...r,
    ...(sized &&
    !r.broken &&
    results.length &&
    failing({ ...r, results }).every((t) => isSlow(t) || halted(t) || deep(t, a.judging))
      ? { grows: true }
      : {}),
    results,
    passed: r.passed + mine.filter((t) => t.ok).length,
    total: r.total + mine.filter((t) => t.ok !== null).length,
  };
}

/** How the time of an answer grows, once its check has said that it is right. */
export async function growth(a: Answer, r: Checked, code: string): Promise<Growth | null> {
  const slow = failing(r);
  const [m] = await ask<Measured>("growth.py", a, { failing: slow.map(caseOf) }, 9000);
  return m?.points ? grown(m, a.judging, code, a.path, slow.length > 0) : null;
}

/** One input as a test by itself, in a folder that is gone afterwards. */
export function single(judging: Judging, file: string, input: Record<string, unknown>) {
  const folder = mkdtempSync(join(tmpdir(), "ocsr-one-"));
  copyFileSync(join(import.meta.dirname, "one.py"), join(folder, "test_one.py"));
  const { problem, runtime } = judging;
  writeFileSync(
    join(folder, "one.json"),
    JSON.stringify({ path: file, input, runtime, problem: { function: problem.function } }),
  );
  return { folder, id: "test_one.py::test_one", end: () => wipe(folder) };
}

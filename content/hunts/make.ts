// Makes made.jsonl: programs with one mistake, out of the solutions of TrenTorch's problems, which are right. Where a problem was worked
// over for this desk (content/problems), our solution is taken, and its tests.
//
//   node content/hunts/make.ts [CACHE]              tries what has not been tried yet, and writes the file
//   node content/hunts/make.ts [CACHE] --choose     only chooses again, from what was tried before
//
// CACHE is where the desk keeps its tools and its material, ~/.cache/ocsr unless said otherwise.
//
// mutate.py proposes changes that look like mistakes people make. Each is put into the solution, the tests of the problem run on it,
// and it is of use when some of them notice, when it comes to an end, and when it does not simply crash. Of those the most instructive
// one stays for each problem, or two in a longer program. The solutions belong to TrenTorch, so the file only holds what it takes to
// make a mistake again: the hash of the solution it belongs to, the place, and the old and the new piece.
//
// It takes an hour or so with four processes, and less with more of them (PROCESSES=12). What was tried is kept in <cache>/hunts.jsonl,
// so it can be stopped and goes on later.
import { spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { appendFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { createInterface } from "node:readline";
import { cache as usual, root } from "../../server/config.ts";
import { Library } from "../../server/modules/content/library.ts";
import { problemDoc, solutionsOf } from "../../server/modules/content/problem.ts";

const cache = process.argv.slice(2).find((a) => !a.startsWith("--")) ?? usual;
const PROCESSES = Number(process.env.PROCESSES) || 4;
/** Seconds that all tests of a problem may take, megabytes they may hold, and how many changes of one program are tried. */
const LIMIT = 10;
const MOST = 1500;
const TRIES = 18;
const MOST_OF_A_KIND = 90;

export type Change = { kind: string; at: number; old: string; new: string; says: string; worth: number };
type Tried = {
  key: string;
  ref: string;
  /** Tests that noticed, those among them that only saw it crash, and all there are. */ bad: number;
  crash: number;
  total: number;
  ms: number;
  /** It did not come to an end, or was only too slow. */ late?: boolean;
};
type Problem = { ref: string; text: string; files: { path: string; text: string }[] };

const sha = (s: string) => createHash("sha256").update(s).digest("hex");
const keyOf = (text: string, c: Change) => sha(`${sha(text)} ${c.at} ${c.old}\0${c.new}`).slice(0, 16);
/** A number that is always the same for a text: what looks like chance here is not. */
const dice = (s: string) => parseInt(sha(s).slice(0, 8), 16) / 2 ** 32;
const code = (text: string) =>
  text
    .replace(/"""[\s\S]*?"""/g, "")
    .split("\n")
    .filter((l) => l.trim() && !/^\s*#|^(import|from)\s/.test(l));

/** Whether it is a program one can read: long enough to look for something in it, and not written to save lines. */
export function readable(text: string) {
  const l = code(text);
  return l.length >= 6 && l.length <= 90 && !l.some((x) => x.length > 118 || /;|^\s*\w+=\S.*[^=!<>]=\S/.test(x));
}

async function problems(): Promise<Problem[]> {
  const lib = new Library(cache);
  const t = lib.index.trentorch;
  const tree = lib.trees.trentorch;
  if (!t || !tree) throw new Error("TrenTorch is not on this machine.");
  const out: Problem[] = [];
  const solutions = solutionsOf(Object.values(t.problems), tree, lib.own);
  for (const p of Object.values(t.problems)) {
    if (p.kind === "sql" || p.better) continue; // one line each, most of them, and what is asked for elsewhere
    const text = solutions.get(p.ref);
    if (!text || !readable(text)) continue;
    const d = await problemDoc(t, p, tree, lib.own, []);
    out.push({ ref: p.ref, text, files: (d.files ?? []).filter((f) => f.role === "tests") });
  }
  return out;
}

/** What mutate.py proposes for each. */
function propose(python: string, all: Problem[]): Promise<Map<string, Change[]>> {
  const p = spawn(python, [join(import.meta.dirname, "mutate.py")], { stdio: ["pipe", "pipe", "inherit"] });
  const out = new Map<string, Change[]>();
  createInterface({ input: p.stdout }).on("line", (l) => {
    const { ref, made } = JSON.parse(l);
    out.set(ref, made);
  });
  for (const { ref, text } of all) p.stdin.write(JSON.stringify({ ref, text }) + "\n");
  p.stdin.end();
  return new Promise((done, fail) =>
    p.on("close", (c) => (c ? fail(new Error("mutate.py did not come to its end.")) : done(out))),
  );
}
/** The ones worth trying: the best of each kind first, so that a program full of pairs is not tried with mixed up names alone. */
export function worthTrying(ref: string, all: Change[]) {
  const seen = new Map<string, number>();
  return all
    .map((c) => ({ c, by: c.worth + dice(ref + c.at + c.new) }))
    .sort((a, b) => b.by - a.by)
    .map((x) => {
      const n = seen.get(x.c.kind) ?? 0;
      seen.set(x.c.kind, n + 1);
      return { ...x, by: x.by - n * (x.c.kind === "wrong-name" ? 1 : 0.6) };
    })
    .sort((a, b) => b.by - a.by)
    .slice(0, TRIES)
    .map((x) => x.c);
}

/** Runs the tests of a problem on a text, all in one Python that keeps pytest and numpy loaded (practice/pytester.py). */
class Tests {
  private p;
  private jobs = new Map<string, (m: any) => void>();
  private n = 0;
  constructor(python: string) {
    this.p = spawn(python, ["-u", join(root, "server/modules/practice/pytester.py")], {
      stdio: ["pipe", "pipe", "ignore"],
      env: { ...process.env, PYTHONDONTWRITEBYTECODE: "1", MPLBACKEND: "Agg", OMP_NUM_THREADS: "1" },
    });
    createInterface({ input: this.p.stdout! }).on("line", (l) => {
      const m = JSON.parse(l);
      this.jobs.get(m.id)?.(m);
    });
  }
  run(dir: string): Promise<Omit<Tried, "key" | "ref">> {
    const id = String(this.n++);
    const o = { bad: 0, crash: 0, total: 0, ms: 0 };
    return new Promise((done) => {
      this.jobs.set(id, (m) => {
        if (m.broken) o.bad = o.crash = o.total = 1;
        if (m.test) {
          o.total++;
          if (m.test.ok === false) {
            o.bad++;
            if (m.test.error) o.crash++;
            if (/This problem allows/.test(m.test.message ?? "")) Object.assign(o, { late: true });
          }
        }
        if (m.done === undefined) return;
        this.jobs.delete(id);
        done({ ...o, ms: Math.round(m.ms ?? 0), ...(m.done === -1 ? { late: true } : {}) });
      });
      const ask = { id, dir, files: ["tests.py"], own: ["solution.py"], limit: LIMIT, above: [], top: dir };
      this.p.stdin!.write(JSON.stringify({ ...ask, most: MOST << 10 }) + "\n");
    });
  }
  end() {
    this.p.stdin!.end();
  }
}

/** How good a hunt a change makes: 0 is none. */
export function worth(c: Change, t: Tried) {
  if (t.late || !t.bad || t.ms > 6000) return 0;
  const share = t.bad / t.total;
  const crash = t.crash / t.bad;
  if (crash === 1 && share > 0.34) return 0; // it falls over wherever one looks: the message says the line
  // Where some tests still pass, those that do not are a clue.
  return c.worth * (share === 1 ? 0.55 : share > 0.75 ? 0.8 : 1) * (1 - 0.5 * crash);
}
/** Whether places of an array that was never filled are left as they were: then what comes out is chance. */
const chance = (text: string, c: Change) =>
  /np\.empty(_like)?\(/.test(text) &&
  /^(outside|stops-early|starts-late|forgets-a-case|continue|and-or|edge|asks-too-little|overwrites)$/.test(c.kind);
/** 1 to 3: how long one may look for it. */
export function level(text: string, t: Tried) {
  const long = code(text).length;
  const n = (long <= 12 ? 0 : long <= 26 ? 1 : 2) + (t.bad / t.total <= 0.3 ? 1 : 0) - (t.crash ? 0.5 : 0);
  return n < 1 ? 1 : n < 2 ? 2 : 3;
}

async function main() {
  const python = join(cache, "tools/python/desk/bin/python");
  const log = join(cache, "hunts.jsonl");
  const all = await problems();
  const made = await propose(python, all);
  const known = new Map<string, Tried>();
  if (existsSync(log))
    for (const l of readFileSync(log, "utf8").split("\n").filter(Boolean)) {
      const t = JSON.parse(l) as Tried;
      known.set(t.key, t);
    }
  if (!process.argv.includes("--choose")) {
    const tests = new Tests(python);
    const queue = [...all];
    let done = 0;
    const work = async () => {
      const dir = mkdtempSync(join(tmpdir(), "ocsr-hunts-"));
      for (let p = queue.shift(); p; p = queue.shift()) {
        const right: Change = { kind: "", at: 0, old: "", new: "", says: "", worth: 0 };
        const list = [right, ...worthTrying(p.ref, made.get(p.ref) ?? [])].filter((c) => !known.has(keyOf(p.text, c)));
        const at = join(dir, "work");
        for (const f of list.length ? p.files : []) {
          mkdirSync(dirname(join(at, f.path)), { recursive: true });
          writeFileSync(join(at, f.path), f.text);
        }
        for (const c of list) {
          const key = keyOf(p.text, c);
          const base = known.get(keyOf(p.text, right));
          if (base && (base.bad || base.late || base.ms > 3000)) break; // not even the solution passes here, or it takes too long
          writeFileSync(join(at, "solution.py"), p.text.slice(0, c.at) + c.new + p.text.slice(c.at + c.old.length));
          const t: Tried = { key, ref: p.ref, ...(await tests.run(at)) };
          known.set(key, t);
          appendFileSync(log, JSON.stringify(t) + "\n");
        }
        rmSync(at, { recursive: true, force: true });
        if (++done % 50 === 0) console.log(`${done} of ${all.length}`);
      }
      rmSync(dir, { recursive: true, force: true });
    };
    await Promise.all(Array.from({ length: PROCESSES }, work));
    tests.end();
  }
  // The best first. Whoever finds one a day should not find missing brackets twice a week.
  const good = all
    .flatMap((p) =>
      worthTrying(p.ref, made.get(p.ref) ?? []).flatMap((c) => {
        const t = known.get(keyOf(p.text, c));
        const w = t && !chance(p.text, c) ? worth(c, t) : 0;
        return w > 1.6 ? [{ p, c, t: t!, w: w + dice(p.ref + c.new) * 0.8 }] : [];
      }),
    )
    .sort((a, b) => b.w - a.w);
  const taken = new Map<string, Change[]>();
  const kinds = new Map<string, number>();
  const lines: string[] = [];
  for (const { p, c, t } of good) {
    const had = taken.get(p.ref) ?? [];
    const n = kinds.get(c.kind) ?? 0;
    if (n >= MOST_OF_A_KIND || had.length > 1 || (had.length && (code(p.text).length <= 20 || had[0].kind === c.kind))) continue;
    taken.set(p.ref, [...had, c]);
    kinds.set(c.kind, n + 1);
    lines.push(
      JSON.stringify({
        ref: p.ref,
        of: sha(p.text).slice(0, 12),
        at: c.at,
        old: c.old,
        new: c.new,
        level: level(p.text, t),
        kind: c.kind,
        says: c.says,
      }),
    );
  }
  lines.sort();
  writeFileSync(join(import.meta.dirname, "made.jsonl"), lines.join("\n") + "\n");
  console.log(`${lines.length} programs with a mistake, from ${all.length} problems.`);
}
if (import.meta.main) await main();

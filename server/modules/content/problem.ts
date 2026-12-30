// The practice problems of TrenTorch. Most have a tests.py; the DSA sheet keeps its cases in problem.json, and SQL problems
// are checked against SQLite. Here all three become files that plain pytest runs: solution.*, tests.py and what tests.py needs.
import { posix } from "node:path";
import { parse as yaml } from "yaml";
import type { Doc, LessonRef } from "../../../shared/types.ts";
import type { Target } from "./courses.ts";
import { slug } from "./courses.ts";
import { picture, type CaseProblem } from "./examples.ts";
import { review } from "./exercise.ts";
import { faults, fences } from "./lesson.ts";
import { measure } from "./figure.ts";
import { inline, parse, parseInfo, plain, type Node } from "./markdown.ts";
import { ready } from "./paint.ts";
import { fold, Show } from "./show.ts";
import { Mended, type Tree } from "./sources.ts";

export type ProblemAt = {
  ref: string;
  title: string;
  level: string;
  dir: string;
  kind: "python" | "sql" | "cases";
  /** The one that asks for the same and does it better. Only that one is offered; this one can still be opened by its address. */
  better?: string;
  /** Written for this desk, and nowhere in TrenTorch. */
  ours?: true;
};
export type Section = { ref: string; title: string; under: string[]; problems: string[] };
export type TrenTorch = { problems: Record<string, ProblemAt>; sections: Record<string, Section> };
const base = "TrenTorch_Web/data/app_data/";
/** Where the files of a problem lie. */
export const folderOf = (p: ProblemAt) => `${base}${p.dir}/`;
/** Some were worked over for this desk: what lies in this folder of ours, under the name of the problem, stands in place of
 *  TrenTorch's own file. */
const ours = (ref: string) => `content/problems/${ref.slice("trentorch/".length)}/`;
const filesAt = (p: ProblemAt, tree: Tree, own: Tree) => {
  const at = (f: string): [Tree, string] =>
    own.has(ours(p.ref) + f) ? [own, ours(p.ref) + f] : [tree, folderOf(p) + f];
  return {
    has: (f: string) => ((t, x) => t.has(x))(...at(f)),
    read: (f: string) => ((t, x) => t.read(x))(...at(f)),
    reworked: own.has(ours(p.ref) + "README.md"),
  };
};
/** The solutions of many problems, each as the desk shows it: ours, or TrenTorch's. */
export function solutionsOf(problems: ProblemAt[], tree: Tree, own: Tree): Map<string, string> {
  const [mine, rest] = [true, false].map((is) => problems.filter((p) => own.has(ours(p.ref) + "solution.py") === is));
  const theirs = tree.many(rest.map((p) => folderOf(p) + "solution.py"));
  return new Map([
    ...mine.map((p): [string, string] => [p.ref, own.read(ours(p.ref) + "solution.py")]),
    ...rest.flatMap((p): [string, string][] => {
      const text = theirs.get(folderOf(p) + "solution.py");
      return text === undefined ? [] : [[p.ref, text]];
    }),
  ]);
}
const web = "TrenTorch_Web/processes/";
/** Which programs in the theory of a chapter are the answer to one of its problems, found by running them (content/problems/sheet.py). */
export const answersIn = (own: Tree): Record<string, string[]> =>
  own.has("content/problems/given.json") ? JSON.parse(own.read("content/problems/given.json")) : {};
/** TrenTorch with what we know to be wrong in its texts put right (content/problems/mended.json). */
export const mended = (tree: Tree, own: Tree) =>
  new Mended(
    tree,
    JSON.parse(own.read("content/problems/mended.json")).map((w: any) => ({ ...w, in: base + w.in })),
  );
/** Problems that ask for the same as another one, each with the one that stands for it. */
const doubles = (own: Tree): [string, string][] =>
  own.has("content/problems/doubles.yaml")
    ? Object.entries(yaml(own.read("content/problems/doubles.yaml")) as Record<string, string[]>).flatMap(([by, l]) =>
        l.map((x): [string, string] => ["trentorch/" + x, "trentorch/" + by]),
      )
    : [];
const LEVELS = ["Beginner", "Intermediate", "Advanced", "Mastery"];
const unquote = (s = "") =>
  s
    .trim()
    .replace(/^'(.*)'$/, (_, x) => x.replaceAll("''", "'"))
    .replace(/^"(.*)"$/, "$1");
/** What stands above a page, between two lines of dashes. */
const headOf = (text = "") => /^---\n([\s\S]*?)\n---/.exec(text)?.[1] ?? "";
const valueOf = (head: string, key: string) => unquote(new RegExp(`^${key}:(.*)$`, "m").exec(head)?.[1]);
const levelOf = (head: string) => LEVELS.find((l) => l === valueOf(head, "difficulty")) ?? "Intermediate";

export function readTrenTorch(tree: Tree, own: Tree): TrenTorch {
  const files = new Set(tree.list(base));
  const dirs = [...files]
    .filter((f) => f.endsWith("/README.md") && files.has(f.replace("README.md", "starter.py")))
    .map((f) => f.slice(base.length, -10))
    .sort();
  const texts = tree.many(dirs.map((d) => `${base}${d}/README.md`));
  const metas = tree.many([...files].filter((f) => f.endsWith("/meta.json")));
  const out: TrenTorch = { problems: {}, sections: {} };
  const title = (d: string) => {
    const m = metas.get(`${base}${d}/meta.json`);
    const t = m && (JSON.parse(m).title as string);
    return t && !/^\d+-/.test(t)
      ? t
      : d
          .split("/")
          .pop()!
          .replace(/^\d+-/, "")
          .replaceAll("-", " ")
          .replace(/^./, (c) => c.toUpperCase());
  };
  for (const d of dirs) {
    let head = headOf(texts.get(`${base}${d}/README.md`));
    const stem = d.split("/").pop()!.replace(/^\d+-/, "");
    let ref = `trentorch/${valueOf(head, "name") || stem}`;
    if (out.problems[ref]) ref = `trentorch/${stem}`;
    for (let n = 2; out.problems[ref]; n++) ref = `trentorch/${stem}-${n}`;
    if (own.has(ours(ref) + "README.md")) head = headOf(own.read(ours(ref) + "README.md"));
    out.problems[ref] = {
      ref,
      dir: d,
      title: valueOf(head, "title") || title(d),
      level: levelOf(head),
      kind: files.has(`${base}${d}/problem.json`) ? "cases" : /^03-data-science\/04-sql\//.test(d) ? "sql" : "python",
    };
    const s = posix.dirname(d);
    const up = s.split("/");
    (out.sections[s] ??= {
      ref: `trentorch/${s}`,
      title: title(s),
      under: up.slice(0, -1).map((_, i) => title(up.slice(0, i + 1).join("/"))),
      problems: [],
    }).problems.push(ref);
  }
  // A page of ours without a problem of TrenTorch's says beside which one it stands.
  for (const f of own.list("content/problems/").filter((f) => f.endsWith("/README.md"))) {
    const ref = `trentorch/${f.split("/").at(-2)}`;
    const head = headOf(own.read(f));
    const beside = out.problems[`trentorch/${valueOf(head, "beside")}`];
    if (out.problems[ref] || !beside) continue;
    const s = posix.dirname(beside.dir);
    const dir = `${s}/${ref.slice("trentorch/".length)}`;
    out.problems[ref] = {
      ref,
      dir,
      title: valueOf(head, "title"),
      level: levelOf(head),
      kind: beside.kind,
      ours: true,
    };
    const list = out.sections[s].problems;
    list.splice(list.indexOf(beside.ref) + 1, 0, ref);
  }
  // And one in a set that TrenTorch has nothing like says which: the sets are named in sets.yaml, in the order of their problems.
  const sets = own.has("content/problems/sets.yaml")
    ? ((yaml(own.read("content/problems/sets.yaml")) ?? {}) as Record<string, { title: string; problems: string[] }>)
    : {};
  for (const [id, set] of Object.entries(sets)) {
    const s = `desk/${id}`;
    out.sections[s] = { ref: `trentorch/${s}`, title: set.title, under: ["More to solve"], problems: [] };
    for (const name of set.problems) {
      const ref = `trentorch/${name}`;
      if (out.problems[ref] || !own.has(ours(ref) + "README.md")) continue;
      const head = headOf(own.read(ours(ref) + "README.md"));
      const title = valueOf(head, "title");
      out.problems[ref] = { ref, dir: `${s}/${name}`, title, level: levelOf(head), kind: "python", ours: true };
      out.sections[s].problems.push(ref);
    }
  }
  for (const [x, by] of doubles(own)) if (out.problems[x] && out.problems[by]) out.problems[x].better = by;
  for (const s of Object.values(out.sections)) s.problems = s.problems.filter((r) => !out.problems[r].better);
  return out;
}

const LOAD = `"""Gives a test the code it checks: your solution.py, or the finished solution of another problem it builds on."""

import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
THIS = "OWN"


def load_solution(ref):
    own = ref == THIS or ref.endswith(".py") or "/" in ref
    path = HERE / "solution.py" if own else HERE / "_solutions" / f"{ref}.py"
    spec = importlib.util.spec_from_file_location("solution" if own else "_solution_" + ref.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
`;
const CASES = `"""Every case of this problem, as a test. The cases are in problem.json, and cases_runtime.py compares the answers."""

import copy
import functools
import json
import os
import signal
import time
from pathlib import Path

import pytest

import cases_runtime
from _load import load_solution

problem = json.loads((Path(__file__).resolve().parent / "problem.json").read_text(encoding="utf-8"))
solution = getattr(load_solution(__file__), problem["function"]["name"])
# The limits were set for a browser; a program of its own runs more than twice as fast.
LIMIT = max(100, round(problem.get("limits", {}).get("timeMs", 1000) * 0.45))
MOST = max(1000, 3 * LIMIT)


def crowded():
    """Whether more programs run now than the processor has whole cores. Then each gets half a core, and needs twice as long."""
    try:
        return int(Path("/proc/loadavg").read_text().split()[3].split("/")[0]) > os.cpu_count() / 2
    except (OSError, ValueError, IndexError):
        return False


@pytest.mark.parametrize("case", problem["cases"], ids=lambda case: case["id"])
def test_case(case):
    spent, run = 0.0, solution

    @functools.wraps(solution)
    def timed(*args, **kwargs):
        nonlocal spent
        start = time.process_time()
        signal.signal(signal.SIGALRM, too_slow)
        signal.setitimer(signal.ITIMER_REAL, MOST / 1000)
        try:
            return run(*args, **kwargs)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            spent += (time.process_time() - start) * 1000

    # Whatever else the machine does makes a program slower, and never faster: the best of three counts.
    # Each begins with a fresh copy of the code, so that nothing is remembered from the one before. The runtime has a limit too, by
    # the clock on the wall, which a busy machine reaches first: this one counts the processor's time and is the stricter one.
    best = float("inf")
    for _ in range(3):
        spent = 0.0
        cases_runtime.check_case(problem, {**copy.deepcopy(case), "visible": True, "limitMs": float("inf")}, timed)
        best = min(best, spent)
        if best <= LIMIT or best <= 2 * LIMIT and crowded():
            return
        run = getattr(load_solution(__file__), problem["function"]["name"])
    pytest.fail(f"The answer is right, but it took {best:,.0f} ms. This problem allows {LIMIT:,} ms, so it wants a faster way.")


def too_slow(*_):
    pytest.fail(f"Stopped after {MOST:,} ms. This problem allows {LIMIT:,} ms, so it wants a faster way.")
`;
const SQL = `"""Gives every test \`sql\`: your query from solution.sql, run on the tables of schema.sql."""

from pathlib import Path

import pytest

import sql_runtime


@pytest.fixture
def sql():
    here = Path(__file__).resolve().parent
    context = sql_runtime.SqlContext((here / "schema.sql").read_text(), (here / "solution.sql").read_text())
    yield context
    context.close()
`;
/** A starter whose remarks can be read in the editor beside the page, without moving sideways. The files that were made for this desk
 *  are written so (content/problems/check.py). */
const fitting = (text: string) =>
  text
    .split("\n")
    .flatMap((l) => (l.length > 88 && /^\s*(?:# |""")/.test(l) ? narrow(l, false) : [l]))
    .join("\n");
/** "-- @schema … -- @query …" → the tables and the query. */
const splitSql = (text: string): [string, string] => {
  const [, a = "", b = text] = /-- @schema\s*\n([\s\S]*?)-- @query\s*\n?([\s\S]*)/.exec(text) ?? [];
  return [a.trim() + "\n", b.trimStart()];
};
type File = NonNullable<Doc["files"]>[number];

function filesOf(t: TrenTorch, p: ProblemAt, tree: Tree, own: Tree): File[] {
  const { has, read } = filesAt(p, tree, own);
  const tests = (path: string, text: string): File => ({ path, text, role: "tests" });
  const solved = has("solution.py") ? read("solution.py") : "";
  const starter = fitting(read("starter.py"));
  const me = p.ref.slice("trentorch/".length);
  if (p.kind === "sql") {
    const [schema, query] = splitSql(starter);
    return [
      { path: "solution.sql", text: query, role: "starter" },
      tests("schema.sql", schema),
      tests("tests.py", read("tests.py")),
      tests("conftest.py", SQL),
      tests("sql_runtime.py", tree.read(web + "code-execution/sql-runtime.py")),
    ];
  }
  // Finished solutions the tests, the starter or those solutions themselves refer to by name.
  const others = new Map<string, string>();
  const follow = (text: string) => {
    for (const [, name] of text.matchAll(/load_solution\(\s*["']([\w-]+)["']\s*\)/g)) {
      const q = t.problems[`trentorch/${name}`];
      if (q && name !== me && !others.has(name)) {
        const s = filesAt(q, tree, own).read("solution.py");
        others.set(name, s);
        follow(s);
      }
    }
  };
  const check = p.kind === "cases" ? CASES : read("tests.py");
  follow(check);
  follow(starter);
  follow(solved);
  return [
    { path: "solution.py", text: starter, role: "starter" },
    tests("tests.py", check),
    tests("_load.py", LOAD.replace("OWN", me)),
    ...(p.kind === "cases"
      ? [
          tests("problem.json", read("problem.json")),
          tests("cases_runtime.py", tree.read(web + "curriculum-build/cases-runtime.py")),
        ]
      : []),
    ...[...others].map(([name, text]) => tests(`_solutions/${name}.py`, text)),
  ];
}

/** What an answer to a problem with cases is judged with beside its tests (modules/practice/judged.ts). The solutions are in it, so none
 *  of it is put into a workspace. */
export type Judging = {
  name: string;
  problem: CaseProblem;
  runtime: string;
  solution: string;
  /** The slow one that is surely right. */ brute?: string;
  /** Milliseconds that its tests allow. */ limit: number;
  /** What its explanation says of the time that the solution takes: "O(n log n)". */ goal?: string;
};
export function judgingOf(p: ProblemAt, tree: Tree, own: Tree): Judging | null {
  if (p.kind !== "cases") return null;
  const { has, read } = filesAt(p, tree, own);
  const problem = JSON.parse(read("problem.json")) as CaseProblem;
  return {
    name: p.ref.slice("trentorch/".length).replace(/^sheet-/, ""),
    problem,
    runtime: tree.read(web + "curriculum-build/cases-runtime.py"),
    solution: read("solution.py"),
    brute: has("brute.py") ? read("brute.py") : undefined,
    limit: Math.max(100, Math.round((problem.limits?.timeMs ?? 1000) * 0.45)),
    goal: /^- Time: (O\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\))/m.exec(read("README.md"))?.[1],
  };
}

/** Front matter written by hand: a colon in a plain value, or an apostrophe in a quoted one, is not valid YAML. */
const tidy = (head: string) =>
  head
    .replace(/^(\w+): ([^'"|>\[{\n].*: .*)$/gm, (_, k, v) => `${k}: ${JSON.stringify(v)}`)
    .replace(/^(\w+): '(.*)'\s*$/gm, (_, k, v) => `${k}: ${JSON.stringify(v.replaceAll("''", "'"))}`);

/** Where a picture lies that belongs to a page of ours, by its address in the page: problem/<name>/<file>. */
export const pictureAt = (path: string) =>
  /^problem\/([\w-]+\/[\w-]+\.svg)$/.exec(path)?.[1].replace(/^/, "content/problems/");
const link =
  (t: TrenTorch, p: ProblemAt, ids: Set<string>) =>
  (href: string): Target => {
    if (/^[a-z][a-z0-9+.-]*:/i.test(href)) return { kind: "web", url: href };
    if (/^[\w-]+\.svg$/.test(href))
      return { kind: "figure", path: `problem/${p.ref.slice("trentorch/".length)}/${href}` };
    if (href.startsWith("#"))
      return ids.has(href.slice(1))
        ? { kind: "doc", ref: p.ref, id: href.slice(1), title: p.title }
        : { kind: "dead", why: "This section does not exist." };
    const name = href.replace(/^\/(?:ide|questions?)\//, "").replace(/[#?].*$/, "");
    const dir = posix.normalize(posix.join(p.dir, href.replace(/[#?].*$/, "").replace(/(README\.md|\/)$/, "")));
    const hit =
      t.problems[`trentorch/${name}`] ?? Object.values(t.problems).find((q) => q.dir === dir.replace(/\/$/, ""));
    return hit
      ? { kind: "doc", ref: hit.ref, title: hit.title }
      : { kind: "dead", why: "This page is only on the TrenTorch website." };
  };
const pictureOf = (own: Tree) => (path: string) => {
  const at = pictureAt(path);
  return at && own.has(at) ? measure(own.read(at)) : null;
};
type Parts = Record<string, Node[]>;
/** The text by its ## headings, in lower case; "" is what comes before the first. A few files open a block with one backtick. */
function parts(text: string): Parts {
  const out: Parts = {};
  let now = "";
  for (const n of parse(text.replace(/^`(python|py|text|sql|bash)\n([\s\S]*?)\n`$/gm, "```$1\n$2\n```")))
    if (n.t === "head" && n.level <= 2) now = plain(n.kids).toLowerCase();
    else (out[now] ??= []).push(n);
  return out;
}
const isLabel = (n: Node | undefined, re: RegExp) => n?.t === "text" && re.test(plain(n.kids));
/** "Input:" and "Output:" with their blocks become one block with its output, and under it the picture of that example; a C++ twin of a
 *  Python block is folded away, and so is a program that is itself the answer (`given`: the names of what is asked for). */
export function blocks(show: Show, nodes: Node[], pictures: string[] = [], given: string[] = []): string {
  const answer = (n: Node) => [...defined(n).keys()].some((x) => given.includes(x));
  let out = "";
  let run: Node[] = [];
  const flush = () => {
    out += show.blocks(run, true);
    run = [];
  };
  for (let i = 0; i < nodes.length; i++) {
    const [a, b, c, d] = nodes.slice(i, i + 4);
    if (isLabel(a, /^Input:?$/) && b?.t === "fence" && isLabel(c, /^Output:?$/) && d?.t === "fence") {
      flush();
      const drawn = pictures.shift();
      out += drawn ? show.code(b, d).replace(/<\/div>\n$/, () => `${drawn}</div>\n`) : show.code(b, d);
      i += 3;
    } else if (a.t === "fence" && b?.t === "fence" && /^text output\b/.test(b.info)) {
      flush();
      out += show.code(a, b);
      i++;
    } else if (answer(a)) {
      flush();
      const twin = b?.t === "fence" && /^cpp/.test(b.info);
      out += fold("A finished program for this problem", blocks(show, twin ? [a, b] : [a]));
      if (twin) i++;
    } else if (a.t === "fence" && /^python/.test(a.info) && b?.t === "fence" && /^cpp/.test(b.info)) {
      flush();
      out += show.code(a) + fold("The same in C++", show.code(b));
      i++;
    } else run.push(a);
  }
  flush();
  return out;
}
export const section = (show: Show, sec: string, title: string, make: () => string) => {
  show.toc.push({ id: sec, title, depth: 1 });
  return `<section class="sec" data-sec="${sec}">\n<h2 id="${sec}">${title}</h2>\n${make()}</section>\n`;
};
const headIds = (nodes: Node[]) => new Set(nodes.flatMap((n) => (n.t === "head" ? [slug(n.raw)] : [])));

/** How many letters of code stand next to each other on the page of a problem. */
const WIDE = 84;
/** A line that is too long for the page as several: the arguments of a function one below the other, a sentence cut between two words. */
function narrow(line: string, head: boolean): string[] {
  if (line.length <= WIDE) return [line];
  const pad = /^\s*(?:# )?/.exec(line)![0];
  if (!head) {
    // Behind a sentence or a part of one, if what follows fits into one line. Else between two words.
    const ends = [...line.slice(0, WIDE + 1).matchAll(/[.:;] /g)].map((m) => m.index + 1);
    const good = ends.filter((i) => i > WIDE / 3 && pad.length + line.length - i - 1 <= WIDE).at(-1);
    const cut = good ?? line.lastIndexOf(" ", WIDE);
    return cut > pad.length ? [line.slice(0, cut), ...narrow(pad + line.slice(cut + 1), false)] : [line];
  }
  const [, open = "", inside = line.trim(), close = ""] =
    /^(\s*(?:def|class) \w+\()(.*)(\)(?: ->.*)?:)$/.exec(line) ?? [];
  const deeper = open ? pad + "    " : pad;
  const args: string[] = [""];
  let depth = 0;
  let quote = "";
  for (const c of inside) {
    if (quote || c === '"' || c === "'") quote = !quote ? c : quote === c ? "" : quote;
    else if ("([{".includes(c)) depth++;
    else if (")]}".includes(c)) depth--;
    else if (c === "," && !depth) {
      args.push("");
      continue;
    }
    args[args.length - 1] += c;
  }
  const one = deeper + inside;
  const each = args.filter((x) => x.trim()).map((x) => `${deeper}${x.trim()},`);
  return [...(open ? [open] : []), ...(open && one.length <= WIDE ? [one] : each), ...(open ? [pad + close] : [])];
}
/** A function or class of a program, with how it is called and what it says of itself, and without what is in it. */
function outline(text: string, name: string): string {
  const lines = text.split("\n");
  const out: string[] = [];
  const deep = (l = "") => l.length - l.trimStart().length;
  let i = lines.findIndex((l) => new RegExp(`^(?:def|class) ${name}\\b`).test(l));
  if (i < 0) return "";
  const end = lines.findIndex((l, k) => k > i && /^[^\s)\]#]/.test(l));
  for (const last = end < 0 ? lines.length : end; i < last;) {
    const head = /^\s*(def|class) /.exec(lines[i]);
    if (!head) {
      i++;
      continue;
    }
    if (out.length && head[1] === "def") out.push("");
    const at = deep(lines[i]);
    // How it is called may take several lines, until its last bracket closes.
    for (let open = 0; ;) {
      open += lines[i].split(/[([]/).length - lines[i].split(/[)\]]/).length;
      out.push(...narrow(lines[i++], true));
      if (open <= 0 || i >= last) break;
    }
    const quote = /^\s*r?("""|''')/.exec(lines[i] ?? "")?.[1];
    for (let n = 0; quote && n < 2 && i < last; i++) {
      out.push(...narrow(lines[i], false));
      n += lines[i].split(quote).length - 1;
    }
    if (head[1] === "def") while (i < last && (!lines[i].trim() || deep(lines[i]) > at)) i++;
  }
  return out.join("\n").trimEnd();
}
/** What the starter takes from the solutions of other problems, each as the starter over there has it. */
export function brought(t: TrenTorch, p: ProblemAt, tree: Tree, own: Tree): string {
  const text = filesAt(p, tree, own).read("starter.py");
  const from = (name: string, f: string) => {
    const q = t.problems[`trentorch/${name}`];
    const at = q && filesAt(q, tree, own);
    return (
      (at && (outline(at.read("starter.py"), f) || (at.has("solution.py") && outline(at.read("solution.py"), f)))) || ""
    );
  };
  return [...text.matchAll(/^(\w+) = load_solution\(\s*["']([\w-]+)["']\s*\)(?:\.(\w+))?/gm)]
    .flatMap(([, as, name, f]) =>
      f
        ? [from(name, f)]
        : [...new Set([...text.matchAll(new RegExp(`\\b${as}\\.(\\w+)`, "g"))].map((m) => m[1]))].map((x) =>
            from(name, x),
          ),
    )
    .filter(Boolean)
    .join("\n\n");
}

export async function problemDoc(t: TrenTorch, p: ProblemAt, tree: Tree, own: Tree, topics: string[]): Promise<Doc> {
  const { has, read, reworked } = filesAt(p, tree, own);
  const text = read("README.md");
  const head = /^---\n([\s\S]*?)\n---\n?/.exec(text);
  const meta = (head ? yaml(tidy(head[1])) : {}) as Record<string, any>;
  const page = parts(text.slice(head?.[0].length ?? 0));
  const statement = [...(page[""] ?? []), ...(page.statement ?? [])];
  const cut = statement.findIndex((n) => n.t === "head" && /^Hints$/i.test(plain(n.kids)));
  const end = cut < 0 ? -1 : statement.findIndex((n, i) => i > cut && n.t === "head");
  const hinted = cut < 0 ? [] : statement.splice(cut, (end < 0 ? statement.length : end) - cut);
  const cases = p.kind === "cases" ? (JSON.parse(read("problem.json")) as CaseProblem) : null;
  const hints: Node[] = [
    ...hinted.filter((n) => n.t === "details"),
    ...[...(cases?.hints ?? []), ...(typeof meta.hint === "string" ? [meta.hint] : [])].map((h, i): Node => ({
      t: "details",
      summary: inline(`Hint ${i + 1}`),
      kids: parse(h),
    })),
  ];
  let theory = page.theory ?? [];
  if (!theory.length && meta.theory)
    theory = theoryOf(tree, `${base}${p.dir.split("/").slice(0, 2).join("/")}/theory.md`, String(meta.theory));
  // The theory of a chapter shows the answers to its own problems. They are there, but nobody sees one without wanting to.
  const given = [
    ...[...read("starter.py").matchAll(/^(?:def|class) (\w+)/gm)].map((m) => m[1]),
    ...(answersIn(own)[p.ref.slice("trentorch/".length)] ?? []),
  ].filter((n) => !/^(Tree|List)Node$/.test(n));
  // What is to stay stands at the end of a page of ours, or, where the page is still theirs, in a file beside it.
  const later = page.afterwards ?? (has("afterwards.md") ? parse(read("afterwards.md")) : []);
  // The examples on the page are the cases that may be seen, in their order (content/problems/sheet.py holds them to it).
  const pictures = (cases?.cases ?? [])
    .filter((c) => c.visible && c.input)
    .map((c) =>
      picture(p.ref.slice("trentorch/".length), cases!.function, c.input!, [{ value: c.expected, label: "returns" }]),
    );
  const files = filesOf(t, p, tree, own);
  const schema = files.find((f) => f.path === "schema.sql");
  const there = p.kind === "sql" ? "" : brought(t, p, tree, own);
  if (schema)
    statement.push(
      ...parse(
        `### The tables\n\nRun shows what your query gives on them.\n\n\`\`\`sql file=schema.sql\n${schema.text}\`\`\``,
      ),
    );
  if (there) statement.push(...parse(`### What the starter brings along\n\n\`\`\`python\n${there}\n\`\`\``));
  await ready(fences([...statement, ...theory, ...hints, ...later]).map((f) => parseInfo(f.info).lang));
  const show = new Show({ link: link(t, p, headIds([...statement, ...theory])), figure: pictureOf(own) });
  const better = p.better && t.problems[p.better];
  let html = better
    ? show.blocks(parse(`> **There is a better one for this.** [${better.title}](${better.ref.slice(10)})`))
    : "";
  html += section(show, "task", "What to build", () => blocks(show, statement, pictures));
  if (hints.length)
    html += section(show, "hints", "Hints", () =>
      hints
        .map((h) =>
          h.t === "details"
            ? `<details class="hint"><summary>${show.line(h.summary)}</summary>\n${show.blocks(h.kids)}</details>\n`
            : "",
        )
        .join(""),
    );
  if (theory.length) html += section(show, "theory", "Theory", () => blocks(show, theory, [], given));
  // What stays when it is solved. From then on these come back in the reviews.
  if (later.length) html += section(show, "check", "Once it works", () => review(show, later));
  const refs = has("references.json") ? (JSON.parse(read("references.json")) as { title: string; url: string }[]) : [];
  if (refs.length)
    html += section(
      show,
      "read",
      "Read more",
      () =>
        `<ul class="cites">\n${refs.map((r) => `<li class="cite" data-kind="link">${show.anchor(r.url)[0]}${show.line([...inline(r.title)])}</a></li>\n`).join("")}</ul>\n`,
    );
  const s = t.sections[posix.dirname(p.dir)];
  const k = s.problems.indexOf(p.ref);
  const near = (r?: string): LessonRef | undefined => {
    const at = r && t.problems[r];
    if (!at) return;
    return { ref: r, no: String(t.sections[posix.dirname(at.dir)].problems.indexOf(r) + 1), title: at.title };
  };
  const first = statement.find((n) => n.t === "text");
  return {
    ref: p.ref,
    kind: "problem",
    title: p.title,
    no: better ? undefined : String(k + 1),
    by: p.ours ? "written for this desk" : reworked ? "TrenTorch, reworked for this desk" : "TrenTorch",
    course: "trentorch",
    courseTitle: s.under[0],
    part: s.ref,
    partTitle: s.title,
    summary: first?.t === "text" ? plain(first.kids).slice(0, 320) : undefined,
    html,
    toc: show.toc,
    cells: show.cells,
    questions: show.questions,
    needs: [],
    prev: better ? undefined : near(s.problems[k - 1]),
    next: near(p.better ?? s.problems[k + 1]),
    topics,
    level: p.level,
    files,
    ...faults(show),
  };
}

/** The part of a step's long theory page that a problem points to, by the slug of its heading without the number. What its programs
 *  use from earlier parts comes with it, folded. */
function theoryOf(tree: Tree, file: string, want: string): Node[] {
  if (!tree.has(file)) return [];
  const nodes = parse(tree.read(file));
  const at = nodes.findIndex((n) => n.t === "head" && slug(n.raw.replace(/^[\d.]+\s+/, "")) === want);
  if (at < 0) return [];
  const level = (nodes[at] as Extract<Node, { t: "head" }>).level;
  const end = nodes.findIndex((n, i) => i > at && n.t === "head" && n.level <= level);
  const own = nodes.slice(at + 1, end < 0 ? undefined : end);
  const earlier = new Map(nodes.slice(0, at).flatMap((n) => [...defined(n)]));
  const here = new Set(own.flatMap((n) => [...defined(n).keys()]));
  return own.flatMap((n): Node[] => {
    if (n.t === "head") return [{ ...n, level: Math.max(3, n.level) }];
    const needed = new Map<string, string>();
    const look = (code: string) => {
      for (const [, name] of code.matchAll(/(?<![\w.])([A-Za-z_]\w*)(?=\()/g)) {
        const def = earlier.get(name);
        if (!def || here.has(name)) continue;
        here.add(name);
        look(def);
        needed.set(name, def);
      }
    };
    if (isPython(n)) look(n.text);
    if (!needed.size) return [n];
    const names = [...needed.keys()].map((x) => `\`${x}\``);
    return [
      {
        t: "details",
        summary: inline(`${new Intl.ListFormat("en").format(names)}, which the next program uses`),
        kids: [{ t: "fence", info: "python", text: [...needed.values()].join("\n\n\n") }],
      },
      n,
    ];
  });
}
const isPython = (n: Node): n is Extract<Node, { t: "fence" }> => n.t === "fence" && /^python/.test(n.info);
/** The functions and classes that a block of Python makes, each with its text. The nodes of lists and trees come with every starter. */
function defined(n: Node): Map<string, string> {
  const out = new Map<string, string>();
  if (!isPython(n)) return out;
  for (const m of n.text.matchAll(/^(?:def|class) (\w+).*(?:\n(?:[ \t)].*|(?=\n)))*/gm))
    if (!/^(Tree|List)Node$/.test(m[1])) out.set(m[1], m[0].trimEnd());
  return out;
}

const EXT: [string, string][] = [
  ["py", "python"],
  ["cpp", "cpp"],
  ["rs", "rust"],
  ["go", "go"],
  ["java", "java"],
  ["js", "javascript"],
];
/** The table of a worked example without what says nothing: where a function or an iterator lies in the memory of another machine. */
export const quiet = (text: string) =>
  text.replace(/^\|.* at 0.*\n/gm, (row) => {
    const left = row
      .replace(/\w+ = <[\w ]+ .*? at 0(?:\w*\.\.\.|\w+>)(?:, )?/g, "")
      .replace(/, `/g, "`")
      .replace(/(\| *)`` *(?=\|)/g, "$1");
    return /\| *\|\n$/.test(left) ? "" : left;
  });
export async function solutionOf(
  t: TrenTorch,
  p: ProblemAt,
  tree: Tree,
  own: Tree,
): Promise<{ files: { path: string; text: string }[]; html: string; faults?: unknown }> {
  const { has, read } = filesAt(p, tree, own);
  const text = quiet(read("README.md"));
  const why = parts(text.replace(/^---\n[\s\S]*?\n---\n?/, "")).explanation ?? [];
  await ready([...fences(why).map((f) => parseInfo(f.info).lang), ...EXT.map(([, l]) => l)]);
  const show = new Show({ link: link(t, p, headIds(why)), figure: pictureOf(own) });
  const files = EXT.filter(([x]) => has(`solution.${x}`)).map(([x]) => ({
    path: `solution.${x === "py" && p.kind === "sql" ? "sql" : x}`,
    text: read(`solution.${x}`),
  }));
  return { files, html: blocks(show, why), ...faults(show) };
}

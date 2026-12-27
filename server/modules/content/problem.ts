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
import { inline, parse, parseInfo, plain, type Node } from "./markdown.ts";
import { ready } from "./paint.ts";
import { fold, Show } from "./show.ts";
import { Mended, type Tree } from "./sources.ts";

export type ProblemAt = { ref: string; title: string; level: string; dir: string; kind: "python" | "sql" | "cases" };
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
const LEVELS = ["Beginner", "Intermediate", "Advanced", "Mastery"];
const unquote = (s = "") =>
  s
    .trim()
    .replace(/^'(.*)'$/, (_, x) => x.replaceAll("''", "'"))
    .replace(/^"(.*)"$/, "$1");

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
    const headOf = (text = "") => /^---\n([\s\S]*?)\n---/.exec(text)?.[1] ?? "";
    let head = headOf(texts.get(`${base}${d}/README.md`));
    const get = (k: string) => unquote(new RegExp(`^${k}:(.*)$`, "m").exec(head)?.[1]);
    const stem = d.split("/").pop()!.replace(/^\d+-/, "");
    let ref = `trentorch/${get("name") || stem}`;
    if (out.problems[ref]) ref = `trentorch/${stem}`;
    for (let n = 2; out.problems[ref]; n++) ref = `trentorch/${stem}-${n}`;
    if (own.has(ours(ref) + "README.md")) head = headOf(own.read(ours(ref) + "README.md"));
    out.problems[ref] = {
      ref,
      dir: d,
      title: get("title") || title(d),
      level: LEVELS.find((l) => l === get("difficulty")) ?? "Intermediate",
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

import functools
import json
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


@pytest.mark.parametrize("case", problem["cases"], ids=lambda case: case["id"])
def test_case(case):
    spent = 0.0

    @functools.wraps(solution)
    def timed(*args, **kwargs):
        nonlocal spent
        start = time.process_time()
        signal.signal(signal.SIGALRM, too_slow)
        signal.setitimer(signal.ITIMER_REAL, MOST / 1000)
        try:
            return solution(*args, **kwargs)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            spent += (time.process_time() - start) * 1000

    cases_runtime.check_case(problem, {**case, "visible": True}, timed)
    if spent > LIMIT:
        pytest.fail(f"The answer is right, but it took {spent:,.0f} ms. This problem allows {LIMIT:,} ms, so it wants a faster way.")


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
  const starter = read("starter.py");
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

const link =
  (t: TrenTorch, p: ProblemAt, ids: Set<string>) =>
  (href: string): Target => {
    if (/^[a-z][a-z0-9+.-]*:/i.test(href)) return { kind: "web", url: href };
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
  await ready([
    ...fences([...statement, ...theory, ...hints, ...later]).map((f) => parseInfo(f.info).lang),
    ...(schema ? ["sql"] : []),
  ]);
  const show = new Show({ link: link(t, p, headIds([...statement, ...theory])) });
  let html = section(
    show,
    "task",
    "What to build",
    () =>
      blocks(show, statement, pictures) +
      (schema
        ? `<h3 id="tables">The tables</h3>\n${show.code({ t: "fence", info: "sql file=schema.sql", text: schema.text.trimEnd() })}`
        : ""),
  );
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
  const near = (r?: string): LessonRef | undefined =>
    r ? { ref: r, no: String(s.problems.indexOf(r) + 1), title: t.problems[r].title } : undefined;
  const first = statement.find((n) => n.t === "text");
  return {
    ref: p.ref,
    kind: "problem",
    title: p.title,
    no: String(k + 1),
    by: reworked ? "TrenTorch, reworked for this desk" : "TrenTorch",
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
    prev: near(s.problems[k - 1]),
    next: near(s.problems[k + 1]),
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
  const show = new Show({ link: link(t, p, headIds(why)) });
  const files = EXT.filter(([x]) => has(`solution.${x}`)).map(([x]) => ({
    path: `solution.${x === "py" && p.kind === "sql" ? "sql" : x}`,
    text: read(`solution.${x}`),
  }));
  return { files, html: blocks(show, why), ...faults(show) };
}

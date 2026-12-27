// What one reads before one shows somebody around: all of a small program, and of a large one what its outline promises.
import { readFile, stat } from "node:fs/promises";
import { basename, dirname, join } from "node:path";
import { names } from "../files.ts";

/** So many signs of code are read for one walk. */
export const MUCH = 150_000;
/** What is longer was written by a program, or is data. */
const LARGE = 400_000;
const FILES = 800;
const OUTLINE = 90_000;

const code =
  /\.(py|pyx|pxd|c|h|cc|cpp|cxx|hpp|hh|cu|cuh|cl|metal|wgsl|glsl|rs|go|m?js|cjs|jsx|tsx?|svelte|vue|java|kt|scala|swift|zig|jl|lua|rb|php|cs|sh|asm|s|sql|mli?|hs|exs?|erl|clj|dart|r|mm?|proto|thrift|sv|vhd|td|mlir)$|(^|\/)(Makefile|Dockerfile|CMakeLists\.txt|package\.json|pyproject\.toml|setup\.py|Cargo\.toml|go\.mod)$/i;
/** Not written by those who wrote the program, not written by hand, or nobody's business. */
const foreign =
  /(^|\/)\.|(^|\/)(node_modules|third[-_]?party|vendor|external|dist|site-packages|generated)\/|\.min\.js$|_pb2(_grpc)?\.py$|\.pb\.\w+$|\.d\.ts$|\b(credentials?|secrets?)\b/i;
/** What stands beside the program and is not what it does. */
const beside =
  /(^|\/)(tests?|testing|examples?|docs?|benchmarks?|scripts?|tools?|demos?|samples?|contrib)\/|(^|\/)(test_[^/]*|conftest\.py|setup\.py|package\.json|pyproject\.toml|Dockerfile|Makefile|CMakeLists\.txt)$|_test\.|\.(test|spec)\./i;
/** Where programs begin, and what their heart is usually called. */
const heart =
  /(^|\/)(main|__main__|train|run|app|cli|serve|server|engine|core|model|sample|generate|infer\w*|index|lib|mod)\.\w+$/i;
/** Used everywhere, and nothing happens in it. */
const helper =
  /(^|\/)(utils?|helpers?|common|logger|logging|types?|constants?|config|version|exceptions?|errors?|envs?|__init__)(\.\w+$|\/)|\.(h|hh|hpp|cuh)$/i;
const cLike = /\.(c|h|cc|cpp|cxx|hpp|hh|cu|cuh|cl|metal|java|cs|kt|mm)$/i;

export type Text = {
  /** From the folder that is walked through. */ name: string;
  lines: string[];
  size: number;
  score: number;
};
export type Material = { all: string[]; texts: Text[]; readme: string };

const common = new Set(
  "the and for with this that what when where which how does work works working happen happens are can you from into through show about code file program use uses used using get gets make makes made all its it's why who not than then there them they has have had".split(
    " ",
  ),
);
/** The words of a question that a program could have in it. */
export const wordsOf = (wish: string) => [
  ...new Set((wish.toLowerCase().match(/[a-z_][a-z0-9_]{1,}/g) ?? []).filter((w) => !common.has(w))),
];

/** What another file says to use this one: its name, or that of its folder where every folder has one of these. */
const calledBy = (name: string) => {
  const stem = basename(name).replace(/\.\w+$/, "");
  return /^(__init__|index|mod|lib)$/.test(stem) ? basename(dirname(name)) : stem;
};
const imports = /^[^\S\n]*(?:from|import|use|mod|#\s*include|export\b.*\bfrom|(?:const|let|var)\b.*\brequire)\b.*$/gm;

/** One file as a text, if it is one that somebody has written. */
export async function read(dir: string, name: string, score = 0, large = false): Promise<Text | null> {
  const at = join(dir, name);
  const s = await stat(at).catch(() => null);
  if (!s?.isFile() || !s.size || (s.size > LARGE && !large)) return null;
  const text = await readFile(at, "utf8").catch(() => "");
  // A few very long lines are data, or what a program has made shorter.
  if (!text.trim() || text.includes("\0") || text.length / text.split("\n").length > 400) return null;
  return { name, score, size: text.length, lines: text.split(/\r?\n/) };
}
/** The program that is in `dir`, or the one file. The most telling comes first. */
export async function gather(dir: string, one: string, wish: string): Promise<Material> {
  const every = one ? [one] : names(dir, 60_000);
  const all = one ? every : every.filter((n) => code.test(n) && !foreign.test(n));
  const first = every.find((n) => /^readme(\.\w+)?$/i.test(n));
  const readme = first ? (await readFile(join(dir, first), "utf8").catch(() => "")).slice(0, 7000) : "";
  const wanted = wordsOf(wish);
  const rank = (n: string) => {
    const low = n.toLowerCase();
    return (
      (heart.test(n) ? 2 : 0) +
      (readme.includes(basename(n)) ? 3 : 0) -
      1.2 * (n.split("/").length - 1) +
      6 * wanted.filter((w) => low.includes(w)).length -
      (beside.test(n) ? 8 : 0)
    );
  };
  const near = all
    .map((name) => ({ name, score: rank(name) }))
    .sort((a, b) => b.score - a.score)
    .slice(0, FILES);
  const texts: Text[] = [];
  for (let i = 0; i < near.length; i += 32)
    texts.push(
      ...(await Promise.all(near.slice(i, i + 32).map(({ name, score }) => read(dir, name, score, !!one)))).filter(
        (x) => x !== null,
      ),
    );
  // What brings many others together is where things happen, and what many others use is what they stand on. What has the words of the
  // question in it is what is asked for.
  const said = texts.map(
    (t) => new Set((t.lines.join("\n").match(imports) ?? []).flatMap((l) => l.match(/\w+/g) ?? [])),
  );
  const used = new Map<string, number>();
  const alike = new Map<string, number>();
  for (const words of said) for (const w of words) used.set(w, (used.get(w) ?? 0) + 1);
  for (const t of texts) alike.set(calledBy(t.name), (alike.get(calledBy(t.name)) ?? 0) + 1);
  texts.forEach((t, i) => {
    // Of twenty files that are all called "utils", nobody can tell which one is meant.
    const own = calledBy(t.name);
    t.score +=
      1.6 * Math.log2(1 + [...said[i]].filter((w) => w !== own && alike.has(w)).length) +
      Math.log2(1 + (used.get(own) ?? 0) / (alike.get(own) ?? 1) ** 2) +
      0.8 * Math.log2(1 + t.lines.length / 50) -
      (helper.test(t.name) ? 3 : 0);
    if (wanted.length) {
      const low = t.lines.join("\n").toLowerCase();
      for (const w of wanted) t.score += 1.5 * Math.log2(low.split(w).length);
    }
    if (beside.test(t.name) && t.score > 0) t.score *= 0.4;
  });
  texts.sort((a, b) => b.score - a.score);
  return { all, texts, readme };
}

/** A few lines of a file as they are given to whoever reads them, each with its number. */
export const numbered = (t: Text, from = 1, to = t.lines.length) =>
  t.lines
    .slice(from - 1, to)
    .map((l, i) => `${from + i}\t${l.length > 400 ? l.slice(0, 400) + " …" : l}`)
    .join("\n");
export const piece = (t: Text, from = 1, to = t.lines.length) =>
  `<file name="${t.name}" lines="${t.lines.length}">\n${from > 1 ? "[…]\n" : ""}${numbered(t, from, to)}${to < t.lines.length ? "\n[…]" : ""}\n</file>`;

const defines =
  /^\s{0,4}(?:(?:export|default|pub(?:\([\w:]+\))?|static|inline|async|unsafe|extern|virtual|constexpr|abstract|public|private|protected|final)\s+)*(?:def|class|function|fn|func|struct|enum|union|trait|impl|interface|type|module|namespace|typedef)\b|^(?:export\s+)?const \w+ = .*(?:=>|\bfunction\b)|^if __name__\b/;
const definesC = /^(?!\s|else\b|if\b|for\b|while\b|return\b|#|\/\/|\*)[\w:<>*&,[\]~\s]+\([^;]*$/;
/** Where something is defined in it. When there is no room for all of it, what stands at the top level comes first. */
export function outline(t: Text, most = 160): string {
  const c = cLike.test(t.name);
  let all = t.lines.flatMap((l, i) => (defines.test(l) || (c && definesC.test(l)) ? [{ l, n: i + 1 }] : []));
  if (all.length > most) {
    const top = all.filter((x) => !/^\s/.test(x.l)).slice(0, most);
    const inner = all.filter((x) => /^\s/.test(x.l)).slice(0, most - top.length);
    all = [...top, ...inner].sort((a, b) => a.n - b.n);
  }
  return all.map(({ l, n }) => `${n}\t${l.trimEnd().slice(0, 140)}`).join("\n");
}
/** The outlines of what is most telling: of the first ones all of it, of many others the main lines. */
export function outlines(texts: Text[]) {
  let left = OUTLINE;
  return texts.flatMap((t, i) => {
    const o =
      left > 500 && `<outline name="${t.name}" lines="${t.lines.length}">\n${outline(t, i < 6 ? 120 : 20)}\n</outline>`;
    if (!o || o.length > left) return [];
    left -= o.length;
    return [o];
  });
}
/** The names of its files, the top ones first. Of a very large program the folders, and how much is in each. */
export function listed(all: string[], most = 700) {
  let names = all;
  if (all.length > most) {
    const program = all.filter((n) => !beside.test(n));
    const folders = new Map<string, number>();
    for (const n of program) {
      const at = dirname(n);
      folders.set(at, (folders.get(at) ?? 0) + 1);
    }
    names = [
      ...program.filter((n) => n.split("/").length < 3).slice(0, most / 2),
      ...[...folders]
        .filter(([at]) => at !== ".")
        .slice(0, most / 2)
        .map(([at, n]) => `${at}/ (${n} ${n === 1 ? "file" : "files"})`),
      `[… ${all.length} files in all]`,
    ];
  }
  return `<names>\n${names.join("\n")}\n</names>`;
}

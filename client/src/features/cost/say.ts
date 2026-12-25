// What the numbers of a line mean, in sentences: only what they support, and what the source beside them explains.
import {
  cycles,
  FAR,
  NEAR,
  plain,
  REFS,
  TIME,
  TIMES,
  TURNS,
  WORK,
  WRONG,
  type Cost,
  type Sum,
} from "../../../../shared/cost.ts";

export type Metric = "work" | "near" | "wrong" | "time" | "times";
/** The number that is looked at, out of a line's. */
export const of = (s: Sum, m: Metric) => s[{ work: WORK, near: NEAR, wrong: WRONG, time: TIME, times: TIMES }[m]];

/** 1,234 · 12,300 · 1.23 million */
export const long = (n: number) =>
  n < 1e6 ? Math.round(n).toLocaleString("en") : n < 1e9 ? `${three(n / 1e6)} million` : `${three(n / 1e9)} billion`;
/** The same for a narrow column: 1,234 · 12.3 k · 1.23 M */
export const short = (n: number) =>
  n < 1e4
    ? Math.round(n).toLocaleString("en")
    : n < 1e6
      ? `${three(n / 1e3)} k`
      : n < 1e9
        ? `${three(n / 1e6)} M`
        : `${three(n / 1e9)} G`;
const three = (x: number) => (x >= 100 ? x.toFixed(0) : x >= 10 ? x.toFixed(1) : x.toFixed(2)).replace(/\.0+$/, "");
export const time = (ns: number) =>
  ns < 1e3
    ? `${Math.round(ns)} ns`
    : ns < 1e6
      ? `${three(ns / 1e3)} µs`
      : ns < 1e9
        ? `${three(ns / 1e6)} ms`
        : `${three(ns / 1e9)} s`;
export const shown = (n: number, m: Metric) => (m === "time" ? time(n) : short(n));
export const share = (part: number, whole: number) =>
  !whole
    ? ""
    : part / whole >= 0.995
      ? "100%"
      : part / whole >= 0.1
        ? `${Math.round((100 * part) / whole)}%`
        : `${((100 * part) / whole).toFixed(1)}%`;
/** "every one", "one in 16", "one in 1,300" */
const oneIn = (part: number, whole: number) => {
  const k = whole / part;
  return k < 1.12 ? "nearly every one" : k < 1.75 ? "two in three" : `one in ${Math.round(k).toLocaleString("en")}`;
};
const every = (part: number, turns: number) => {
  const k = turns / part;
  return k < 0.67
    ? `${(part / turns).toFixed(1)} times in each turn`
    : k < 1.15
      ? "every time around"
      : `once in ${Math.round(k).toLocaleString("en")} turns`;
};

const indent = (l: string) => /^\s*/.exec(l)![0].replace(/\t/g, "    ").length;
/** The loops a line stands in, the innermost first, with the variable each one moves. */
export function loops(source: string[], line: number): { line: number; moves: string }[] {
  const out: { line: number; moves: string }[] = [];
  const here = source[line - 1] ?? "";
  const own = /^\s*(?:for|while)\b/.test(here);
  let edge = indent(here) + (own ? 1 : 0);
  for (let n = own ? line : line - 1; n > 0; n--) {
    const l = source[n - 1] ?? "";
    if (!l.trim() || indent(l) >= edge) continue;
    const m =
      /^\s*(?:for\s*\(\s*(?:[\w:<>*&\s]+?[\s*&])?(\w+)\s*=|for\s*\((?:[\w:<>*&\s]+?[\s*&])(\w+)\s*:|while\s*\(\s*(?:\w+\s*[<>!]=?\s*)?(\w+)|for\s+(\w+)\s+in\b)/.exec(
        l,
      );
    edge = indent(l);
    if (m) out.push({ line: n, moves: m[1] ?? m[2] ?? m[3] ?? m[4] });
    else if (/^\S.*[({]\s*$|^\S.*\)\s*$/.test(l)) break; // the head of the function
  }
  return out;
}
/** How the innermost loop walks through each table of rows and columns that a line names: `b[k][j]`, while k moves, across. */
export function walks(text: string, moves: string): { what: string; way: "along" | "across" }[] {
  const has = (s: string) => new RegExp(`\\b${moves}\\b`).test(s);
  return [...text.matchAll(/\w+(?:(?:->|\.)\w+)*\s*\[([^[\]]+)\]\s*\[([^[\]]+)\]/g)].flatMap(([what, row, column]) =>
    has(row) === has(column) ? [] : [{ what, way: has(row) ? ("across" as const) : ("along" as const) }],
  );
}

/** A sentence in pieces: what stands between backticks is code. */
export const parts = (s: string) =>
  s
    .split("`")
    .map((text, i) => ({ text, code: i % 2 > 0 }))
    .filter((p) => p.text);
/** All there is to say about one line, with code between backticks. Empty when it cost nothing and nothing was expected of it. */
export function say(c: Cost, path: string, line: number, source: string[]): string[] {
  const lines = c.files[path] ?? [];
  const at = (n: number) => lines.find(([l]) => l === n)?.[1];
  const s = at(line);
  const text = source[line - 1] ?? "";
  const from = c.calls
    .filter((k) => c.fns[k.from]?.path === path && k.line === line)
    .sort((a, b) => b.all[c.kind === "times" ? TIME : WORK] - a.all[c.kind === "times" ? TIME : WORK]);
  const out: string[] = [];
  if (c.kind === "times") {
    if (!s) return [];
    out.push(
      s[TIMES] === 1
        ? `Ran once and took ${time(s[TIME])}: ${share(s[TIME], c.total[TIME])} of all the time.`
        : `Ran ${long(s[TIMES])} times and took ${time(s[TIME])}: ${share(s[TIME], c.total[TIME])} of all the time, ${time(s[TIME] / s[TIMES])} each time.`,
    );
    for (const k of from.slice(0, 2))
      out.push(`${name(c, k.to)} was called ${times(k.count)} from here and took ${time(k.all[TIME])} more.`);
    return out;
  }
  if (!s) {
    const f = c.fns.filter((x) => x.path === path && x.line && x.line <= line).sort((a, b) => b.line! - a.line!)[0];
    const code = /[;)]\s*(\/\/.*)?$/.test(text) && !/^\s*(\/\/|#|\*|\/\*)/.test(text);
    const reached = f && lines.some(([n]) => n > line);
    return code && reached && c.opt !== "-O0"
      ? ["The compiler left nothing of this line, or made it part of another one."]
      : [];
  }
  const around = loops(source, line);
  // At the end of each turn a loop asks whether to go on: as often as it asks, it has turned.
  const inner = around[0];
  const asked = inner && at(inner.line)?.[TURNS];
  const turns = asked && asked > 1 && s[WORK] / asked > 0.4 ? asked : 0;
  const part = s[WORK] * 1000 > c.total[WORK] ? `, ${share(s[WORK], c.total[WORK])} of all` : "";
  out.push(
    `${long(s[WORK])} ${s[WORK] === 1 ? "instruction" : "instructions"}${part}${turns && inner.line !== line ? `: ${Math.round(s[WORK] / turns)} in each of ${long(turns)} turns` : ""}.`,
  );
  // What a library has put here is in the line's own number. What the reader's functions cost has lines of its own.
  const taken = from.filter((k) => !k.count && !c.fns[k.to].path && k.all[WORK] * 4 > s[WORK]);
  if (taken.length)
    out.push(
      `${share(taken[0].all[WORK], s[WORK])} of that is the work of ${name(c, taken[0].to)}, which the compiler has put in here.`,
    );
  if (s[NEAR] >= 100 && s[NEAR] * 500 > c.total[NEAR]) {
    out.push(
      turns && inner.line !== line
        ? `It missed the first cache ${long(s[NEAR])} times: ${every(s[NEAR], turns)}.`
        : `Of ${long(s[REFS])} values it read or wrote, ${long(s[NEAR])} were not in the first cache: ${oneIn(s[NEAR], s[REFS])}.`,
    );
    const ways = inner ? walks(text, inner.moves) : [];
    const across = ways.find((w) => w.way === "across");
    const often = turns ? s[NEAR] / turns : s[NEAR] / s[REFS];
    const size = c.near?.line ?? 64;
    if (across && often > 0.4)
      out.push(
        `While \`${inner!.moves}\` moves, \`${across.what}\` goes from row to row: each step jumps over a whole row, to a line of the cache that is not there. Along a row, one line of ${size} bytes would serve several steps.`,
      );
    else if (ways.length && !across && often < 0.6)
      out.push(
        `While \`${inner!.moves}\` moves, \`${ways[0].what}\` goes along a row: a line of ${size} bytes is fetched once and serves the next steps too.`,
      );
    if (s[FAR] * 2 > s[NEAR])
      out.push("Most of these came from memory itself, which takes about a hundred cycles each time.");
  }
  if (s[TURNS] >= 200 && s[WRONG] * 50 > s[TURNS]) {
    out.push(
      `The processor guessed ${long(s[TURNS])} times which way this goes, and ${oneIn(s[WRONG], s[TURNS])} was wrong.`,
    );
    if (s[WRONG] * 6 > s[TURNS])
      out.push("Nothing in the data told it what comes next. In sorted data the answer is the same for a long time.");
  }
  for (const k of from.filter((k) => k.count || c.fns[k.to].path).slice(0, 2))
    if (k.all[WORK] * 200 > c.total[WORK])
      out.push(
        k.count
          ? `${name(c, k.to)} was called ${times(k.count)} from here: ${long(k.all[WORK])} instructions more.`
          : `Instead of calling ${name(c, k.to)}, the compiler has put it in here: ${long(k.all[WORK])} instructions more.`,
      );
  return out;
}
const times = (n: number) => (n === 1 ? "once" : n === 2 ? "twice" : `${long(n)} times`);
const name = (c: Cost, i: number) => `\`${plain(c.fns[i].name)}\``;
/** The whole program in a few facts. */
export function whole(c: Cost): { text: string; about?: string }[] {
  const t = c.total;
  if (c.kind === "times")
    return [
      {
        text: `${time(t[TIME])} in ${long(t[TIMES])} lines`,
        about:
          "Counting takes time too, the more the shorter the lines are. Compare the lines with each other, not with a clock.",
      },
    ];
  const kb = (n: number) => (n >= 1 << 20 ? `${n >> 20} MB` : `${n >> 10} KB`);
  return [
    { text: `${long(t[WORK])} instructions` },
    {
      text: `${long(t[NEAR])} of ${long(t[REFS])} values were not in the first cache`,
      about:
        c.near && c.far
          ? `Counted with a first cache of ${kb(c.near.size)}, ${c.near.ways} ways, lines of ${c.near.line} bytes, and a last one of ${kb(c.far.size)}. ${long(t[FAR])} values came from memory.`
          : undefined,
    },
    { text: `${long(t[WRONG])} of ${long(t[TURNS])} guesses were wrong` },
    {
      text: `about ${long(cycles(t))} cycles`,
      about:
        "An estimate: one for each instruction, ten for a value that was not in the first cache and for a wrong guess, a hundred for one from memory.",
    },
  ];
}
/** "−87%" against the time before, or nothing when it is as good as the same. */
export function change(now: number, before: number | undefined): { text: string; better: boolean } | null {
  if (before === undefined || !(before > 0) || Math.max(now, before) < 50) return null;
  const d = now / before - 1;
  if (Math.abs(d) < 0.02) return null;
  return {
    text: d < 0 ? `−${Math.round(-d * 100)}%` : d >= 9 ? `×${Math.round(d + 1)}` : `+${Math.round(d * 100)}%`,
    better: d < 0,
  };
}

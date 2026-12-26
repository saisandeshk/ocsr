// Cells: a Python text cut up by lines that begin with "# %%". A notebook (.ipynb) is shown and edited as such a text, too.
// Here is what both sides must agree on: where a cell begins, what is in it, which cell is which after an edit, and
// what people write in cells that is not Python.
import type { About, Answer, Question } from "./know.ts";
import { compare } from "./merge.ts";
import type { Shape } from "./types.ts";

export type Kind = "code" | "text" | "raw";
/** One cell of a text. Lines count from 1. */
export type Cut = {
  /** The line of its mark; 0 for a program's beginning before the first mark. */ mark: number;
  kind: Kind;
  title: string;
  /** What is in it, without empty lines around. `to` is before `from` when there is nothing. */ from: number;
  to: number;
  /** The last line before the next mark. */ end: number;
};

const MARK = /^# ?%%+(?:[ \t]+(.*)|)$/;
const IN = /^# In ?\[[\d ]*\]:?\s*$/;
export const isNotebook = (path: string) => /\.ipynb$/i.test(path);
/** Whether a file is worked on in cells. */
export const hasCells = (path: string, text: string) =>
  isNotebook(path) || (/\.py$/i.test(path) && /^# ?(?:%%+(?:[ \t]|$)|In ?\[[\d ]*\])/m.test(text));
/** What a mark says about its cell, or null when the line is none. */
export function markOf(line: string, notebook = false): { kind: Kind; title: string } | null {
  if (line[0] !== "#") return null;
  const m = MARK.exec(line.trimEnd());
  if (!m) return !notebook && IN.test(line) ? { kind: "code", title: "" } : null;
  const t = /\[(markdown|md|raw)\]/i.exec(m[1] ?? "");
  // jupytext writes what it knows about a cell behind its title: tags=["a"] key="value".
  const title = (m[1] ?? "")
    .replace(/\[(markdown|md|raw)\]/i, "")
    .replace(/(^|\s)\w[\w.-]*=(["[{]).*$/, "")
    .trim();
  return { kind: !t ? "code" : t[1].toLowerCase() === "raw" ? "raw" : "text", title };
}
/** Every cell of a text, in order. */
export function cut(lines: string[], notebook = false): Cut[] {
  const out: Cut[] = [];
  const add = (mark: number, end: number, m: { kind: Kind; title: string }) => {
    let from = mark + 1;
    let to = end;
    while (from <= to && !lines[from - 1].trim()) from++;
    while (to >= from && !lines[to - 1].trim()) to--;
    out.push({ mark, ...m, from, to, end });
  };
  let at = 0;
  let last: { kind: Kind; title: string } = { kind: "code", title: "" };
  for (let i = 1; i <= lines.length; i++) {
    const m = markOf(lines[i - 1], notebook);
    if (!m) continue;
    // Before the first mark: a program's imports are a cell, a comment about the file is none.
    if (at || lines.slice(0, i - 1).some((l) => l.trim() && !(l[0] === "#" && !notebook))) add(at, i - 1, last);
    at = i;
    last = m;
  }
  if (at || (notebook && lines.some((l) => l.trim()))) add(at, lines.length, last);
  return out;
}

/* ── What is in a cell, as a notebook has it ─────────────────────────────── */

// A line of the cell that looks like a mark gets one more #, and loses it on the way back.
const hide = (l: string) => (/^#+ ?%%/.test(l) ? "#" + l : l);
const show = (l: string) => (/^##+ ?%%/.test(l) ? l.slice(1) : l);
const LONG = /^[rRuU]?("""|''')/;
/** The source of a cell: its code, or its text without the signs that make it a comment. */
export function sourceOf(lines: string[], c: Cut, notebook = false): string {
  const own = lines.slice(c.from - 1, c.to);
  if (c.kind === "code") return (notebook ? own.map(show) : own).join("\n");
  const q = !notebook && LONG.exec(own[0] ?? "")?.[1];
  if (q) {
    const text = own.join("\n");
    const end = text.lastIndexOf(q);
    const from = text.indexOf(q) + 3;
    return text.slice(from, end >= from ? end : undefined).replace(/^\n|\n$/g, "");
  }
  return own.map((l) => show(l).replace(/^# ?/, "")).join("\n");
}
/** A cell of a notebook as it stands in the text, with its mark and without the empty line after it. */
export function printed(c: { kind: Kind; title?: string; source: string }): string {
  const mark = ["# %%", c.title, { code: "", text: "[markdown]", raw: "[raw]" }[c.kind]].filter(Boolean).join(" ");
  if (!c.source) return mark;
  const lines = c.source.replace(/\r\n?/g, "\n").split("\n");
  return [mark, ...(c.kind === "code" ? lines : lines.map((l) => (l ? "# " + l : "#"))).map(hide)].join("\n");
}
/** What two cells must share to be the same one, unchanged. Empty lines at the end do not count. */
export const keyOf = (c: { kind: Kind; title?: string; source: string }) =>
  `${c.kind}\0${c.title || ""}\0${c.source.replace(/\r\n?/g, "\n").replace(/^(?:[ \t]*\n)+|\s+$/g, "")}`;

/** Which of the old cells each new one is, or -1. An unchanged cell is itself wherever it went; between two that did not
 *  change, one that did is the one that stood there. */
export function align(old: string[], now: string[]): number[] {
  const to = new Array<number>(now.length).fill(-1);
  const free = new Set(old.keys());
  const pair = (a: number, b: number) => {
    to[b] = a;
    free.delete(a);
  };
  const hunks = compare(old, now);
  let a = 0;
  let b = 0;
  for (const h of [...hunks, { a0: old.length, a1: 0, b0: now.length, b1: 0 }]) {
    while (a < h.a0) pair(a++, b++);
    a = h.a1;
    b = h.b1;
  }
  const moved = new Map<string, number[]>();
  for (const i of free) moved.set(old[i], [...(moved.get(old[i]) ?? []), i]);
  now.forEach((k, j) => {
    const i = to[j] < 0 && moved.get(k)?.shift();
    if (typeof i === "number") pair(i, j);
  });
  const kind = (k: string) => k.slice(0, k.indexOf("\0"));
  for (const h of hunks) {
    const A = range(h.a0, h.a1).filter((i) => free.has(i));
    const B = range(h.b0, h.b1).filter((j) => to[j] < 0);
    if (A.length === B.length) {
      A.forEach((i, n) => kind(old[i]) === kind(now[B[n]]) && pair(i, B[n]));
      continue;
    }
    // Some came or went as well: the ones that are most alike belong together, in order.
    const all = A.flatMap((i) => B.map((j) => ({ i, j, like: alike(old[i], now[j]) })))
      .filter((x) => x.like > 0.25)
      .sort((x, y) => y.like - x.like);
    for (const { i, j } of all) if (free.has(i) && to[j] < 0) pair(i, j);
  }
  return to;
}
const range = (a: number, b: number) => Array.from({ length: Math.max(0, b - a) }, (_, i) => a + i);
/** From 0 to 1: how much two cells share. */
function alike(a: string, b: string) {
  if (a.slice(0, 4) !== b.slice(0, 4)) return 0;
  if (a.startsWith(b) || b.startsWith(a)) return 0.5 + Math.min(a.length, b.length) / Math.max(a.length, b.length) / 2;
  const words = (s: string) => new Set(s.slice(5).match(/\w+|[^\s\w]/g) ?? []);
  const [x, y] = [words(a), words(b)];
  let n = 0;
  for (const w of x) if (y.has(w)) n++;
  return n / Math.max(1, x.size + y.size - n);
}

/* ── What people write in cells that is not Python ───────────────────────── */

/** A line, or several joined by backslashes, that is not Python: `!ls`, `files = !ls`, `%time f()`, `np.dot?`. */
export type Special = {
  line: number;
  to: number;
  indent: string;
  /** "files = " */ set: string;
  sign: "!" | "%" | "?";
  name: string;
  rest: string;
};
const SET = /^([A-Za-z_][\w.]*(?:\s*,\s*[A-Za-z_][\w.]*)*\s*=\s*)([!%])(?=[\w./~({$"'])/;
const PIP = /^(?:pip3?|conda|uv pip)\s+(?:install|uninstall|list|show|freeze)\b/;
const ASKS = /^(\?\??)([A-Za-z_*][\w.*]*)\s*$|^([A-Za-z_*][\w.*]*(?:[[(][^#?]*[\])][\w.]*)*)(\?\??)\s*$/;

function special(text: string): Pick<Special, "set" | "sign" | "name" | "rest"> | null {
  if (text[0] === "!") return { set: "", sign: "!", name: "", rest: text.replace(/^!!?/, "") };
  if (PIP.test(text)) {
    const [, name, rest] = /^(\S+(?: pip)?)\s+([^]*)$/.exec(text)!;
    return { set: "", sign: "%", name: name === "conda" ? name : "pip", rest };
  }
  const s = SET.exec(text);
  const from = s ? s[0].length : text[0] === "%" ? 1 : 0;
  if (from && (s?.[2] ?? "%") === "%") {
    const m = /^([\w.]+)[ \t]*([^]*)$/.exec(text.slice(from));
    return m && { set: s?.[1] ?? "", sign: "%", name: m[1], rest: m[2] };
  }
  if (s) return { set: s[1], sign: "!", name: "", rest: text.slice(from) };
  const q = text.includes("?") && ASKS.exec(text);
  return q ? { set: "", sign: "?", name: q[2] ?? q[3], rest: q[1] ?? q[4] } : null;
}
/** Finds them by reading along: a line inside brackets or a long string belongs to what began before it. */
export function specials(lines: string[]): Special[] {
  const out: Special[] = [];
  let depth = 0;
  let long = "";
  let joined = false;
  for (let n = 0; n < lines.length; n++) {
    const l = lines[n];
    let i = 0;
    if (!depth && !long && !joined) {
      const indent = /^\s*/.exec(l)![0];
      let to = n;
      let text = l.slice(indent.length);
      if (text && special(text)) {
        while (/\\\s*$/.test(text) && to + 1 < lines.length) text = text.replace(/\\\s*$/, " ") + lines[++to].trim();
        out.push({ line: n + 1, to: to + 1, indent, ...special(text.trimEnd())! });
        n = to;
        continue;
      }
    }
    joined = false;
    for (; i < l.length; i++) {
      const c = l[i];
      if (long) {
        if (c === "\\") i++;
        else if (l.startsWith(long, i)) {
          i += 2;
          long = "";
        }
      } else if (c === "#") break;
      else if (c === '"' || c === "'") {
        if (l.startsWith(c + c + c, i)) {
          long = c + c + c;
          i += 2;
        } else for (i++; i < l.length && l[i] !== c; i++) if (l[i] === "\\") i++;
      } else if ("([{".includes(c)) depth++;
      else if (")]}".includes(c)) depth = Math.max(0, depth - 1);
      else if (c === "\\" && i === l.length - 1) joined = true;
    }
  }
  return out;
}
/** `%%bash -e` on the first line: the whole cell belongs to it. */
export function cellMagic(source: string) {
  const m = /^(?:[ \t]*\n)*%%(\w+|!)[ \t]*([^\n]*)(?:\n|$)/.exec(source);
  return m && { name: m[1] === "!" ? "sx" : m[1], args: m[2].trim(), body: source.slice(m[0].length), head: m[0] };
}
/** Cells that begin with one of these hold Python all the same. */
export const ofPython = new Set(["time", "timeit", "capture", "prun", "debug", "memit", "mprun"]);

/** A cell as Python can read it. Every line keeps its number. */
export function translate(source: string): { code: string; how?: { name: string; args: string; body: string } } {
  const m = cellMagic(source);
  if (m && !ofPython.has(m.name)) return { code: "", how: { name: m.name, args: m.args, body: m.body } };
  const text = m ? m.head.replace(/[^\n]/g, "") + m.body : source;
  const lines = text.split("\n");
  for (const s of specials(lines)) {
    const say = (f: string, ...a: string[]) => `${s.indent}${s.set}__cells__.${f}(${a.map((x) => JSON.stringify(x))})`;
    lines[s.line - 1] =
      s.sign === "!"
        ? say(s.set ? "lines" : "shell", s.rest)
        : s.sign === "?"
          ? say("about", s.name, s.rest)
          : say("magic", s.name, s.rest);
    lines.fill("", s.line, s.to);
  }
  return { code: lines.join("\n"), ...(m ? { how: { name: m.name, args: m.args, body: "" } } : {}) };
}
/** The text as a language server may see it: the same lines, as long as before, with Python where there was none. */
export function masked(lines: string[], notebook = false): string[] {
  const out = [...lines];
  const blank = (from: number, to: number) => {
    for (let i = from; i <= to; i++) out[i - 1] = " ".repeat(lines[i - 1].length);
  };
  for (const c of cut(lines, notebook)) {
    if (c.to < c.from) continue;
    if (c.kind !== "code") {
      if (notebook || !LONG.test(lines[c.from - 1]))
        for (let i = c.from; i <= c.to; i++) if (lines[i - 1][0] !== "#") blank(i, i);
      continue;
    }
    const own = lines.slice(c.from - 1, c.to);
    const m = /^%%(\w+|!)/.exec(own[0]);
    if (m) {
      blank(c.from, ofPython.has(m[1]) ? c.from : c.to);
      if (!ofPython.has(m[1])) continue;
      own[0] = "";
    }
    for (const s of specials(own)) {
      const at = c.from + s.line - 2;
      blank(at + 1, c.from + s.to - 1);
      // `%time x = f()` makes an x.
      const timed =
        s.sign === "%" && !s.set && s.line === s.to && /^%time(it)? +(?=[^\s-])/.exec(lines[at].trimStart());
      const asked = s.sign === "?" && s.line === s.to && /^([^?*]+)\?+\s*$/.exec(lines[at]);
      out[at] = asked
        ? asked[1].padEnd(lines[at].length)
        : timed
          ? s.indent + "0;".padEnd(timed[0].length) + lines[at].slice(s.indent.length + timed[0].length)
          : (s.indent + s.set + (s.set ? "[]" : "0")).padEnd(lines[at].length);
    }
  }
  return out;
}

/* ── Controls ────────────────────────────────────────────────────────────── */

/** What ipywidgets says of a control, or of a part of one such as its layout: `_model_name`, `value`, `children` and so on.
 *  Where it means another one it says "IPY_MODEL_<name>". What an Output holds is not in here: it is a cell of that name. */
export type Control = Record<string, unknown>;
/** Nobody listens to it: it comes from the file, or its session has ended. */
export const DEAD = "_dead";
export const partOf = (v: unknown) => (typeof v === "string" && v.startsWith("IPY_MODEL_") ? v.slice(10) : undefined);
/** The names of all it is made of. */
export function* partsOf(v: unknown): Iterable<string> {
  const name = partOf(v);
  if (name) yield name;
  else if (v && typeof v === "object") for (const x of Object.values(v)) yield* partsOf(x);
}
/** What moves along when these values of a control change, because jslink() has tied it to them. */
export function* tied(all: Iterable<Control>, name: string, state: Control): Iterable<[string, Control]> {
  for (const l of all) {
    if (l._model_name !== "LinkModel" && l._model_name !== "DirectionalLinkModel") continue;
    const [a, b] = [l.source, l.target] as [string, string][];
    if (partOf(a?.[0]) === name && a[1] in state) yield [partOf(b?.[0])!, { [b[1]]: state[a[1]] }];
    else if (l._model_name === "LinkModel" && partOf(b?.[0]) === name && b[1] in state)
      yield [partOf(a?.[0])!, { [a[1]]: state[b[1]] }];
  }
}

/* ── What a cell gives ───────────────────────────────────────────────────── */

/** Something too large to send along: it is at /api/cells/data/<ref>. */
export type Ref = { ref: string; size: number };
/** By kind, "text/html" and so on. Pictures are always refs, the rest when it is long. */
export type Data = Record<string, string | Ref>;
export type Call = {
  name: string;
  /** In a cell: which one, and the line in it. */ cell?: string;
  /** A file of the workspace, or a full path elsewhere. */ path?: string;
  line?: number;
  /** Columns from 0 of what was being worked out, on that line. */ from?: number;
  to?: number;
  text?: string;
  /** Written by the owner, not by a library. */ own?: boolean;
  /** It called itself so many times more. */ again?: number;
  /** So many calls after it are left out. */ skipped?: number;
};
/** What went wrong, and what it came from, the last thing first. */
export type Wrong = {
  name: string;
  text: string;
  calls: Call[];
  link?: "cause" | "during" | "part";
  /** A module that is not there, and whether the desk can add it. */ missing?: string;
  offer?: boolean;
};
export type Text = {
  t: "text";
  /** With color codes; each line begins without color. */ lines: string[];
  /** Standard error. */ err?: boolean;
  /** So many lines were left out before line `at`. */ gap?: { at: number; lines: number };
};
export type Shown = {
  t: "show";
  data: Data;
  /** The value of the last line, not something shown on the way. */ value?: boolean;
  /** The same picture for a dark page. */ dark?: Ref;
  /** The one for the other page is still being drawn. */ later?: boolean;
  size?: [number, number];
  /** It can be opened as a table, while the session lives. */ table?: { id: string; about: string };
  /** It brings scripts of its own: this is shown in a frame that has no rights here. */ live?: Ref;
  /** What draws it: the library's own script. */ script?: Ref;
  /** It is a control: its name. */ control?: string;
};
export type Failure = { t: "error"; wrong: Wrong[]; /** As it was saved, when nothing more is known. */ text?: string };
export type Output = Text | Shown | Failure;

export type Phase = "waiting" | "running" | "done" | "failed" | "stopped";
/** What is known of one cell but for its outputs. */
export type Facts = {
  phase?: Phase;
  /** Which run it was, counted from the session's beginning. */ n?: number | null;
  ms?: number;
  /** When it began, by the server's clock. */ began?: number;
  /** Which code it ran, as `printOf` says it: when another stands there now, the results are of before. */ ran?: string;
  /** The results are of the run before this one: nothing has come yet. */ old?: boolean;
  /** It waits for an answer. */ asks?: { prompt: string; secret: boolean };
  /** What its lines made, counted from its first. */ made?: Shape[];
  /** The pictures a notebook keeps beside a text cell, by name: their refs. */ files?: Record<string, string>;
};
/** `id` is a name between desk and window, nobody sees it. */
export type CellState = { id: string; facts: Facts; outputs: Output[] };
export type SessionState = {
  phase: "none" | "starting" | "idle" | "busy" | "ended";
  /** An interrupt is on its way; the next one ends the session. */ stopping?: boolean;
  /** "3.13.2" */ python?: string;
  /** Where it lives, for those who want to know. */ exe?: string;
  /** When it began, by the server's clock. */ since?: number;
  /** Why it ended, or could not begin. */ why?: string;
};
export type Named = {
  name: string;
  type: string;
  size?: string;
  value?: string;
  /** Can be opened as a table. */ table?: boolean;
};
/** Rows [from, …) of a table that lives in the session. */
export type Page = {
  columns: { name: string; number: boolean }[];
  rows: string[][];
  index: string[];
  from: number;
  total: number;
  /** Columns there are, when not all are sent. */ wide?: number;
};

/** What changed about one cell. */
export type Change = {
  id: string;
  facts?: Facts;
  /** How many outputs there are now. */ count: number;
  /** These are new, or other than before. */ at?: [number, Output][];
  /** The lines of output `i` from line `from` on. */ text?: {
    i: number;
    from: number;
    lines: string[];
    gap?: Text["gap"];
  }[];
};
export function change(cell: CellState, c: Change) {
  if (c.facts) cell.facts = c.facts;
  for (const [i, o] of c.at ?? []) cell.outputs[i] = o;
  for (const { i, from, lines, gap } of c.text ?? []) {
    const o = cell.outputs[i] as Text;
    cell.outputs[i] = { ...o, lines: [...o.lines.slice(0, from), ...lines], gap };
  }
  cell.outputs.length = c.count;
}
/** What the server says about one file. */
export type Said = {
  /** Everything there is, for a window that comes. */ all?: CellState[];
  /** Cells the window has a new name for, though the desk knows them: its name → ours. */ same?: Record<
    string,
    string
  >;
  cells?: Change[];
  /** What is new about controls, by name; null: it is closed. */ controls?: Record<string, Control | null>;
  /** The last move of this window that the desk knew of when it said this and what follows. */ heard?: number;
  /** Controls that were moved while a cell runs: their turn comes after it. */ waits?: string[];
  session?: SessionState;
  names?: Named[];
  /** The answer to question `n` of this window: null when there is no session, when it is at work or does not know. */
  knows?: { n: number; a: Answer | null };
  /** What a cell of this window asked with `name?`. */ about?: About;
  /** The server's clock. */ now?: number;
  /** The web address its file was taken from. */ from?: string;
  /** Results were written into the file: it had the first time, and has the second. */ at?: [from: number, to: number];
  fail?: string;
};
export type Known = { id: string; /** Left out when it is as it was. */ key?: string };
/** What a window asks for. */
export type Asks =
  /** All cells, in order, with the names the window gave them. `first`: it has only now read the file. */
  | { do: "cells"; cells: Known[]; first?: boolean }
  | { do: "run"; cells: { id: string; source: string }[] }
  | { do: "stop" }
  /** End the session; the next run begins a new one. */
  | { do: "end" }
  | { do: "clear"; ids: string[] }
  | { do: "answer"; text: string }
  /** A control has other values, or was pressed (`content`). Moves are numbered; `night`: the page is dark. */
  | { do: "move"; id: string; state?: Control; content?: object; n: number; night: boolean }
  /** Whether the window shows them, and wants to hear of changes. */
  | { do: "names"; on: boolean }
  /** What the session knows of what is being written: answered at once, or with null. */
  | { do: "know"; n: number; ask: Question };

/** A short name for a text, the same everywhere. */
export function print(text: string): string {
  let a = 0xdeadbeef;
  let b = 0x41c6ce57;
  for (let i = 0; i < text.length; i++) {
    const c = text.charCodeAt(i);
    a = Math.imul(a ^ c, 2654435761);
    b = Math.imul(b ^ c, 1597334677);
  }
  a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909);
  b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909);
  return ((b >>> 0) * 2097152 + (a >>> 11)).toString(36);
}
/** The same for the code of a cell, however many empty lines stand around it. */
export const printOf = (source: string) => print(source.replace(/^(?:[ \t]*\r?\n)+|\s+$/g, ""));

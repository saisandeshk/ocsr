// What a session is asked while somebody writes in a cell, and what it answers. The text says where one writes: behind
// `df.`, between the quotes of `df["`, among the arguments of `f(`, and which names mean something else there than in the
// session. What stands behind the names only the session knows (native/cells/ocsr_cells/know.py).
import { cellMagic, ofPython, specials } from "./cells.ts";

/** A call around the place where one writes, and the argument one is at: counted, or by its name. */
export type Called = {
  of: string;
  at: number | string;
  /** The table it works on, `sns.lineplot(data=df, x="`, or whatever its first argument is. */ data?: string;
  /** It was called `data=`. */ named?: true;
};
/** Names that are not those of the session: `mine` are local, `made` are made anew above, by a line that may not have run. */
type Around = { mine: string[]; made: Record<string, string> };
/** The value that is meant: an expression, or the `key` of one that is written between quotes. */
type Meant = {
  of?: string;
  key?: string;
  /** Between which commas: `df.loc[:, "a"]` is at 1. */ place?: number;
  calls?: Called[];
  /** In `{…}`, where only its keys can be names of columns. */ braces?: true;
};
export type Spot = Around &
  Meant & {
    /** Behind a point, between brackets, between quotes, or at a name that stands alone. */ at:
      "attr" | "key" | "text" | "name";
    /** What is written of it. */ typed: string;
    quote?: string;
  };
export type Question =
  | (Spot & { want: "list"; /** A file may be meant, if it is no column. */ file?: boolean })
  | (Around & Meant & { want: "tell" })
  | (Around & Meant & { want: "about"; name: string; source?: boolean })
  | (Around & { want: "call"; of: string; arg: number | string })
  /** Magics that the session has learned. */
  | { want: "magics" }
  /** Names of files alone: from the folder of the session, or from that of the file while there is none. */
  | { want: "files"; typed: string };

/** [what is written, kind, two words about it, 1: before what the text alone suggests, how it is written if not so]. */
export type Row = [name: string, kind: string, about: string, first: 0 | 1, code?: string];
export type Table = {
  columns: string[];
  types: string[];
  rows: string[][];
  index?: string[];
  high: number;
  wide: number;
};
/** Whether a column is one of numbers. */
export const numeric = (type: string) => /int|float|decimal|complex/i.test(type);
/** What something is now. */
export type Told = {
  /** "Tensor", "float32", "(4, 8)" */ what: string[];
  name?: string;
  value?: string;
  table?: Table;
  rows?: [string, string][];
  /** Rows there are besides. */ more?: number;
  sign?: string;
  /** What is written about it, as Markdown. */ doc?: string;
  /** The description goes on. */ rest?: boolean;
};
/** All there is to say about something: `name?` */
export type About = Told & {
  source?: string;
  path?: string;
  line?: number;
  /** The cell that made it. */ cell?: string;
  /** What `*load*?` found. */ names?: string[];
};
export type Answer = {
  list?: Row[];
  /** There are more: ask again with more letters. */ more?: boolean;
  tell?: Told;
  about?: About;
  call?: { label: string; parts: string[]; active: number; doc: string };
};

/* ── Reading ─────────────────────────────────────────────────────────────── */

type Token = { t: "name" | "number" | "text" | "sign" | "end"; s: string; from: number; to: number };
type Read = {
  all: Token[];
  /** It ends inside a string that begins there. */ text?: { quote: string; from: number };
  comment?: boolean;
  /** Where the field of an f-string ended. */ over?: number;
  /** It ends in a field of an f-string: what stood before the string. */ outer?: Token[];
};
const NAME = /[\p{L}\p{Nl}_][\p{L}\p{Nl}\p{M}\p{Nd}\p{Pc}]*/uy;
const QUOTE = /([rbuftRBUFT]{0,2})("""|'''|"|')/y;
const NUMBER = /\.?\d[\w.]*/y;
const SIGN = /:=|->|\*\*=?|\/\/=?|<<=?|>>=?|[-+*/%@&|^<>=!]=|[^]/y;
const KEYWORDS = new Set(
  "False None True and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield".split(
    " ",
  ),
);

/** The words of a cell up to `to`. Whatever stands after that may be half written. */
function read(code: string, to: number, from = 0, field = false): Read {
  const all: Token[] = [];
  let depth = 0;
  to = Math.min(to, code.length);
  for (let i = from; i < to;) {
    const has = (r: RegExp) => ((r.lastIndex = i), r.exec(code));
    const add = (t: Token["t"], s: string) => (
      all.push({ t, s, from: i, to: Math.min(to, i + s.length) }),
      (i += s.length)
    );
    const c = code[i];
    let m: RegExpExecArray | null;
    if (c === "\n") {
      if (depth || field) i++;
      else add("end", c);
    } else if (c === "\\" && code[i + 1] === "\n") i += 2;
    else if (/\s/.test(c)) i++;
    else if (c === "#") {
      const end = code.indexOf("\n", i);
      if (end < 0 || end >= to) return { all, comment: true };
      i = end;
    } else if ((m = has(QUOTE))) {
      const [all_, how, quote] = m;
      let p = i + all_.length;
      while (p < to && !code.startsWith(quote, p) && (quote[1] || code[p] !== "\n")) {
        if (code[p] === "\\") p += 2;
        else if (code[p] !== "{" || !/f|t/i.test(how)) p++;
        else if (code[p + 1] === "{") p += 2;
        else {
          const inner = read(code, to, p + 1, true);
          if (inner.over === undefined) return { ...inner, outer: all };
          p = inner.over + 1;
        }
      }
      if (p >= to) return { all, text: { quote: all_, from: i + all_.length } };
      add("text", code.slice(i, p + (code[p] === "\n" ? 0 : quote.length)));
    } else if ((m = has(NUMBER))) add("number", m[0]);
    else if ((m = has(NAME))) add("name", m[0]);
    else {
      const s = has(SIGN)![0];
      if ("([{".includes(s)) depth++;
      else if (")]}".includes(s)) {
        if (field && !depth) return { all, over: i };
        depth = Math.max(0, depth - 1);
      }
      add("sign", s);
    }
  }
  return { all };
}
const isName = (t?: Token) => t?.t === "name" && !KEYWORDS.has(t.s);
const closes = (t?: Token) => t?.t === "sign" && (t.s === ")" || t.s === "]");

/** The brackets that are open at the end, the innermost first. */
type Ring = {
  s: string;
  /** Which word it is. */ i: number;
  /** Commas since. */ commas: number;
  /** The word after the last of them. */ part: number;
};
function rings(all: Token[]): Ring[] {
  const out: Ring[] = [];
  let depth = 0;
  let commas = 0;
  let part = 0;
  for (let i = all.length - 1; i >= 0 && all[i].t !== "end"; i--) {
    if (all[i].t !== "sign") continue;
    const { s } = all[i];
    if (")]}".includes(s)) depth++;
    else if ("([{".includes(s)) {
      if (depth) depth--;
      else {
        out.push({ s, i, commas, part: commas ? part : i + 1 });
        commas = 0;
      }
    } else if (s === "," && !depth && !commas++) part = i + 1;
  }
  return out;
}
/** Where the bracket began that ends there. */
function opening(all: Token[], i: number) {
  for (let depth = 0; i >= 0; i--)
    if (all[i].t === "sign")
      if (")]}".includes(all[i].s)) depth++;
      else if ("([{".includes(all[i].s) && !--depth) return i;
  return -1;
}
/** The expression that ends before word `i`: names, points, calls and what stands between their brackets. */
function before(code: string, all: Token[], i: number): string {
  for (let j = i - 1; j >= 0;) {
    if (closes(all[j])) {
      j = opening(all, j);
      if (j > 0 && (isName(all[j - 1]) || closes(all[j - 1]))) {
        j--;
        continue;
      }
      return "";
    }
    if (!isName(all[j])) return "";
    if (all[j - 1]?.s === ".") {
      j -= 2;
      continue;
    }
    const text = code.slice(all[j].from, all[i - 1].to);
    return text.length < 500 ? text : "";
  }
  return "";
}
/** Whether a bracket holds the arguments of a call, or what is taken from a thing. */
const follows = (all: Token[], r?: Ring) => !!r && (isName(all[r.i - 1]) || closes(all[r.i - 1]));
const defines = (all: Token[], r?: Ring) => !!r && ["def", "class"].includes(all[r.i - 2]?.s);

function called(code: string, all: Token[], r: Ring): Called | null {
  const of = follows(all, r) && !defines(all, r) ? before(code, all, r.i) : "";
  if (!of) return null;
  const own = all[r.part];
  const at = isName(own) && all[r.part + 1]?.s === "=" ? own.s : r.commas;
  // What else is given already: up to the next comma that belongs to this call.
  let data: Pick<Called, "data" | "named"> = {};
  for (let i = r.i + 1, from = i, depth = 0; i < all.length; i++) {
    const { t, s } = all[i];
    if (t !== "sign") continue;
    if ("([{".includes(s)) depth++;
    else if (")]}".includes(s)) depth--;
    else if (s === "," && !depth) {
      const named = all[from].s === "data" && all[from + 1].s === "=";
      if (named || from === r.i + 1) {
        const text = before(code, all, i);
        const whole = text && all[named ? from + 2 : from].from === all[i - 1].to - text.length;
        if (whole) data = { data: text, ...(named ? { named: true } : {}) };
      }
      from = i + 1;
    }
  }
  return { of, at, ...data };
}
const callsIn = (code: string, all: Token[], open: Ring[]) =>
  open.filter((r) => r.s === "(").flatMap((r) => called(code, all, r) ?? []);

/** What a word between quotes may name, if it stands there on its own: a key, a column, an argument. */
function quoted(code: string, all: Token[]): Meant | null {
  let [r, ...outer] = rings(all);
  if (!r) return null;
  const alone = (r: Ring, end: number) =>
    r.part === end || (all[end - 1].s === "=" && r.part === end - 2 && r.s === "(" && follows(all, r));
  if (!alone(r, all.length)) return null;
  let braces: { braces?: true } = {};
  if (!follows(all, r)) {
    // df[["a", "b"]], df.groupby(["a", "b"]), df.rename(columns={"a": "b"})
    if (r.s === "{") braces = { braces: true };
    const inner = r;
    [r, ...outer] = outer;
    if (!r || !alone(r, inner.i)) return null;
  }
  if (!follows(all, r)) return null;
  if (r.s === "[") {
    const of = before(code, all, r.i);
    return of ? { of, place: r.commas } : null;
  }
  return { calls: callsIn(code, all, [r, ...outer]), ...braces };
}

/* ── Which names mean something else here ────────────────────────────────── */

type Line = { words: Token[]; indent: number };
function linesOf(code: string, all: Token[]): Line[] {
  const out: Line[] = [];
  let words: Token[] = [];
  for (const t of [...all, { t: "end" } as Token]) {
    if (t.t !== "end") words.push(t);
    else if (words.length) {
      out.push({ words, indent: words[0].from - (code.lastIndexOf("\n", words[0].from) + 1) });
      words = [];
    }
  }
  return out;
}
/** The names that a line makes. */
function makes({ words }: Line): string[] {
  const w = words[0].s === "async" ? words.slice(1) : words;
  const first = w[0]?.s ?? "";
  const names = (list: Token[]) => list.filter(isName).map((t) => t.s);
  if (first === "def" || first === "class") return names(w.slice(1, 2));
  const out = names(w.filter((_, i) => w[i + 1]?.s === ":="));
  if (first === "import" || first === "from") {
    let one: Token[] = [];
    for (const t of [...w.slice(w.findIndex((t) => t.s === "import") + 1), { s: "," } as Token]) {
      if (t.s !== ",") one.push(t);
      else {
        out.push(...names(one.slice(one.findIndex((x) => x.s === "as") + 1)).slice(0, 1));
        one = [];
      }
    }
  } else if (first === "for") {
    const end = w.findIndex((t) => t.s === "in");
    out.push(...names(w.slice(1, end < 0 ? undefined : end)));
  } else if (first === "with" || first === "except") out.push(...names(w.filter((_, i) => w[i - 1]?.s === "as")));
  else if (!KEYWORDS.has(first)) {
    let left: Token[] = [];
    let noted = false;
    for (let i = 0; i < w.length; i++) {
      const { s } = w[i];
      if ((s === "[" || s === "(") && (isName(w[i - 1]) || closes(w[i - 1]))) {
        // Something in a thing that is there: `d["a"] = 1`, `f(a=1)`.
        left.pop();
        for (let depth = 0; i < w.length; i++)
          if ("([{".includes(w[i].s)) depth++;
          else if (")]}".includes(w[i].s) && !--depth) break;
      } else if (s === ".") {
        left.pop();
        i++;
      } else if (s === "=" || (s === ":" && !noted) || /^([-+*/%@&|^]|\*\*|\/\/|<<|>>)=$/.test(s)) {
        out.push(...names(left));
        left = [];
        noted ||= s === ":";
      } else left.push(w[i]);
    }
  }
  return out;
}
function around(code: string, all: Token[], at: number, about: string): Around {
  const above = linesOf(code, all);
  const start = all.at(-1)?.t === "end" || !all.length ? null : above.pop()!;
  const begins = start ? start.words[0].from : at;
  // Where nothing is written yet, the cursor says how deep it is.
  const indent = start ? start.indent : at - (code.lastIndexOf("\n", at - 1) + 1);
  const mine = new Set<string>();
  // The definitions around, from the inside out.
  let level = indent;
  let inside = false;
  for (let i = above.length - 1; i >= 0 && level; i--) {
    const { words, indent } = above[i];
    if (indent >= level) continue;
    level = indent;
    const def = words.findIndex((t) => t.s === "def");
    if (def > 1 || (def < 0 && (words[0].s !== "class" || inside))) continue;
    if (def >= 0) {
      inside = true;
      words.forEach((t, j) => {
        if (isName(t) && j > def + 1 && /^([(,*]|\*\*)$/.test(words[j - 1].s) && words[j + 1]?.s !== "(") mine.add(t.s);
      });
    }
    const own = above.slice(i + 1);
    const end = own.findIndex((l) => l.indent <= indent);
    for (const l of end < 0 ? own : own.slice(0, end)) for (const n of makes(l)) mine.add(n);
  }
  // `[x for x in xs]` and `lambda x:`, whose names may stand behind the cursor.
  let end = code.indexOf("\n", at);
  const text = code.slice(begins, end < 0 ? undefined : end);
  for (const m of text.matchAll(/\b(?:for\s+([^]*?)\s+in\b|lambda\s+([^:]*):)/g))
    for (const n of (m[1] ?? m[2]).match(/[\p{L}_][\p{L}\p{Nd}_]*/gu) ?? []) mine.add(n);
  // Which line of the cell made a name last. What a function does inside makes none here.
  const made: Record<string, string> = {};
  const used = new Set(about.match(/[\p{L}_][\p{L}\p{Nd}_]*/gu) ?? []);
  let skip = Infinity;
  for (const l of above) {
    if (l.indent > skip) continue;
    skip = Infinity;
    for (const n of makes(l)) if (used.has(n)) made[n] = code.slice(l.words[0].from, l.words.at(-1)!.to);
    if (/^(def|class|async)$/.test(l.words[0].s)) skip = l.indent;
  }
  return { mine: [...mine], made };
}
const wordsOf = (m: Meant) => [m.of, ...(m.calls ?? []).flatMap((c) => [c.of, c.data])].join(" ");

/* ── What is asked ───────────────────────────────────────────────────────── */

/** Magics whose words are Python. */
const RUNS = /^(\s*%(?:time|timeit|prun|memit|lprun)\b(?:\s+-\w+(?:\s*\d+)?)*\s*)\S/;
/** One writes an option of them: nothing but options stands before it. */
const OPTION = /^\s*%\w+(?:\s+-\w+(?:\s*\d+)?)*\s+-\w*$/;
/** The code of a cell with nothing in it but Python, every letter where it was; null when another language is meant. */
function python(lines: string[]): string | null {
  const m = cellMagic(lines.join("\n"));
  if (m && !ofPython.has(m.name)) return null;
  const out = [...lines];
  if (m) out[lines.findIndex((l) => l.trim())] = "";
  for (const s of specials(out)) {
    const at = s.line - 1;
    const runs = RUNS.exec(out[at])?.[1];
    if (runs) out[at] = " ".repeat(runs.length) + out[at].slice(runs.length);
    else for (let i = at; i < s.to; i++) out[i] = " ".repeat(out[i].length);
  }
  return m ? out.map((l, i) => l.padEnd(lines[i].length)).join("\n") : out.join("\n");
}
const place = (lines: string[], line: number, column: number) =>
  lines.slice(0, line - 1).reduce((n, l) => n + l.length + 1, 0) + column - 1;

/** What may be written at a place in a cell. Lines and columns count from 1. */
export function spotAt(lines: string[], line: number, column: number): Spot | null {
  const code = python(lines);
  if (code === null) return null;
  const at = place(lines, line, column);
  const r = read(code, at);
  if (r.comment) return null;
  const { all } = r;
  const spot = (s: Omit<Spot, keyof Around>): Spot => ({ ...s, ...around(code, r.outer ?? all, at, wordsOf(s)) });
  if (r.text)
    return spot({ at: "text", typed: code.slice(r.text.from, at), quote: r.text.quote, ...quoted(code, all) });
  const last = all.at(-1);
  const touches = last?.to === at;
  if (last?.s === "." && last.t === "sign") {
    const of = before(code, all, all.length - 1);
    return of ? spot({ at: "attr", typed: "", of }) : null;
  }
  const typed = touches && last!.t === "name" ? last!.s : "";
  if (touches && !typed && last!.t !== "sign") return null;
  const end = all.length - (typed ? 1 : 0);
  if (typed && all[end - 1]?.s === ".") {
    const of = before(code, all, end - 1);
    return of ? spot({ at: "attr", typed, of }) : null;
  }
  const [r0] = rings(all);
  const alone = !!r0 && r0.part === end;
  if (alone && r0.s === "[" && follows(all, r0)) {
    const of = before(code, all, r0.i);
    if (of) return spot({ at: "key", typed, of, place: r0.commas });
  }
  if (defines(all, r0) || /^(def|class|import|from|as|for|global|nonlocal|lambda)$/.test(all[end - 1]?.s)) return null;
  const call = alone && r0.s === "(" ? called(code, all, r0) : null;
  return typed || call ? spot({ at: "name", typed, ...(call ? { calls: [call] } : {}) }) : null;
}

/** What the pointer rests on: columns [from, to) of the line. */
export function namedAt(lines: string[], line: number, column: number) {
  const code = python(lines);
  if (code === null) return null;
  const text = code.split("\n")[line - 1] ?? "";
  const start = place(lines, line, 1);
  const r = read(code, start + column - 1);
  if (r.comment) return null;
  if (r.text) {
    const { quote, from } = r.text;
    const sign = quote.replace(/^[a-z]+/i, "");
    const end = code.indexOf(sign, Math.max(from, start + column - 1));
    const key = code.slice(from, end);
    if (from < start || end < 0 || end > start + text.length || !key || /[\\\n]/.test(key) || /[bft]/i.test(quote))
      return null;
    const meant = quoted(code, r.all);
    if (!meant) return null;
    return { ...meant, key, name: key, from: from - start + 1, to: end - start + 1, ...around(code, r.outer ?? r.all, from, wordsOf(meant)) }; // prettier-ignore
  }
  const word = [...text.matchAll(/[\p{L}_][\p{L}\p{M}\p{Nd}_]*/gu)].find(
    (m) => m.index < column && m.index + m[0].length >= column,
  );
  if (!word || KEYWORDS.has(word[0])) return null;
  const to = word.index + word[0].length;
  const { all, outer } = read(code, start + to);
  if (all.at(-1)?.s !== word[0]) return null;
  const n = all.length;
  const [r0] = rings(all);
  // `f(size=3)` is about f, `from x import y` not about an x of the session.
  if (r0?.s === "(" && r0.part === n - 1 && /^\s*=(?!=)/.test(text.slice(to))) return null;
  if (defines(all, r0) || /^(def|class|from|global|nonlocal)$/.test(all[n - 2]?.s)) return null;
  const of = before(code, all, n);
  return of ? { of, name: of, from: word.index + 1, to: to + 1, ...around(code, outer ?? all, start + to, of) } : null;
}

/** The call whose arguments one writes. */
export function callAt(lines: string[], line: number, column: number) {
  const code = python(lines);
  if (code === null) return null;
  const at = place(lines, line, column);
  const r = read(code, at);
  const ring = !r.comment && rings(r.all).find((x) => x.s === "(" && follows(r.all, x));
  const call = ring && called(code, r.all, ring);
  return call ? { of: call.of, arg: call.at, ...around(code, r.outer ?? r.all, at, call.of) } : null;
}

/* ── Files, and what is not Python ───────────────────────────────────────── */

const FILES =
  /(?:^|\.)(?:open|(?:read|scan|write|sink)_(?!sql|html|clipboard|gbq|database)\w+|to_(?:csv|excel|parquet|json|pickle|feather)|imread|imsave|imwrite|savefig|savetxt|savez\w*|save|load|loadtxt|loadmat|savemat|load_model|load_workbook|genfromtxt|fromfile|tofile|memmap|Path|PurePath|listdir|scandir|walk|makedirs|mkdir|rmdir|remove|unlink|rmtree|exists|isfile|isdir|getsize|glob|iglob|chdir|copy2?|copyfile|copytree|move|run_path|Image|Audio|Video|VideoCapture|ImageFolder|CDLL)$/;
/** Whether a function takes the name of a file there, by what it is called: that needs no session. */
export const takesFile = (c?: Called) =>
  !!c && FILES.test(c.of) && (typeof c.at === "number" ? c.at < 1 : /file|path|^f?name$|^dir/.test(c.at));

/** A place that is not Python's: the name of a magic, one of its options, or a word of a command. */
export type Aside = {
  at: "magic" | "option" | "word";
  typed: string;
  /** `%cd` is "cd", `!ls` is "!". */ name: string;
  /** Magics for a whole cell can stand there. */ first?: boolean;
};
export function asideAt(lines: string[], line: number, column: number): Aside | null {
  const text = lines[line - 1].slice(0, column - 1);
  const first = lines.slice(0, line - 1).every((l) => !l.trim());
  const sign = /^\s*(%%?[\w.]*)$/.exec(text)?.[1];
  if (sign !== undefined) return sign[1] === "%" && !first ? null : { at: "magic", typed: sign, name: "", first };
  const cell = cellMagic(lines.join("\n"));
  // `!cat da`, `files = !ls da`, `%cd da`, `%%writefile da`: the last word, or what stands between open quotes.
  const own = specials(lines).find((s) => s.line <= line && line <= s.to);
  const name = first && cell ? cell.name : own?.sign === "!" ? "!" : own?.sign === "%" ? own.name : "";
  if (!name || (RUNS.test(text) && !OPTION.test(text))) return null;
  const typed = /["']([^"']*)$/.exec(text.replace(/"[^"]*"|'[^']*'/g, (q) => " ".repeat(q.length)))?.[1] ?? /\S*$/.exec(text)![0].replace(/^[<>|;&!=]+/, ""); // prettier-ignore
  if (typed[0] === "%") return null;
  return { at: typed[0] === "-" && name !== "!" ? "option" : "word", typed, name };
}

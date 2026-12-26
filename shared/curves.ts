// What a program prints again and again with other numbers, "step 10 loss 2.31", is a table, and a table over steps is a curve.
// Here is how such lines are read, which of their numbers count the steps, and which are worth a curve.

/** Lines of one form. `names`: what stands before each number, or "" where nothing does. */
export type Table = { form: string; names: string[]; units: string[]; rows: number[][] };
export type Read = { form: string; names: string[]; units: string[]; values: number[] };
/** `lost`: from this step on it is no number any more (nan, inf). */
export type Curve = { name: string; unit: string; points: [number, number][]; lost?: number };
/** One picture: up to three lines over the same steps. */
export type Chart = { title: string; x: string; lines: Curve[] };
/** An earlier run of the same program. `change`: what was changed for it, beside the one before; null for the first. */
export type Before = { at: number; ok: boolean; change: string | null; tables: Table[] };

const ANSI = /\x1b\[[\d;?]*[ -/]*[@-~]|\x1b[()][\w]|[\x00-\x08\x0b\x0c\x0e-\x1f]/g;
const CLOCK = /\d{4}-\d\d-\d\d[T ]?|(?<![\d.])\d{1,3}:\d\d(?::\d\d)?(?:[.,]\d+)?(?!\d)/g;
const NUMBER =
  /(?<![\w.])([-+]?(?:\d[\d,_]*(?:\.\d*)?|\.\d+)(?:e[-+]?\d+)?|[-+]?(?:nan|inf)(?!\w))(?:(\s?(?:%|ms|it\/s|[kKMG]?B|s)(?![\w/]))|(?!\w|\.\d))/gi;
const SMALL = /^(?:and|with|at|is|of|the|a|an|on|in|for|after|was|are|to|avg|=|-)$/i;
const COUNTS =
  /^(?:(?:global |train(?:ing)? )?(?:step|iter|iteration|epoch|batch|update|episode|round|generation)s?|it|i|j|k|n|t|ep)$/i;
const CLOCKS =
  /^(?:time|elapsed|eta|dt|sec|secs|seconds|duration|took|speed|(?:tok|tokens|samples|images|ex|it)(?:\/| per )s(?:ec)?|mem|memory)$/i;
const TELLS =
  /loss|acc|err|reward|score|return|perplexity|ppl|bleu|rouge|f1|auc|mse|mae|rmse|nll|elbo|kl|dice|iou|\bval|valid|test|dev|cost|precision|recall|r2|norm/i;

const word = (s: string) => {
  // Of "INFO - iter" and "Test set: average loss" the last part names the number.
  const last = s
    .replace(/[\s:=|,;'"([{-]+$/, "")
    .split(/:\s|\s-+\s|[|,;]/)
    .pop()!;
  const words = last
    .replace(/[^\p{L}\p{N}_/. -]/gu, " ")
    .replace(/_/g, " ")
    .trim()
    .split(/\s+/)
    .map((w) => w.replace(/^[-./]+|[-.]+$/g, ""))
    .filter(Boolean);
  while (words.length && SMALL.test(words[0])) words.shift();
  while (words.length && SMALL.test(words.at(-1)!)) words.pop();
  return words.slice(-3).join(" ").toLowerCase();
};

/** The numbers of a line and what they are called, or null for one that has none. */
export function read(line: string): Read | null {
  if (line.length > 600 || !/\d/.test(line)) return null;
  // The clock before a message and the bar of a progress bar are no numbers.
  const text = line
    .replace(ANSI, "")
    .replace(/\|[^|\w]*[\u2580-\u259f#=>.\s-]*\|/g, "|")
    .replace(CLOCK, " ");
  const names: string[] = [];
  const units: string[] = [];
  const values: number[] = [];
  let form = "";
  let at = 0;
  let total = false;
  for (const m of text.matchAll(NUMBER)) {
    const before = text.slice(at, m.index);
    const value = /nan/i.test(m[1])
      ? NaN
      : /inf/i.test(m[1])
        ? Infinity * (m[1][0] === "-" ? -1 : 1)
        : +m[1].replace(/[,_]/g, "");
    form += before.replace(/\s+/g, " ") + "#";
    at = m.index + m[0].length;
    // "3/10": the 10 says how many there are.
    if (total && /^\s*(?:\/|of)\s*$/.test(before)) {
      total = false;
      continue;
    }
    total = true;
    names.push(word(before));
    units.push((m[2] ?? "").trim());
    values.push(value);
    if (names.length === 12) break;
  }
  return values.length ? { form: form + text.slice(at).replace(/\s+/g, " ").trimEnd(), names, units, values } : null;
}

/* ── What a number without a name is called in the program ─────────────────────────────────────────────────────────── */
/** Cuts at the commas that stand in no bracket and no string. */
function parts(s: string, by = ","): string[] {
  const out = [""];
  let depth = 0;
  let quote = "";
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (quote) {
      if (c === "\\") out[out.length - 1] += s[i++];
      else if (c === quote) quote = "";
    } else if (c === '"' || c === "'") quote = c;
    else if ("([{".includes(c)) depth++;
    else if (")]}".includes(c)) depth--;
    if (depth < 0) break;
    if (!quote && !depth && c === by) out.push("");
    else out[out.length - 1] += s[i];
  }
  return out.map((p) => p.trim());
}
const called = (e: string) => {
  // What is done to a value at the end does not name it: `loss.detach().cpu().item()`.
  const bare = e.replace(/\.(?:data|(?:item|mean|cpu|detach|numpy|tolist)\(\))/g, "");
  const key = /\[\s*(['"])(\w+)\1\s*\]/.exec(bare);
  if (key) return key[2];
  const names = bare.replace(/(['"]).*?\1/g, "").matchAll(/[A-Za-z_][\w.]*(?=(\s*\()?)/g);
  return (
    [...names]
      .find((n) => !n[1])?.[0]
      .split(".")
      .pop() ?? ""
  );
};
/** The names for the numbers of a line, from the `print` in the program that has as many. */
export function named(program: string, count: number): string[] | null {
  for (const m of program.matchAll(/\b(?:print|println|printf|log|info|write)!?\(/g)) {
    const values = parts(program.slice(m.index + m[0].length, m.index + 600)).flatMap((a) => {
      if (/^\w+\s*=[^=]/.test(a)) return []; // end="", file=…
      const f = /^[rR]?[fF][rR]?(['"]{1,3})([\s\S]*)\1$/.exec(a);
      if (f) return [...f[2].matchAll(/\{([^{}]+)\}/g)].map((x) => parts(x[1], ":")[0]);
      return /^[rRbBuU]?(['"])/.test(a) ? [] : [a];
    });
    if (values.length !== count) continue;
    // `print(k, 1 / (k + 1))`: the second is not k.
    const names = values.map(called).map((n, i, all) => (all.indexOf(n) < i ? "" : n));
    if (names.some(Boolean)) return names.map((n) => word(n));
  }
  return null;
}

/* ── From lines to tables ───────────────────────────────────────────────────────────────────────────────────────────── */
const ROWS = 1200;
const TABLES = 40;
type Form = { t: Table; n: number; every: number; /** The first row that nobody has been told yet. */ told: number };
/** Reads line after line, and puts those of one form into one table. */
export class Lines {
  forms = new Map<string, Form>();
  private program: string;
  constructor(program = "") {
    this.program = program;
  }
  /** Those that came more than twice. */
  get tables() {
    return [...this.forms.values()].filter((f) => f.t.rows.length > 2).map((f) => f.t);
  }
  line(text: string): Form | null {
    const r = read(text);
    if (!r) return null;
    let f = this.forms.get(r.form);
    if (!f) {
      // Forms that came once and never again make room.
      if (this.forms.size >= TABLES)
        for (const [form, x] of this.forms) if (x.t.rows.length < 2) this.forms.delete(form);
      if (this.forms.size >= TABLES) return null;
      const names = r.names.some(Boolean) ? r.names : (named(this.program, r.names.length) ?? r.names);
      f = { t: { form: r.form, names, units: r.units, rows: [] }, n: 0, every: 1, told: 0 };
      this.forms.set(r.form, f);
    }
    if (f.n++ % f.every) return null;
    f.t.rows.push(r.values);
    // A long run keeps its shape with half the points.
    if (f.t.rows.length > ROWS) {
      f.t.rows = f.t.rows.filter((_, i) => i % 2 === 0);
      f.every *= 2;
      f.told = 0;
    }
    return f;
  }
}

/* ── From tables to pictures ────────────────────────────────────────────────────────────────────────────────────────── */
const column = (t: Table, i: number) => t.rows.map((r) => r[i]);
const rises = (v: number[]) =>
  v.length > 1 && v.every((x, i) => Number.isInteger(x) && (!i || x >= v[i - 1])) && v.at(-1)! > v[0];

/** Which number of a table counts the steps, or -1: then the lines are counted. */
export function counter(t: Table): number {
  const rising = t.names.flatMap((n, i) =>
    rises(column(t, i)) ? [{ i, n, distinct: new Set(column(t, i)).size }] : [],
  );
  const named = rising.filter((c) => COUNTS.test(c.n)).sort((a, b) => b.distinct - a.distinct);
  // Without a name only the first may count: `print(k, loss)`. In a progress bar the percentage stands before it.
  return named[0]?.i ?? rising.filter((c) => !c.n && t.units[c.i] !== "%" && t.rows.length === c.distinct)[0]?.i ?? -1;
}
/** The numbers that are worth a curve, as pictures: those that measure the same share one. */
export function charts(tables: Table[], least = 4): Chart[] {
  const out: (Chart & { rank: number })[] = [];
  for (const t of tables) {
    if (t.rows.length < least) continue;
    const x = counter(t);
    const steps = x < 0 ? t.rows.map((_, i) => i + 1) : column(t, x);
    t.names.forEach((name, i) => {
      const v = column(t, i);
      if (i === x || COUNTS.test(name) || CLOCKS.test(name) || /^(?:s|ms|it\/s)$/.test(t.units[i])) return;
      if (t.units[i] === "%" && rises(v) && !name) return;
      if (new Set(v).size < 2) return;
      const tells = TELLS.test(name);
      if (!tells && !v.some((n) => !Number.isInteger(n))) return;
      const label = name || "value";
      // "train loss" and "val loss" are the same thing, measured twice.
      const kind = label.replace(/^.*\b(\w+)$/, "$1").replace(/^acc$/, "accuracy") + t.units[i];
      const points = v.flatMap((y, k) => (Number.isFinite(y) ? [[steps[k], y] as [number, number]] : []));
      const bad = v.findIndex((y) => !Number.isFinite(y));
      if (points.length < (bad < 0 ? least : 1)) return;
      const line: Curve = { name: label, unit: t.units[i], points, ...(bad < 0 ? {} : { lost: steps[bad] }) };
      const rank = /loss|nll|mse|error|perplexity/.test(label)
        ? 0
        : tells
          ? 1
          : /^(?:lr|learning rate)$/.test(label)
            ? 3
            : 2;
      const with_ = out.find((c) => c.title === kind && c.lines.length < 3 && c.lines.every((l) => l.name !== label));
      if (with_) with_.lines.push(line);
      else if (!out.some((c) => c.lines.some((l) => l.name === label)))
        out.push({ title: kind, x: x < 0 ? "" : t.names[x] || "step", lines: [line], rank });
    });
  }
  return out.sort((a, b) => a.rank - b.rank).map(({ rank: _, ...c }) => c);
}

/* ── What was changed between two runs ──────────────────────────────────────────────────────────────────────────────── */
/** "lr 3e-3 → 1e-2", or how many lines, or "" for the same program. */
export function changed(old: string, now: string): string {
  if (old === now) return "";
  const a = old.split("\n");
  const b = now.split("\n");
  let head = 0;
  while (head < a.length && head < b.length && a[head] === b[head]) head++;
  let tail = 0;
  while (tail < a.length - head && tail < b.length - head && a.at(-1 - tail) === b.at(-1 - tail)) tail++;
  const from = a.slice(head, a.length - tail);
  const to = b.slice(head, b.length - tail);
  const count = (n: number) => `${n} ${n === 1 ? "line" : "lines"}`;
  if (from.length === to.length) {
    const pairs = from.map((l, i) => [l, to[i]]).filter(([x, y]) => x.trim() !== y.trim());
    if (!pairs.length) return "";
    const said = pairs.length <= 3 ? pairs.map(([x, y]) => small(x, y)) : [null];
    return said.every(Boolean) ? said.join(", ") : `${count(pairs.length)} changed`;
  }
  const full = (l: string[]) => l.filter((x) => x.trim()).length;
  const [less, more] = [full(from), full(to)];
  return !less ? `${count(more)} more` : !more ? `${count(less)} less` : `${count(Math.max(less, more))} changed`;
}
/** The one word of a line that is another now, with the name it belongs to. */
function small(x: string, y: string): string | null {
  const cut = (s: string) => s.match(/[\w.]+(?:(?<=\de)[-+]\d+)?|\s+|[^\w\s]/g) ?? [];
  const [p, q] = [cut(x), cut(y)];
  let i = 0;
  while (i < p.length && i < q.length && p[i] === q[i]) i++;
  let j = 0;
  while (j < p.length - i && j < q.length - i && p.at(-1 - j) === q.at(-1 - j)) j++;
  const [from, to] = [
    p
      .slice(i, p.length - j)
      .join("")
      .trim(),
    q
      .slice(i, q.length - j)
      .join("")
      .trim(),
  ];
  const name = /(?:--)?([A-Za-z_][\w-]*)[\s=:(]*-?$/.exec(p.slice(0, i).join(""))?.[1] ?? "";
  if (from.length + to.length + name.length > 44) return null;
  return `${name ? name + " " : ""}${from || "nothing"} → ${to || "nothing"}`;
}

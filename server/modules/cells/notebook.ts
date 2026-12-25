// A notebook file (.ipynb) as the text one edits, and that text back into the file. What nobody changed stays as it was,
// byte for byte: every cell is known by where it stands in the file, and only what is new is written, the way the file
// is written elsewhere. So a difference in git shows what the owner did, and nothing else.
import { align, cut, keyOf, markOf, partsOf, printed, sourceOf, type Kind } from "../../../shared/cells.ts";
import { Fail } from "../../http.ts";

/** Where something stands: from its first letter to after its last. */
type Span = [from: number, to: number];
type Member = { key: string; name: Span; at: Span };
/** An output as the format has it. */
export type Saved = { output_type: string; [key: string]: any };
/** A control (ipywidgets) as the format has it. */
export type State = {
  model_module: string;
  model_module_version: string;
  model_name: string;
  state: Record<string, any>;
  buffers?: { data: string; encoding: string; path: string[] }[];
};
/** Where a notebook keeps them, and the kind of an output that shows one. */
export const STATES = "application/vnd.jupyter.widget-state+json";
const VIEW = "application/vnd.jupyter.widget-view+json";
const shownIn = (all: unknown): string[] =>
  Array.isArray(all) ? all.flatMap((o) => o?.data?.[VIEW]?.model_id ?? []) : [];
/** What a run gave: what goes into the file, the number that stands beside it, and the controls that it shows. */
export type Result = { outputs: Saved[]; n: number | null; controls?: Record<string, State> };

export class Cell {
  at: Span;
  kind: Kind;
  title: string;
  source: string;
  key: string;
  /** Its parts, by name. */ has: Map<string, Member>;
  private raw: string;
  constructor(raw: string, at: Span) {
    this.raw = raw;
    this.at = at;
    this.has = new Map(members(raw, at).map((m) => [m.key, m]));
    const source = this.value("source") ?? "";
    if (typeof source !== "string" && !(Array.isArray(source) && source.every((l) => typeof l === "string")))
      throw new Error("What a cell says is no text");
    const type = this.value("cell_type");
    this.kind = type === "code" ? "code" : type === "markdown" ? "text" : "raw";
    this.source = typeof source === "string" ? source : source.join("");
    const title = this.value("metadata")?.title;
    this.title = typeof title === "string" && markOf("# %% " + title)?.title === title ? title : "";
    this.key = keyOf(this);
  }
  value(name: string): any {
    const m = this.has.get(name);
    return m && JSON.parse(this.raw.slice(...m.at));
  }
  get outputs(): Saved[] {
    const all = this.value("outputs");
    return Array.isArray(all) ? all.filter((o) => typeof o?.output_type === "string") : [];
  }
}

/** Past the value that begins at `i`. Strings are leapt over: most of a notebook is pictures. */
function past(s: string, i: number): number {
  if (s[i] === '"') {
    for (let j = i; ;) {
      j = s.indexOf('"', j + 1);
      if (j < 0) throw new Error("A text has no end");
      let b = j;
      while (s[b - 1] === "\\") b--;
      if ((j - b) % 2 === 0) return j + 1;
    }
  }
  if (s[i] !== "{" && s[i] !== "[") {
    const end = /[\s,\]}]|$/g;
    end.lastIndex = i;
    return end.exec(s)!.index;
  }
  const sign = /["{}[\]]/g;
  sign.lastIndex = i;
  for (let deep = 0; ;) {
    const m = sign.exec(s);
    if (!m) throw new Error("It ends in the middle");
    if (m[0] === '"') sign.lastIndex = past(s, m.index);
    else if (m[0] === "{" || m[0] === "[") deep++;
    else if (!--deep) return m.index + 1;
  }
}
const SPACE = /\s*/y;
function space(s: string, i: number) {
  SPACE.lastIndex = i;
  SPACE.exec(s);
  return SPACE.lastIndex;
}
/** What stands in a list or an object, one after the other. */
function items(s: string, [from, to]: Span, one: (i: number) => number) {
  let i = space(s, from + 1);
  if (i === to - 1) return;
  for (;;) {
    i = space(s, one(i));
    if (i === to - 1) return;
    if (s[i] !== ",") throw new Error("A comma is missing");
    i = space(s, i + 1);
  }
}
function members(s: string, at: Span): Member[] {
  const out: Member[] = [];
  if (s[at[0]] !== "{") throw new Error("Something stands where a cell belongs");
  items(s, at, (i) => {
    const name: Span = [i, past(s, i)];
    const colon = space(s, name[1]);
    if (s[i] !== '"' || s[colon] !== ":") throw new Error("A name is missing");
    const from = space(s, colon + 1);
    const end = past(s, from);
    out.push({ key: JSON.parse(s.slice(...name)), name, at: [from, end] });
    return end;
  });
  return out;
}
function elements(s: string, at: Span): Span[] {
  const out: Span[] = [];
  items(s, at, (i) => {
    const end = past(s, i);
    out.push([i, end]);
    return end;
  });
  return out;
}

/** Where a text stops being JSON; its end when it only ends too soon. */
function wrongAt(s: string) {
  let open = "";
  let before = "";
  let key = false;
  for (let i = space(s, 0); i < s.length; i = space(s, i)) {
    const c = s[i];
    const k = c === '"' ? "s" : /[\w.+-]/.test(c) ? "v" : c;
    const value = "sv{[".includes(k);
    const named = open.at(-1) === "{";
    const fits = key
      ? k === ":"
      : /[sv}\]]/.test(before)
        ? !!open && (k === "," || k === (named ? "}" : "]"))
        : before === "{" || (before === "," && named)
          ? k === "s" || (k === "}" && before === "{")
          : value || (k === "]" && before === "[");
    if (!fits) return i;
    key = k === "s" && named && before !== ":";
    if (k === "{" || k === "[") open += k;
    if (k === "}" || k === "]") open = open.slice(0, -1);
    before = k;
    try {
      const end = "sv".includes(k) ? past(s, i) : i + 1;
      if (k === "v") JSON.parse(s.slice(i, end));
      i = end;
    } catch {
      return k === "v" ? i : s.length; // a text that has no end
    }
  }
  return s.length;
}

/** How a file is written. */
type Style = {
  /** One step to the right; empty when all is on one line. */ step: string;
  nl: string;
  comma: string;
  colon: string;
  /** Letters beyond ASCII stand as numbers. */ ascii: boolean;
};
const PLAIN: Style = { step: " ", nl: "\n", comma: ",", colon: ": ", ascii: false };
function styleOf(raw: string): Style {
  const first = /^\s*\{(\s*)"/.exec(raw)?.[1] ?? "";
  const step = /\n([ \t]+)$/.exec(first)?.[1] ?? "";
  // eslint-disable-next-line no-control-regex
  const ascii = !/[^\0-\x7f]/.test(raw) && /\\u(?!00)[\da-f]{4}/i.test(raw);
  return {
    step,
    nl: first.includes("\r\n") ? "\r\n" : "\n",
    comma: !step && /", "/.test(raw.slice(0, 2000)) ? ", " : ",",
    colon: /":\S/.test(raw.slice(0, 300)) ? ":" : ": ",
    ascii,
  };
}
const quoted = (text: string, ascii: boolean) => {
  const s = JSON.stringify(text);
  return ascii ? s.replace(/[^\0-\x7f]/g, (c) => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0")) : s; // eslint-disable-line no-control-regex
};
/** A value as this file would have it, so far to the right. Lines a text had before are taken as they stood. */
function written(v: any, style: Style, pad: string, old?: Map<string, string>): string {
  if (typeof v === "string") return old?.get(v) ?? quoted(v, style.ascii);
  if (v === null || typeof v !== "object") return JSON.stringify(v);
  const list = Array.isArray(v);
  const in_ = pad + style.step;
  const all: string[] = list
    ? v.map((x) => written(x, style, in_, old))
    : Object.entries(v)
        .filter(([, x]) => x !== undefined)
        .map(([k, x]) => quoted(k, style.ascii) + style.colon + written(x, style, in_, old));
  const [a, z] = list ? "[]" : "{}";
  if (!all.length) return a + z;
  if (!style.step) return a + all.join(style.comma) + z;
  return a + style.nl + in_ + all.join("," + style.nl + in_) + style.nl + pad + z;
}

const types: Record<Kind, string> = { code: "code", text: "markdown", raw: "raw" };
const EMPTY = {
  cells: [],
  metadata: {
    kernelspec: { display_name: "Python 3", language: "python", name: "python3" },
    language_info: { name: "python" },
  },
  nbformat: 4,
  nbformat_minor: 5,
};
/** The last versions of the format before the present one kept a notebook on "worksheets", under other names. */
function lifted(nb: any) {
  const list = (nb.worksheets ?? []).flatMap((w: any) => w.cells ?? []);
  const { worksheets: _, orig_nbformat: __, ...rest } = nb;
  return {
    ...rest,
    cells: list.map((c: any) => {
      const type = c.cell_type === "heading" ? "markdown" : c.cell_type === "html" ? "raw" : c.cell_type;
      const said = c.cell_type === "code" ? (c.input ?? "") : (c.source ?? "");
      const text = (Array.isArray(said) ? said.join("") : said) as string;
      const source = c.cell_type === "heading" ? "#".repeat(c.level || 1) + " " + text.replace(/\n/g, " ") : text;
      return {
        cell_type: type,
        ...(type === "code" ? { execution_count: c.prompt_number ?? null } : {}),
        metadata: c.metadata ?? {},
        ...(type === "code" ? { outputs: (c.outputs ?? []).map(newer) } : {}),
        source: linesOf(source),
      };
    }),
    nbformat: 4,
    nbformat_minor: 0,
  };
}
const MIME: Record<string, string> = {
  text: "text/plain",
  html: "text/html",
  svg: "image/svg+xml",
  png: "image/png",
  jpeg: "image/jpeg",
  latex: "text/latex",
  json: "application/json",
  javascript: "application/javascript",
};
function newer(o: any): Saved {
  if (o.output_type === "stream") return { name: o.stream ?? "stdout", output_type: "stream", text: o.text ?? [] };
  if (o.output_type === "pyerr")
    return { ename: o.ename, evalue: o.evalue, output_type: "error", traceback: o.traceback ?? [] };
  const data = Object.fromEntries(
    Object.entries(o)
      .filter(([k]) => MIME[k])
      .map(([k, v]) => [MIME[k], v]),
  );
  return o.output_type === "pyout"
    ? {
        data,
        execution_count: o.prompt_number ?? null,
        metadata: o.metadata ?? {},
        output_type: "execute_result",
      }
    : { data, metadata: o.metadata ?? {}, output_type: "display_data" };
}
/** A text the way the format keeps it: line by line, each with its end. */
export const linesOf = (text: string) => text.match(/[^\n]*\n|[^\n]+$/g) ?? [];

export class Notebook {
  raw: string;
  cells: Cell[] = [];
  metadata: any = {};
  minor = 0;
  private bom = "";
  private list: Span = [0, 0];
  private about: Span | undefined; // the metadata

  /** Throws with one sentence that says what is wrong with it. */
  constructor(data: Buffer | string) {
    let raw = typeof data === "string" ? data : data.toString("utf8");
    if (raw[0] === "\ufeff") [this.bom, raw] = ["\ufeff", raw.slice(1)];
    if (!raw.trim()) raw = written(EMPTY, PLAIN, "") + "\n";
    if (/^<{7} /m.test(raw) && /^>{7} /m.test(raw))
      throw new Fail(
        422,
        "Two versions of this notebook met in git, and both stand in the file now. Choose one of them.",
      );
    try {
      this.raw = raw;
      this.read();
    } catch (e: any) {
      let why = e.message.replace(/\.$/, "");
      try {
        JSON.parse(raw);
      } catch {
        const at = wrongAt(raw);
        why =
          at < raw.length ? `Its JSON goes wrong in line ${raw.slice(0, at).split("\n").length}` : "It ends too soon";
      }
      throw new Fail(422, `This notebook cannot be read. ${why}.`);
    }
  }
  private read(): void {
    const { raw } = this;
    const from = space(raw, 0);
    if (raw[from] !== "{") throw new Error("It is not a notebook");
    const all = new Map(members(raw, [from, past(raw, from)]).map((m) => [m.key, m]));
    const value = (k: string) => (all.has(k) ? JSON.parse(raw.slice(...all.get(k)!.at)) : undefined);
    if ((value("nbformat") ?? 4) < 4) {
      this.raw = written(lifted(JSON.parse(raw)), styleOf(raw), "") + "\n";
      return this.read();
    }
    const cells = all.get("cells");
    if (!cells || raw[cells.at[0]] !== "[") throw new Error("It has no cells");
    this.list = cells.at;
    this.about = all.get("metadata")?.at;
    this.metadata = value("metadata") ?? {};
    this.minor = value("nbformat_minor") ?? 0;
    this.cells = elements(raw, cells.at).map((at) => new Cell(raw, at));
  }
  /** Empty for Python, else the ending of a program in its language, such as ".r". */
  get foreign(): string {
    const { kernelspec: k, language_info: l } = this.metadata ?? {};
    const name = String(l?.name ?? k?.language ?? "python").toLowerCase();
    return /^i?python/.test(name) ? "" : String(l?.file_extension ?? "." + name).toLowerCase();
  }
  get text(): string {
    return (this.cells.length ? this.cells.map(printed).join("\n\n") : "# %%") + "\n";
  }

  /** The file with this text in it. `results`: what was run since, by the cell's place in the text. */
  with(text: string, results?: Map<number, Result>): string {
    const lines = text.split(/\r\n?|\n/);
    const now = cut(lines, true).map((c) => ({ kind: c.kind, title: c.title, source: sourceOf(lines, c, true) }));
    const from = align(
      this.cells.map((c) => c.key),
      now.map(keyOf),
    );
    // One that was turned from code to text, or back, stands where it stood.
    from.forEach((i, j) => {
      const at = j ? from[j - 1] + 1 : 0;
      if (i >= 0 || (j && !at) || from.includes(at)) return;
      if (this.cells[at] && this.cells[at].kind !== now[j].kind) from[j] = at;
    });
    return this.build(
      now.map((c, i) => ({ ...c, old: from[i] < 0 ? null : from[i], result: results?.get(i) })),
      styleOf(this.raw),
    );
  }
  /** The file as it is, with these results. */
  filled(results: Map<number, Result>): string {
    return this.build(
      this.cells.map((c, i) => ({ ...c, old: i, result: results.get(i) })),
      styleOf(this.raw),
    );
  }

  private build(
    now: { kind: Kind; title: string; source: string; old: number | null; result?: Result }[],
    style: Style,
  ) {
    const { raw, cells, list } = this;
    const same = now.length === cells.length && now.every((c, i) => c.old === i);
    const first = cells[0]?.at[0] ?? 0;
    const pad =
      first && style.step ? /[^\n]*$/.exec(raw.slice(list[0], first))![0].replace(/\S.*/, "") : style.step.repeat(2);
    const ids = new Set(cells.map((c) => c.value("id")));
    const made = now.map((c) => {
      const old = c.old === null ? null : cells[c.old];
      return old && old.kind === c.kind ? this.changed(old, c, style, pad) : this.fresh(old, c, style, pad, ids);
    });
    const between = (a: number, b: number) => raw.slice(cells[a].at[1], cells[b].at[0]);
    const kept = this.kept(now, style);
    /** What stands before the cells, or after them. */
    const around = (from: number, to: number) =>
      kept && from <= kept.at[0] && kept.at[1] <= to
        ? raw.slice(from, kept.at[0]) + kept.text + raw.slice(kept.at[1], to)
        : raw.slice(from, to);
    if (same)
      return (
        this.bom +
        (cells.length
          ? around(0, first) +
            made.map((m, i) => (i ? between(i - 1, i) : "") + m).join("") +
            around(cells.at(-1)!.at[1], raw.length)
          : raw)
      );
    const usual = cells.length > 1 ? between(0, 1) : style.step ? "," + style.nl + pad : style.comma;
    const open = first ? raw.slice(list[0], first) : style.step ? "[" + style.nl + pad : "[";
    const end = cells.length ? raw.slice(cells.at(-1)!.at[1], list[1]) : style.step ? style.nl + style.step + "]" : "]";
    let all = made[0] ?? "";
    for (let i = 1; i < made.length; i++) {
      const [a, b] = [now[i - 1].old, now[i].old];
      all += (a !== null && b === a + 1 ? between(a, b) : usual) + made[i];
    }
    return this.bom + around(0, list[0]) + (made.length ? open + all + end : "[]") + around(list[1], raw.length);
  }

  /** The metadata with the controls that the results show now. One goes when the last result that showed it is gone; one
   * that no result has shown is somebody's, and stays. */
  private kept(now: { kind: Kind; old: number | null; result?: Result }[], style: Style) {
    const { raw, cells, about } = this;
    const news: Record<string, State> = Object.assign({}, ...now.map((c) => c.result?.controls));
    const at = (inside: Span | undefined, key: string) =>
      inside && raw[inside[0]] === "{" ? members(raw, inside).find((m) => m.key === key)?.at : undefined;
    const widgets = at(about, "widgets");
    const ours = at(widgets, STATES);
    const state = at(ours, "state");
    if (!about || (!state && !Object.keys(news).length)) return null;
    const had = new Map(state ? members(raw, state).map((m) => [m.key, m.at]) : []);
    const old = (id: string): State | undefined => had.has(id) && JSON.parse(raw.slice(...had.get(id)!));
    /** These, all they are made of, and what is shown inside them. */
    const within = (todo: string[], get: typeof old) => {
      const all = new Set<string>();
      for (let id = todo.pop(); id !== undefined; id = todo.pop()) {
        if (all.has(id)) continue;
        all.add(id);
        const s = get(id)?.state;
        todo.push(...partsOf(s), ...shownIn(s?.outputs));
      }
      return all;
    };
    const its = (c: Cell) => (raw.slice(...c.at).includes(VIEW) ? shownIn(c.outputs) : []);
    const after = now.flatMap((c) => {
      const from = c.old === null ? undefined : cells[c.old];
      return c.result ? shownIn(c.result.outputs) : from?.kind === c.kind ? its(from) : [];
    });
    const shown = within(after, (id) => news[id] ?? old(id));
    const edits = new Map<string, string | null>();
    for (const id of within(cells.flatMap(its), old)) if (had.has(id) && !shown.has(id)) edits.set(id, null);
    const pad = style.step.repeat(4);
    for (const [id, s] of Object.entries(news))
      if (JSON.stringify(old(id)) !== JSON.stringify(s)) edits.set(id, written(s, style, pad + style.step));
    if (!edits.size) return null;
    if (state) {
      const text = this.edited(state, edits, style, pad);
      if (text !== "{}") return { at: state, text };
      const only = members(raw, widgets!).length === 1;
      const [from, key, deep] = only ? ([about, "widgets", 1] as const) : ([widgets!, STATES, 2] as const);
      return { at: from, text: this.edited(from, new Map([[key, null]]), style, style.step.repeat(deep)) };
    }
    const all = { state: news, version_major: 2, version_minor: 0 };
    const [from, key, value, deep] = widgets
      ? ([widgets, STATES, all, 2] as const)
      : ([about, "widgets", { [STATES]: all }, 1] as const);
    const text = written(value, style, style.step.repeat(deep + 1));
    return { at: from, text: this.edited(from, new Map([[key, text]]), style, style.step.repeat(deep)) };
  }
  /** An object with some of its members written anew, added at the end, or taken out (null). The others keep every letter. */
  private edited(at: Span, news: Map<string, string | null>, style: Style, pad: string): string {
    const { raw } = this;
    const all = members(raw, at);
    const in_ = style.step ? style.nl + pad + style.step : "";
    const out: string[] = [];
    const more = new Map(news);
    for (const m of all) {
      const text = more.get(m.key);
      more.delete(m.key);
      if (text !== null) out.push(raw.slice(m.name[0], m.at[0]) + (text ?? raw.slice(...m.at)));
    }
    for (const [key, text] of more) if (text !== null) out.push(quoted(key, style.ascii) + style.colon + text);
    if (!out.length) return "{}";
    const open = all.length ? raw.slice(at[0], all[0].name[0]) : "{" + in_;
    const end = all.length ? raw.slice(all.at(-1)!.at[1], at[1]) : (in_ && style.nl + pad) + "}";
    const usual = all.length > 1 ? raw.slice(all[0].at[1], all[1].name[0]) : in_ ? "," + in_ : style.comma;
    return open + out.join(usual) + end;
  }

  /** A cell that was there, with only that written anew which is other than before. */
  private changed(old: Cell, c: { title: string; source: string; result?: Result }, style: Style, pad: string): string {
    const { raw } = this;
    const in_ = pad + style.step;
    const edits: { at: Span; text: string }[] = [];
    const set = (name: string, text: string) => {
      const m = old.has.get(name);
      if (m) edits.push({ at: m.at, text });
      else {
        // It goes to the front, where nothing has to be known of what stands before it.
        const [from] = [...old.has.values()][0].name;
        const gap = raw.slice(old.at[0] + 1, from);
        edits.push({ at: [from, from], text: `"${name}"${style.colon}${text},${gap || (style.step ? "" : " ")}` });
      }
    };
    if (keyOf({ ...c, kind: old.kind }) !== old.key) {
      if (c.source !== old.source) set("source", this.source(old, c.source, style, in_));
      if (c.title !== old.title) {
        const { title: _, ...rest } = old.value("metadata") ?? {};
        set("metadata", written(c.title ? { ...rest, title: c.title } : rest, style, in_));
      }
    }
    if (c.result && old.kind === "code") {
      const { outputs, n } = c.result;
      if (plain(old.outputs) !== plain(outputs)) set("outputs", written(outputs, style, in_));
      if ((old.value("execution_count") ?? null) !== n) set("execution_count", JSON.stringify(n));
    }
    let out = "";
    let at = old.at[0];
    for (const e of edits.sort((a, b) => a.at[0] - b.at[0])) {
      out += raw.slice(at, e.at[0]) + e.text;
      at = e.at[1];
    }
    return out + raw.slice(at, old.at[1]);
  }
  /** The source, line by line: a line that was there stays as it was written, with those it was written together with. */
  private source(old: Cell, text: string, style: Style, pad: string): string {
    // Empty lines around a cell are not shown, so nobody can have changed them.
    const lead = /^(?:[ \t]*\n)*/.exec(old.source)![0];
    const rest = lead.length < old.source.length ? /\s*$/.exec(old.source)![0] : "";
    const all = text ? lead + text.replace(/^(?:[ \t]*\n)+|\s+$/g, "") + rest : "";
    const at = old.has.get("source")?.at;
    if (at && this.raw[at[0]] !== "[") return quoted(all, style.ascii);
    const known = new Map(
      (at ? elements(this.raw, at) : []).map((e): [string, string] => {
        const line = this.raw.slice(...e);
        return [JSON.parse(line), line];
      }),
    );
    const long = [...known.keys()].filter((l) => /\n[^]/.test(l));
    if (long.length && known.size === 1) return written([all], style, pad);
    const lines = linesOf(all);
    for (let i = 0; long.length && i < lines.length; i++) {
      const rest = lines.slice(i).join("");
      const l = long.find((l) => rest.startsWith(l));
      if (l) lines.splice(i, linesOf(l).length, l);
    }
    return written(lines, style, pad, known);
  }
  /** A cell that was not there before, or was of another kind: written as the others are. */
  private fresh(
    old: Cell | null,
    c: { kind: Kind; title: string; source: string; result?: Result },
    style: Style,
    pad: string,
    ids: Set<unknown>,
  ): string {
    const like = this.cells.find((x) => x.kind === c.kind) ?? null;
    const other = like ?? this.cells[0];
    const text = typeof other?.value("source") === "string";
    // Colab keeps its own names for cells among what is said about them.
    const colab = /^[\w-]{12}$/.test(other?.value("metadata")?.id ?? "");
    const said = old?.value("metadata") ?? (colab ? { id: name(12) } : {});
    const { title: _, ...rest } = said;
    let id = old?.value("id");
    if (!id && this.minor >= 5)
      do id = name(8);
      while (ids.has(id));
    ids.add(id);
    const has: Record<string, any> = {
      ...(old?.has.has("attachments") && c.kind !== "code" ? { attachments: old.value("attachments") } : {}),
      cell_type: types[c.kind],
      ...(c.kind === "code" ? { execution_count: c.result?.n ?? null } : {}),
      ...(id ? { id } : {}),
      metadata: c.title ? { ...rest, title: c.title } : rest,
      ...(c.kind === "code" ? { outputs: c.result?.outputs ?? [] } : {}),
      source: text ? c.source : linesOf(c.source),
    };
    const order = [...(like?.has.keys() ?? [])];
    const place = (k: string) => (order.includes(k) ? order.indexOf(k) : order.length);
    return written(Object.fromEntries(Object.entries(has).sort((a, b) => place(a[0]) - place(b[0]))), style, pad);
  }
}
const name = (n: number) => crypto.randomUUID().replaceAll("-", "").slice(0, n);
/** Outputs, however their texts are cut up, for telling whether two are the same. */
export const plain = (all: Saved[]) =>
  JSON.stringify(all, (_, v) => {
    if (Array.isArray(v) && v.length && v.every((x) => typeof x === "string")) return v.join("");
    return v && typeof v === "object" && !Array.isArray(v)
      ? Object.fromEntries(Object.entries(v).sort(([a], [b]) => (a < b ? -1 : 1)))
      : v;
  });

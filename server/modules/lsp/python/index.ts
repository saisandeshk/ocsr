// What an IDE knows of imported modules beyond the language server: names that are not imported yet with the line that brings them, the
// documentation as the library itself has it, and answers that are there when the first dot is typed. The server does the types.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import type { Around, Place } from "../servers.ts";
import type { Message, Session } from "../session.ts";
import { Library } from "./about.ts";
import { markdown, marked, parts } from "./docstring.ts";
import { cellAt, changes, complete, undefineds } from "./imports.ts";
import { clear } from "./lent.ts";
import { bound, bring, line, Names, type Offer } from "./names.ts";
import { popular } from "./popular.ts";

/** One for each Python, whichever workspace asks. */
const known = new Map<string, { names: Names; library: Library }>();
export function modules(python: string) {
  let k = known.get(python);
  if (!k) known.set(python, (k = { names: new Names(python), library: new Library(python) }));
  return k;
}
const of = (p: Place) => modules(p.memo.python || "python3");
export const forget = () => known.forEach((k) => k.library.stop());

/* ── Where one is in a text ──────────────────────────────────────────────── */

type Spot = { line: number; character: number };
/** Whether a place lies in a string or a comment. In the braces of an f-string there is code. */
export function quoted(text: string, at: Spot) {
  const lines = text.split("\n");
  const end = lines.slice(0, at.line).reduce((n, l) => n + l.length + 1, 0) + at.character;
  let quote = "";
  let f = false;
  let deep = 0;
  for (let i = 0; i < end; i++) {
    const c = text[i];
    if (quote) {
      if (c === "\\") i++;
      else if (f && c === "{" && text[i + 1] === "{") i++;
      else if (f && c === "{") deep++;
      else if (deep && c === "}") deep--;
      else if (!deep && text.startsWith(quote, i)) {
        i += quote.length - 1;
        quote = "";
      } else if (c === "\n" && quote.length === 1) quote = ""; // it was not closed, and its line has ended
    } else if (c === "#") {
      const n = text.indexOf("\n", i);
      if (n < 0 || n >= end) return true;
      i = n;
    } else if (c === '"' || c === "'") {
      quote = text.startsWith(c.repeat(3), i) ? c.repeat(3) : c;
      f = /f/i.test(/[a-z]*$/i.exec(text.slice(Math.max(0, i - 2), i))![0]);
      deep = 0;
      i += quote.length - 1;
    }
  }
  return !!quote && !deep;
}
/** Where the name stands whose brackets are open at a place: of `f(a, g(b), |` that is f. */
export function called(text: string, at: Spot): Spot | undefined {
  const lines = text.split("\n");
  let deep = 0;
  for (let n = at.line; n >= Math.max(0, at.line - 60); n--) {
    const l = n === at.line ? lines[n].slice(0, at.character) : lines[n];
    for (let i = l.length - 1; i >= 0; i--) {
      const c = l[i];
      if (c === '"' || c === "'") {
        const from = l.lastIndexOf(c, i - 1);
        if (from >= 0) i = from;
      } else if (")]}".includes(c)) deep++;
      else if ("([{".includes(c)) {
        if (deep) deep--;
        else if (c === "(") {
          const name = /[A-Za-z_]\w*\s*$/.exec(l.slice(0, i));
          return name ? { line: n, character: name.index } : undefined;
        }
      }
    }
  }
}
/** The word that is being typed, and what stands before it. */
function typing(text: string, at: Spot) {
  const before = (text.split("\n")[at.line] ?? "").slice(0, at.character);
  const word = /[A-Za-z_]\w*$/.exec(before)?.[0] ?? "";
  const rest = before.slice(0, before.length - word.length);
  const member = /((?:[A-Za-z_]\w*\.)+)$/.exec(rest)?.[1].slice(0, -1);
  return { word, rest, member, dotted: rest.trimEnd().endsWith(".") };
}
/** A new name is made here, or an import is being written: nothing to offer. */
const making = /\b(def|class|as|global|nonlocal|for|lambda|del|async)\s+[\w\s,.]*$/;
/** The module that an expression like `np.linalg` stands for. */
function moduleOf(member: string, names: Map<string, string>, all: Names) {
  const [first, ...more] = member.split(".");
  const root = names.get(first);
  const module = root && [root, ...more].join(".");
  return module && all.has(module) ? module : undefined;
}
const cell = (path: string, text: string, at: Spot) => cellAt(path, text, at.line);

/* ── The answers ─────────────────────────────────────────────────────────── */

/** What a module offers does not change while one writes, and to work it out for numpy takes a quarter of a second each time. So the
 *  server is asked once, in a text of the desk's own, and the list is kept. */
async function members(session: Session, place: Place, module: string): Promise<any[]> {
  const lists: Map<string, any[]> = (place.memo.lists ??= new Map());
  const old = lists.get(module);
  if (old) return old;
  const r = await session.aside(...asked(module), "completion");
  const { names } = of(place);
  const items = tidy(r?.result?.items ?? r?.result ?? [], module)
    // `torch.os` and `torch.math` are there because torch needs them, not for its readers.
    .filter((i) => i.kind !== 9 || names.kind(module, i.label))
    .map((i) => ({ ...i, data: { ...i.data, of: module } }));
  if (items.length) lists.set(module, items);
  return items;
}
const asked = (module: string): [string, Spot] => [`import ${module} as m\nm.\n`, { line: 1, character: 2 }];
/** What the classes of a text make themselves, in the order in which it stands there: `self.hidden = …`, `size: int`, `def mix(self`.
 *  After `self.` they are what one is looking for, and torch has a hundred names beside them. */
export function ownNames(text: string) {
  const out = new Map<string, number>();
  const add = (name: string) => name.startsWith("__") || out.has(name) || out.set(name, out.size);
  for (const line of text.split("\n")) {
    const made = /^\s+(?:async\s+)?def\s+(\w+)\s*\(\s*(?:self|cls)\b|^\s+(\w+)\s*:(?!=)\s*\S/.exec(line);
    if (made) add(made[1] ?? made[2]);
    const left = /^\s+((?:\(?\s*self\.\w+\s*(?::[^=]+)?,?\s*)+)\)?\s*=(?!=)/.exec(line)?.[1];
    for (const [, name] of left?.matchAll(/\bself\.(\w+)/g) ?? []) add(name);
  }
  return out;
}
/** The likeliest first, and shorter: of "12.9999.abs" the number in the middle says nothing. Without a module they are the members of
 *  some thing. */
function tidy(items: any[], module?: string, text = "") {
  const own = module === undefined ? ownNames(text) : new Map<string, number>();
  const at = popular(
    module,
    items.map((i) => i.label),
  );
  return items.map((i) => {
    const [group, n] = own.has(i.label) ? ["000", own.get(i.label)!] : ["001", at.get(i.label)];
    return {
      ...i,
      sortText: n === undefined ? i.sortText?.replace(/^(\d\d)\.9999\./, "$1") : group + String(n).padStart(3, "0"),
    };
  });
}
const kinds = { c: 7, f: 3, v: 6, m: 9 };
const around: Record<string, (x: Around) => Promise<Message>> = {
  async "textDocument/completion"({ place, session, path, text, params, ask }) {
    const { names } = of(place);
    const { word, rest, member, dotted } = typing(text, params.position);
    const string = quoted(text, params.position);
    const written = string ? null : /^\s*(?:from\s+([\w.]+)\s+)?import\b/.exec(rest) || /^\s*from\b/.exec(rest);
    if (written) {
      // `import numpy as `: nearly everyone goes on with np.
      const as = /^\s*import\s+([\w.]+)\s+as\s+$/.exec(rest)?.[1];
      const alias = as && names.usual(as);
      if (as) return { result: { isIncomplete: false, items: alias ? [{ label: alias, kind: 9, detail: as }] : [] } };
      const r = await ask();
      // `os` has its path as a value and as a module. Once is enough.
      const items = new Map<string, any>((r.result?.items ?? r.result ?? []).map((i: any) => [i.label, i]));
      const from = written[1] ?? /([\w.]+)\.$/.exec(rest)?.[1];
      // Those that are built into Python have no file, and the server lists files.
      if (!from)
        for (const m of names.roots()) if (!items.has(m)) items.set(m, { label: m, kind: 9, sortText: `09.${m}` });
      return { result: { isIncomplete: false, items: tidy([...items.values()], from ?? "") } };
    }
    const here = member && !string ? bound(text) : undefined;
    const module = here && moduleOf(member!, here, names);
    if (module && !names.shadowed(module)) {
      const items = await members(session, place, module);
      if (items.length) return { result: { isIncomplete: false, items } };
    }
    const r = await ask();
    const all: any[] = r.result?.items ?? r.result ?? [];
    // `np.` before numpy is imported: the name says what is meant, and its import comes with whatever is chosen.
    const meant = !all.length && here && !here.has(member!) ? names.meant(member!) : undefined;
    if (meant) {
      const items = await members(session, place, meant.module ? `${meant.module}.${meant.name}` : meant.as!);
      const additionalTextEdits = bring(meant, text, cell(path, text, params.position));
      return { result: { isIncomplete: false, items: items.map((i) => ({ ...i, additionalTextEdits })) } };
    }
    const items = dotted ? tidy(all, undefined, text) : all;
    // All members are here, and each letter after the dot only leaves some of them out: no need to ask again.
    if (dotted) return { result: { isIncomplete: false, items } };
    const short = word.length < 2 && word !== "F" && word !== "T";
    if (short || making.test(rest) || /\d$/.test(rest) || string)
      return { result: { isIncomplete: !!word && short, items } };
    const have = new Set(items.map((i) => i.label));
    const { offers, more } = names.find(word, text, path, place.dir);
    offers.forEach((o, n) => {
      if (!have.has(o.name)) items.push(offered(o, n, text, cell(path, text, params.position)));
    });
    return { result: { isIncomplete: more, items } };
  },

  async "completionItem/resolve"({ place, session, params, ask }) {
    const { offer, of: module }: { offer?: Offer; of?: string } = params.data ?? {};
    const said = (value: string) => ({ result: { ...params, documentation: { kind: "markdown", value } } });
    if (offer) {
      const { module, name, as, via } = offer;
      const it = module ? await member(place, session, module, name) : "";
      return said(join(via ? "" : code(line(offer)), it || (await whole(place, module || as || name))));
    }
    if (module) {
      const it = await member(place, session, module, params.label);
      if (it) return said(it);
    }
    const r = await ask();
    const doc: string | undefined = r.result?.documentation?.value;
    if (doc === undefined) return r;
    const [head, rest] = apart(doc);
    return said(join(head, marked(rest)));
  },

  async "textDocument/hover"({ place, session, text, params, ask }) {
    const [r, where] = await Promise.all([ask(), session.ask("textDocument/definition", params)]);
    let value: string = r.result?.contents?.value;
    if (!value) return r;
    // Of a member that it does not know it tells what it knows of the call around it.
    if (stray(session, text, params.position, where.result)) [value, where.result] = [apart(value)[0], null];
    return { result: { ...r.result, contents: { kind: "markdown", value: await page(place, value, where.result) } } };
  },

  async "textDocument/definition"({ session, text, params, ask }) {
    const r = await ask();
    return stray(session, text, params.position, r.result) ? { result: null } : r;
  },

  /** While a call is written: what the parameter is that comes next, in the words of the library. */
  async "textDocument/signatureHelp"({ place, session, text, params, ask }) {
    const r = await ask();
    const all: any[] = r.result?.signatures ?? [];
    if (!all.length) return r;
    const name = called(text, params.position);
    const where = name && (await session.ask("textDocument/definition", { ...params, position: name })).result;
    const { file, line } = made(where);
    const doc =
      file && !file.startsWith(place.dir + "/")
        ? markdown((await of(place).library.about({ file, line }, 1500)).doc ?? "")
        : "";
    const { first, params: said } = parts(doc);
    for (const s of all) {
      let from = 0;
      for (const x of s.parameters ?? []) {
        const label: string = typeof x.label === "string" ? x.label : s.label.slice(...x.label);
        const at = s.label.indexOf(label, from);
        if (at < 0) continue;
        const short = plain(label);
        s.label = s.label.slice(0, at) + short + s.label.slice(at + label.length);
        moved(s.parameters, x, short.length - label.length);
        x.label = [at, (from = at + short.length)];
        const own = said.get(/^\*{0,2}(\w+)/.exec(label)?.[1] ?? "");
        if (own) x.documentation = { kind: "markdown", value: own };
        else if (x.documentation?.value) x.documentation.value = marked(x.documentation.value);
      }
      // What it gives comes after the last of them.
      s.label = s.label.slice(0, from) + plain(s.label.slice(from));
      if (doc) s.documentation = first ? { kind: "markdown", value: first } : undefined;
      else if (s.documentation?.value) s.documentation.value = marked(s.documentation.value);
    }
    return r;
  },

  async "textDocument/codeAction"({ place, session, path, text, params, ask }) {
    const r = await ask();
    const { names } = of(place);
    const uri = params.textDocument.uri;
    const ours = (params.context.diagnostics as any[])
      .filter((d) => d.code === "reportUndefinedVariable")
      .flatMap((d) => {
        const name = /^"(\w+)" is not defined/.exec(d.said ?? d.message)?.[1];
        if (!name) return [];
        return names.of(name, text, path, place.dir).slice(0, 5).map((o, n) => ({
          title: o.via ? `Change to ${o.via}.${name}` : `Add "${line(o)}"`,
          kind: "quickfix",
          isPreferred: !n,
          diagnostics: [d],
          edit: { changes: { [uri]: o.via ? [{ range: d.range, newText: `${o.via}.${name}` }] : bring(o, text, cell(path, text, d.range.start)) } },
        })); // prettier-ignore
      });
    if (!ours.length) return r;
    const lost = undefineds(session.said(path));
    if (new Set(lost.map((l) => l.name)).size > 1) {
      const { text: now, added } = complete(text, lost, path, names, place.dir);
      if (added.length > 1)
        ours.push({
          title: `Add all ${added.length} missing imports`,
          kind: "quickfix",
          isPreferred: false,
          diagnostics: params.context.diagnostics,
          edit: { changes: { [uri]: changes(text, now) } },
        });
    }
    // What the server proposes of the same kind knows only what is loaded, and not what is likely.
    const theirs = (r.result ?? []).filter((a: any) => !/^(from \S+ import|import) /i.test(a.title));
    return { result: [...ours, ...theirs] };
  },
};
export default around;

/** Where something is made, of what the server gives as an answer to that. */
function made(where: any): { file: string; line: number } {
  const target = [where ?? []].flat()[0];
  return target
    ? {
        file: fromUri(target.targetUri ?? target.uri),
        line: (target.targetSelectionRange ?? target.range).start.line,
      }
    : { file: "", line: 0 };
}
/** Whether the server leads somewhere else than to the member that was asked for: in `print(net(x).softmax(1))` to `print`, when it
 *  does not know what a net gives. */
function stray(session: Session, text: string, at: Spot, where: any) {
  const line = text.split("\n")[at.line] ?? "";
  const from = /\w*$/.exec(line.slice(0, at.character))!.index;
  const word = /^\w*/.exec(line.slice(from))![0];
  const target = [where ?? []].flat()[0];
  const range = target?.targetSelectionRange ?? target?.range;
  if (!range || !word || !/\.\s*$/.test(line.slice(0, from)) || range.start.line !== range.end.line) return false;
  const file = fromUri(target.targetUri ?? target.uri);
  let there: string;
  try {
    there = (session.text(file) ?? readFileSync(file, "utf8")).split("\n")[range.start.line] ?? "";
  } catch {
    return false;
  }
  const name = there.slice(range.start.character, range.end.character);
  return !!name && /^\w+$/.test(name) && name !== word;
}
/** What is said of a name: how the server sees it, and the documentation from where it is made. */
async function page(place: Place, value: string, where: any) {
  let [head, said] = apart(value);
  const { file, line } = made(where);
  said = marked(said);
  // Of the reader's own files the server knows everything, also what is not saved.
  if (!file || file.startsWith(place.dir + "/") || /^```python\n\((variable|parameter|constant)\)/.test(head))
    return join(head, said);
  const many = forms(head) > 2;
  const a = await of(place).library.about({ file, line, ...(many ? { call: true } : {}) }, 3000);
  if (a.doc) said = markdown(a.doc, a.name?.split(".").pop());
  // Twelve ways to call it, each with types that nobody else uses, say less than the one that people write.
  if (many)
    head = a.call
      ? code([/^```python\n(\(\w+\))/.exec(head)?.[1] ?? "", spread(a.call)].join(" ").trim())
      : fewer(head);
  return join(head, said);
}
/** The same for something in a module, asked in a text of the desk's own. */
async function member(place: Place, session: Session, module: string, name: string) {
  const text = `import ${module} as m\nm.${name}()\n`;
  const at = { line: 1, character: 3 };
  const [r, where] = await Promise.all([session.aside(text, at, "hover"), session.aside(text, at, "definition")]);
  const value = r?.result?.contents?.value;
  return value ? page(place, value, where?.result) : "";
}
/** What a module says about itself. */
const whole = async (place: Place, module: string) =>
  markdown((await of(place).library.about({ module }, 2500)).doc ?? "");
const code = (text: string) => "```python\n" + text + "\n```";

/** The places of the parameters after one that has become shorter. */
function moved(all: any[], after: any, by: number) {
  for (const x of all.slice(all.indexOf(after) + 1))
    if (Array.isArray(x.label)) x.label = x.label.map((n: number) => n + by);
}
function offered(o: Offer, n: number, text: string, at?: [number, number]) {
  return {
    label: o.name,
    labelDetails: { description: o.via ? `${o.via}.${o.name}` : o.module || (o.as !== o.name && o.as) || "module" },
    kind: kinds[o.kind],
    sortText: `15${String(n).padStart(3, "0")}`,
    insertText: o.via ? `${o.via}.${o.name}` : o.name,
    filterText: o.name,
    additionalTextEdits: o.via ? [] : bring(o, text, at),
    data: { offer: o },
  };
}

/* ── What is shown ───────────────────────────────────────────────────────── */

const fromUri = (uri: string) => {
  try {
    return fileURLToPath(uri);
  } catch {
    return "";
  }
};
/** What a name is, and what is said about it. */
function apart(value: string): [head: string, said: string] {
  const m = /^((?:```python\n[\s\S]*?\n```\s*)+)(?:---\n)?([\s\S]*)$/.exec(value.trim());
  return m ? [m[1].trim(), m[2].trim()] : ["", value];
}
const join = (head: string, said: string) => [plain(head), said].filter(Boolean).join("\n\n---\n");
/** Without the places where nothing is known: `device: Unknown | None = None` is `device = None`, `Dataset[Unknown]` a Dataset. */
export const plain = (head: string) =>
  clear(head)
    .replace(/: Unknown(?: \| None)?(?= ?=|,|\n|\)|$)/gm, "")
    .replace(/ -> Unknown$/gm, "")
    .replace(/\[Unknown(?:, Unknown)*\]/g, "");
/** In how many ways it can be called. */
const forms = (head: string) => head.match(/^(async )?def /gm)?.length ?? 0;
function fewer(head: string) {
  const all = head.replace(/\n```$/, "").split(/\n(?=(?:async )?def )/);
  const [first, ...rest] = /^```python\n(\(\w+\)\s*)?$/.test(all[0]) ? [all[0] + "\n" + all[1], ...all.slice(2)] : all;
  return rest.length > 1 ? `${first.trimEnd()}\n\n${rest[0].trimEnd()}\n\n# and ${rest.length - 1} more\n\`\`\`` : head;
}
/** A call that is too long for one line, with a line for each of its parameters. */
export function spread(call: string) {
  const m = /^([\w.]+)\((.*)\)(\s*->.*)?$/s.exec(call);
  if (!m) return call;
  const parts = [""];
  let deep = 0;
  let quote = "";
  for (const c of m[2]) {
    if (quote) quote = c === quote ? "" : quote;
    else if (c === "'" || c === '"') quote = c;
    else if ("([{".includes(c)) deep++;
    else if (")]}".includes(c)) deep--;
    if (c === "," && !deep && !quote) parts.push("");
    else parts[parts.length - 1] += c;
  }
  const all = parts.map((p) => p.trim()).filter(Boolean);
  return call.length < 64 ? `def ${call}` : `def ${m[1]}(\n${all.map((p) => "    " + p).join(",\n")}\n)${m[3] ?? ""}`;
}

/* ── Before anyone asks ──────────────────────────────────────────────────── */

/** The members of a large module take the server a second the first time. So it is asked for those of each module that a file imports
 *  as soon as the import is there. */
export async function warm(place: Place, session: Session, text: string) {
  const { names } = of(place);
  await names.ready;
  for (const module of new Set(bound(text).values()))
    if (names.has(module) && !names.shadowed(module) && !place.memo.lists?.has(module))
      await members(session, place, module);
}

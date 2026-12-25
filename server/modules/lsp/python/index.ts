// What an IDE knows of imported modules beyond the language server: names that are not imported yet with the line that brings them, the
// documentation as the library itself has it, and answers that are there when the first dot is typed. The server does the types.
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import type { Around, Place } from "../servers.ts";
import type { Message, Session } from "../session.ts";
import { Library } from "./about.ts";
import { markdown, marked, parts } from "./docstring.ts";
import { cellAt, changes, complete, undefineds } from "./imports.ts";
import { clear } from "./lent.ts";
import { borrowed, bound, bring, imported, line, Names, type Offer } from "./names.ts";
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
  const { names } = of(place);
  const written = many(names, module);
  const r = written ? null : await session.aside(...asked(module), "completion");
  const all: any[] = written ?? r?.result?.items ?? r?.result ?? [];
  const have = new Set(all.map((i) => i.label));
  const grown = Object.entries((place.memo.grown?.get(module) ?? {}) as Record<string, "c" | "f" | "v">);
  const more = all.length ? grown.filter(([n]) => !have.has(n)) : [];
  const items = tidy([...all, ...more.map(([label, k]) => ({ label, kind: kinds[k], data: {} }))], names, module)
    // `torch.os` and `torch.math` are there because torch needs them, not for its readers.
    .filter((i) => i.kind !== 9 || names.kind(module, i.label))
    .map((i) => ({ ...i, data: { ...i.data, of: module } }));
  if (items.length) lists.set(module, items);
  return items;
}
/** The names in a module that has thousands, as `transformers` has. To say what each of them is the server would read them all, for ten
 *  seconds, and they are known here. */
function many(names: Names, module: string) {
  const all = names.all(module);
  return all && all.size > 2000
    ? [...all].map(([label, k]) => ({ label, kind: kinds[k], data: { of: module } }))
    : undefined;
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
function tidy(items: any[], names: Names, module?: string, text = "") {
  const own = module === undefined ? ownNames(text) : new Map<string, number>();
  const at = popular(
    module,
    items.map((i) => i.label),
    names.use(module, module === undefined ? imported(text) : [module.split(".")[0]]),
  );
  return items.map((i) => {
    const [group, n] = own.has(i.label) ? ["000", own.get(i.label)!] : ["001", at.get(i.label)];
    // What begins with a line is not for others, also where the server puts it before what was inherited.
    const rest = (i.label[0] === "_" ? "9" : "") + (i.sortText?.replace(/^(\d\d)\.9999\./, "$1") ?? "12" + i.label);
    return { ...i, sortText: n === undefined ? rest : group + String(n).padStart(4, "0") };
  });
}
const kinds = { c: 7, f: 3, v: 6, m: 9 };
const around: Record<string, (x: Around) => Promise<Message>> = {
  async "textDocument/completion"(x) {
    const { place, session, path, text, params, ask } = x;
    const { names } = of(place);
    const { word, rest, member, dotted } = typing(text, params.position);
    const string = quoted(text, params.position);
    const written = string ? null : /^\s*(?:from\s+([\w.]+)\s+)?import\b/.exec(rest) || /^\s*from\b/.exec(rest);
    if (written) {
      // `import numpy as `: nearly everyone goes on with np.
      const as = /^\s*import\s+([\w.]+)\s+as\s+$/.exec(rest)?.[1];
      const alias = as && names.usual(as);
      if (as) return { result: { isIncomplete: false, items: alias ? [{ label: alias, kind: 9, detail: as }] : [] } };
      const from = written[1] ?? /([\w.]+)\.$/.exec(rest)?.[1];
      const all = written[1] && many(names, written[1]);
      const r = all ? { result: all } : await ask();
      // `os` has its path as a value and as a module. Once is enough.
      const items = new Map<string, any>((r.result?.items ?? r.result ?? []).map((i: any) => [i.label, i]));
      // Those that are built into Python have no file, and the server lists files.
      if (!from)
        for (const m of names.roots()) if (!items.has(m)) items.set(m, { label: m, kind: 9, sortText: `09.${m}` });
      return { result: { isIncomplete: false, items: tidy([...items.values()], names, from ?? "") } };
    }
    const here = member && !string ? bound(text) : undefined;
    const module = here && moduleOf(member!, here, names);
    if (module && !names.shadowed(module)) {
      const items = await members(session, place, module);
      if (items.length) return { result: { isIncomplete: false, items } };
    }
    const { known: knew } = names;
    const r = await ask();
    // More is known by now: another Python has been found for this text, or the names of this one have been read.
    if (of(place).names !== names || knew !== names.known) return around["textDocument/completion"](x);
    let all: any[] = r.result?.items ?? r.result ?? [];
    // While the names of this Python are read for the first time, what was imported is taken for a module. If it is something else it
    // only costs a question.
    const [first, ...inner] = member?.split(".") ?? [];
    const guess = names.known || !here?.has(first) ? undefined : [here.get(first), ...inner].join(".");
    if (guess)
      all = all
        .filter((i) => i.kind !== 9 || !borrowed(i.label))
        .map((i) => ({ ...i, data: { ...i.data, of: guess } }));
    // `np.` before numpy is imported: the name says what is meant, and its import comes with whatever is chosen.
    const meant = !all.length && here && !here.has(member!) ? names.meant(member!) : undefined;
    if (meant) {
      const items = await members(session, place, meant.module ? `${meant.module}.${meant.name}` : meant.as!);
      const additionalTextEdits = bring(meant, text, cell(path, text, params.position));
      return { result: { isIncomplete: false, items: items.map((i) => ({ ...i, additionalTextEdits })) } };
    }
    const items = dotted ? tidy(all, names, guess, text) : all;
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
    // What it knows only when it is written out, what a decorator hides, and documentation in a form that the server leaves as it is.
    if (/^```python\nundefined\n```|\((?:\.\.\.|\*args: Any, \*\*kwargs: Any)\)/.test(head) || raw.test(rest)) {
      const more = await inText(place, session, r.result);
      if (more) return said(more);
    }
    return said(join(head === "```python\nundefined\n```" ? "" : head, marked(rest)));
  },

  async "textDocument/hover"({ place, session, text, params, ask }) {
    const [r, where] = await Promise.all([ask(), session.ask("textDocument/definition", params)]);
    where.result = truly(place, where.result);
    let value: string = r.result?.contents?.value;
    const it = !where.result?.length && inModule(text, params.position, of(place).names);
    const runs = it && (await running(place, it.module, it.name));
    if (runs) return { result: { ...r.result, contents: { kind: "markdown", value: runs } } };
    if (!value) return r;
    // Of a member that it does not know it tells what it knows of the call around it.
    if (stray(session, text, params.position, where.result)) [value, where.result] = [apart(value)[0], null];
    return { result: { ...r.result, contents: { kind: "markdown", value: await page(place, value, where.result) } } };
  },

  async "textDocument/definition"({ place, session, text, params, ask }) {
    const r = await ask();
    return { ...r, result: stray(session, text, params.position, r.result) ? null : truly(place, r.result) };
  },

  /** While a call is written: what the parameter is that comes next, in the words of the library. */
  async "textDocument/signatureHelp"({ place, session, text, params, ask }) {
    const r = await ask();
    const name = called(text, params.position);
    // A network that is called is none to the server, though it knows of its name what it takes.
    if (!r.result?.signatures?.length && name) {
      const seen = (await session.ask("textDocument/hover", { ...params, position: name })).result?.contents?.value;
      const it = inModule(text, name, of(place).names);
      const own = it && (await of(place).library.about(it, 600)).call;
      const [, takes = own, gives = ""] =
        /^```python\n\(\w+\) def \w+(\([\s\S]*\))( -> .*)?\n```/.exec(plain(seen ?? "")) ?? [];
      if (!takes) return r;
      const s = { label: `()${gives}` };
      const activeParameter = asWritten(s, takes.replace(/\s+/g, " "), text, name, params.position);
      return { result: { signatures: [s], activeSignature: 0, activeParameter } };
    }
    const all: any[] = r.result?.signatures ?? [];
    if (!all.length) return r;
    const where = name && (await session.ask("textDocument/definition", { ...params, position: name })).result;
    const { file, line } = made(where);
    const its = file && !file.startsWith(place.dir + "/") ? await of(place).library.about({ file, line }, 600) : {};
    const doc = markdown(its.doc ?? "", its.name?.split(".").pop());
    const { first, params: said } = parts(doc);
    if (all.length === 1 && its.call && anything.test(all[0].label) && !anything.test(its.call.replace(/^\w+/, "")))
      r.result.activeParameter = asWritten(all[0], its.call, text, name!, params.position);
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

/** What the desk has written about a package (spelled.ts) is not where anybody wants to go: the same line of the package itself is. */
function truly(place: Place, where: any) {
  const mend = (t: any) => {
    const [, name, inside] = /\/spelled\/(\w+)-stubs\/(.+)\.pyi$/.exec(t.targetUri ?? t.uri ?? "") ?? [];
    const file = name && place.memo.site?.map((d: string) => resolve(d, name, inside + ".py")).find(existsSync);
    if (!file) return t;
    const uri = pathToFileURL(file).href;
    const top = { start: { line: 0, character: 0 }, end: { line: 0, character: 0 } };
    if (inside !== "__init__") return t.targetUri ? { ...t, targetUri: uri } : { ...t, uri };
    return t.targetUri ? { ...t, targetUri: uri, targetRange: top, targetSelectionRange: top } : { uri, range: top };
  };
  return Array.isArray(where) ? where.map(mend) : where && mend(where);
}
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
  const hidden = open.exec(head);
  if (hidden && a.call && !open.test(`${hidden[1]}${a.call}`))
    head = code(`${hidden[1]}${spread(a.call.replace(/ -> .*$/, ""), hidden[2])}${hidden[3] ?? ""}`);
  // Twelve ways to call it, each with types that nobody else uses, say less than the one that people write.
  else if (many)
    head = a.call
      ? code([/^```python\n(\(\w+\))/.exec(head)?.[1] ?? "", spread(a.call)].join(" ").trim())
      : fewer(head);
  return join(head, said);
}
/** What a decorator has made takes anything, as far as the server can see. How it was written says more. */
const anything = /^\((?:\.\.\.|\*args(?:: Any)?(?:, \*\*kwargs(?:: Any)?)?)\)/;
/** The parameters as they stand in the source, for the box that shows them while a call is written; and which of them comes now. */
function asWritten(s: any, call: string, text: string, name: Spot, at: Spot) {
  const all = divided(call.slice(call.indexOf("(") + 1, call.lastIndexOf(")")));
  s.label = `(${all.join(", ")})${s.label.slice(s.label.indexOf(")") + 1)}`;
  const bare = (p: string) => /^\*{0,2}\w*/.exec(p)![0];
  const own = all.filter((p) => !/^[*/]$/.test(p));
  let from = 1;
  s.parameters = own.map((p) => {
    const start = s.label.indexOf(p, from);
    from = start + p.length;
    return { label: [start, from] };
  });
  delete s.activeParameter;
  const lines = text.split("\n").slice(name.line, at.line + 1);
  lines[lines.length - 1] = lines.at(-1)!.slice(0, at.character);
  lines[0] = lines[0].slice(name.character);
  const given = pieces(lines.join("\n").replace(/^[^(]*\(/, ""));
  const key = /^\s*(\w+)\s*=(?!=)/.exec(given.at(-1)!)?.[1];
  const rest = own.findIndex((p) => p.startsWith(key ? "**" : "*") && (key || !p.startsWith("**")));
  if (key)
    return Math.max(
      own.findIndex((p) => bare(p) === key),
      rest,
    );
  const only = all.findIndex((p) => p[0] === "*");
  const byPlace = only < 0 ? own.length : own.indexOf(all.slice(0, only).findLast((p) => p !== "/") ?? "") + 1;
  return given.length <= byPlace ? given.length - 1 : rest;
}
const open =
  /^```python\n((?:\(\w+\) )?)(def|class) \w+\((?:\.\.\.|\*args(?:: Any)?(?:, \*\*kwargs(?:: Any)?)?)\)( -> .*)?\n```$/;
/** The same for something in a module, asked in a text of the desk's own. */
async function member(place: Place, session: Session, module: string, name: string) {
  const text = `import ${module} as m\nm.${name}()\n`;
  const at = { line: 1, character: 3 };
  const [r, where] = await Promise.all([session.aside(text, at, "hover"), session.aside(text, at, "definition")]);
  const value = r?.result?.contents?.value;
  // The server may have a word for it and no place where it is made.
  const runs = where?.result?.length ? "" : await running(place, module, name);
  return runs || (value ? page(place, value, where?.result) : "");
}
/** The same for what is there only when the module runs. */
async function running(place: Place, module: string, name: string) {
  const { names, library } = of(place);
  if (!names.has(module) || names.shadowed(module)) return "";
  const a = await library.about({ module, name }, 3000);
  if (!a.name) return "";
  return join(code(a.call ? spread(a.call, a.kind === "class" ? "class" : "def") : name), markdown(a.doc ?? "", name));
}
/** The module and the name, when a place in a text lies in the last word of something like `np.linalg.norm`. */
function inModule(text: string, at: Spot, all: Names) {
  const line = text.split("\n")[at.line] ?? "";
  const from = /\w*$/.exec(line.slice(0, at.character))!.index;
  const member = /((?:[A-Za-z_]\w*\.)+)$/.exec(line.slice(0, from))?.[1].slice(0, -1);
  const name = /^\w*/.exec(line.slice(from))![0];
  const module = member && name && moduleOf(member, bound(text), all);
  return module ? { module, name } : undefined;
}
const raw =
  /(^|\n)\s*:(param|returns?|raises|rtype)\b|:(class|meth|func|mod|attr|math):|\.\. \w+::|~\w+\.\w|(^|\n)\.\s+@\w|(^|\n)={5,}\n/;
/** What is said of an entry of a list when it stands in the text. */
async function inText(place: Place, session: Session, { label, data }: any) {
  const { line, character } = data?.position ?? {};
  const all = (session.text(fromUri(data?.uri ?? "")) ?? "").split("\n");
  if (all[line] === undefined) return "";
  all[line] = all[line].slice(0, character).replace(/\w*$/, "") + label;
  const text = all.join("\n");
  const at = { line, character: all[line].length - 1 };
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
    .replace(/\(\(\.\.\.\) -> Unknown\)|\(\.\.\.\) -> Unknown\b/g, "Callable")
    // What it gives, when the server knows only a part of that.
    .replace(/^(\)|.*\bdef \w+\((?:[^()\n]|\([^()\n]*\))*\)) -> (?:_|.*\bUnknown\b.*)$/gm, "$1")
    .replace(/\[(?:Unknown(?:, Unknown)*|Never)\]/g, "")
    // Which function a type variable belongs to.
    .replace(/\b(\w+)@\w+\b/g, "$1")
    // Without a type the sign stands close, as everybody writes it.
    .replace(/(^|[(,]\s*)(\w+) = /gm, "$1$2=");
/** In how many ways it can be called. */
const forms = (head: string) => head.match(/^(async )?def /gm)?.length ?? 0;
function fewer(head: string) {
  const all = head.replace(/\n```$/, "").split(/\n(?=(?:async )?def )/);
  const [first, ...rest] = /^```python\n(\(\w+\)\s*)?$/.test(all[0]) ? [all[0] + "\n" + all[1], ...all.slice(2)] : all;
  return rest.length > 1 ? `${first.trimEnd()}\n\n${rest[0].trimEnd()}\n\n# and ${rest.length - 1} more\n\`\`\`` : head;
}
/** What stands between commas, those within brackets and quotes left out. */
const divided = (text: string) =>
  pieces(text)
    .map((p) => p.trim())
    .filter(Boolean);
function pieces(text: string) {
  const parts = [""];
  let deep = 0;
  let quote = "";
  for (const c of text) {
    if (quote) quote = c === quote ? "" : quote;
    else if (c === "'" || c === '"') quote = c;
    else if ("([{".includes(c)) deep++;
    else if (")]}".includes(c)) deep--;
    if (c === "," && !deep && !quote) parts.push("");
    else parts[parts.length - 1] += c;
  }
  return parts;
}
/** A call that is too long for one line, with a line for each of its parameters. */
export function spread(call: string, what = "def") {
  const m = /^([\w.]+)\((.*)\)(\s*->.*)?$/s.exec(call);
  if (!m) return call;
  const all = divided(m[2]);
  return call.length < 64
    ? `${what} ${call}`
    : `${what} ${m[1]}(\n${all.map((p) => "    " + p).join(",\n")}\n)${m[3] ?? ""}`;
}

/* ── Before anyone asks ──────────────────────────────────────────────────── */

/** The members of a large module take the server a second the first time. So it is asked for those of each module that a file imports
 *  as soon as the import is there. */
export async function warm(place: Place, session: Session, text: string) {
  const { names, library } = of(place);
  await names.ready;
  const all = [...new Set(bound(text).values())].filter((m) => names.has(m) && !names.shadowed(m));
  for (const module of all) if (!place.memo.lists?.has(module)) await members(session, place, module);
  // What is written in C has its documentation only when it is loaded. `torch.` and then `matmul` is no moment to wait for that.
  library.load(all);
  const grown: Map<string, object> = (place.memo.grown ??= new Map());
  for (const module of all)
    if (!grown.has(module)) {
      grown.set(module, {});
      void library.inside(module).then((more) => {
        grown.set(module, more);
        if (Object.keys(more).length) place.memo.lists?.delete(module);
      });
    }
}

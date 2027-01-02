// What an IDE knows of headers in C and C++ beyond the language server: what each is for, which library it comes from and how that
// is got, which one was meant, and names without the ways of those who wrote the library.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { basename, dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { cache } from "../../config.ts";
import { which } from "../../tools.ts";
import { plainly } from "../../cpp.ts";
import type { Whose } from "../../../shared/lsp.ts";
import { foreign } from "../../../shared/ordinary.ts";
import {
  about,
  elsewhere,
  headersOf,
  inC,
  inCpp,
  inherited,
  inUnix,
  libraries,
  libraryOf,
  libraryWith,
  often,
  proper,
} from "../../headers.ts";
import { getting } from "./absent.ts";
import type { Around, Place } from "./servers.ts";
import { cHover, natural, plainDoc } from "./clang.ts";
import { brings, familyOf, homeOf, missing } from "./classics.ts";
import type { Message } from "./session.ts";
import { change, closest, headerOf, type Fix } from "./slips.ts";

/**
 * Files of the desk's that include what a program in C may want, so that clangd has read it all once and offers `socket` with its
 * header to whoever has not included it. Each header of a library has a file for itself: some take each other's names.
 */
export function readers(p: Place): string[] {
  const dir = join(cache, "headers");
  const text = (names: string[]) => names.map((n) => `#if __has_include(<${n}>)\n#include <${n}>\n#endif\n`).join("");
  const files = new Map([["c.c", text([...Object.keys(inC), ...Object.keys(inUnix)])]]);
  for (const h of libraries.filter((l) => !l.plus).flatMap(headersOf))
    if (p.libs.where(h)) files.set(h.replace(/\W/g, "_") + ".c", `#include <${h}>\n`);
  mkdirSync(dir, { recursive: true });
  return [...files].map(([name, t]) => {
    const f = join(dir, name);
    if (!existsSync(f) || readFileSync(f, "utf8") !== t) writeFileSync(f, t);
    return f;
  });
}

/** A file with nothing in it, for a server that is only to be given something to read. */
export function nothing(): string {
  const f = join(cache, "headers", "nothing.c");
  if (!existsSync(f)) {
    mkdirSync(join(cache, "headers"), { recursive: true });
    writeFileSync(f, "// Read by clangd so that it makes its index anew.\n");
  }
  return f;
}

/** Whether a file is in C. A .h does not say so itself: it is what its neighbours are. */
const inPlainC = (path: string, p: Place) =>
  /\.c$/i.test(path) || (/\.h$/i.test(path) && !p.files().some((f) => /\.(cc|cpp|cxx)$/i.test(f)));
/** What comes with the compiler, the language's own first. */
const standard = (plain: boolean) => (plain ? { ...inC, ...inUnix } : { ...inCpp, ...inC, ...inUnix });
/** Names that a library has and that a program's own files have as often. */
const common = /^(check|form|menu|panel|term|uv)\.h$/;
const isHeader = /\.(h|hh|hpp|hxx|inc|ipp|tpp)$/i;
const sentence = (s: string) => s[0].toUpperCase() + s.slice(1);
/** The header that a line includes, and where in the line its name stands. */
export function included(line: string) {
  const m = /^(\s*#\s*(?:include|import)\s*)(?:<([^>\n]*)>|"([^"\n]*)")/.exec(line);
  const name = m?.[2] ?? m?.[3];
  return m && name
    ? { name, own: m[3] !== undefined, from: m[1].length + 1, to: m[1].length + 1 + name.length }
    : undefined;
}

/** The headers of the system that a text includes. */
const brought = (lines: string[]) => new Set(lines.map(included).flatMap((x) => (x && !x.own ? [x.name] : [])));

/* ── One that is not there ───────────────────────────────────────────────── */

/** What only follows from it: names that it would have declared. */
const lost =
  /^(Use of undeclared|Unknown (type|class|template) name|Call to undeclared|No (member|type|template) named|Undeclared)/;
/** Said of a line in which such a name stands, they mean nothing. */
const confused = /^(Expected|Incomplete|Subscripted|Member reference|Indirection|Variable has incomplete)/;

/** The lines that include something: what has to be read before anything behind a dot is known. */
const includes = (text: string) => (text.match(/^\s*#\s*include\b.*$/gm) ?? []).join("\n");
/** Until then clangd answers with whatever its index has. It says what is wrong with a file as soon as it has read it. */
const count = (r: Message) => (r.result?.items ?? r.result ?? []).length;
async function whenRead(p: Place, path: string, text: string, now: () => string | undefined) {
  const read = () => p.memo.read?.get(path) === includes(text);
  for (let i = 0; i < 200 && !read() && now() === text; i++) await new Promise((r) => setTimeout(r, 50));
}

/** What is said of a header that no library here has: it is misspelled, or for another language or system. */
export function misnamed(name: string, path: string, plain = /\.c$/i.test(path)) {
  if (libraryOf(name)) return;
  if (plain && inCpp[name]) return { message: `${name} is a header of C++, and this file is in C.` };
  const other = elsewhere[name.toLowerCase()];
  if (other) return { message: `${name} belongs to ${other[0]}. ${other[1]}` };
  const there = standard(plain);
  const right = there[name + ".h"]
    ? name + ".h"
    : closest(name, [...Object.keys(there), ...libraries.map((l) => l.main)]);
  if (right) return { message: `There is no ${name} on this machine. Did you mean ${right}?`, right };
}
/** What is said of a header that is not there. `right`: the name to write instead. `from`: how to
 *  ask for the library that has it. */
function absent(
  name: string,
  own: boolean,
  path: string,
  p: Place,
): { message: string; right?: string; from?: string } {
  const plain = inPlainC(path, p);
  const library = !(own && common.test(name)) && libraryOf(name);
  if (library)
    return {
      message: `${name} belongs to ${library.name}, which is not on this machine.`,
      from: `Get ${library.name}`,
    };
  if (own) {
    const files = p.files().filter((f) => f !== path && isHeader.test(f));
    const to = (f: string) => relative(dirname(path), f);
    const same = files.find((f) => basename(f) === basename(name));
    if (same) return { message: `There is no file ${name} here, but ${to(same)}.`, right: to(same) };
    const right = closest(name, [...files.map(to), ...Object.keys(standard(plain))]);
    return { message: `There is no file ${name} here.${right ? ` Did you mean ${right}?` : ""}`, right };
  }
  return (
    misnamed(name, path, plain) ?? {
      message: `There is no ${name} on this machine.`,
      from: /^[\w+.-]+(\/[\w+.-]+)*$/.test(name) ? "Look for its library" : undefined,
    }
  );
}
export function told(list: any[], text: string, path: string, p: Place) {
  const now = includes(text);
  if ((p.memo.read ??= new Map()).get(path) !== now) (p.memo.readAt ??= new Map()).set(path, Date.now());
  p.memo.read.set(path, now);
  const lines = text.split("\n");
  let missing: { d: any; n: number } | undefined;
  /** Names in the text that are meant to be a header, and what the program lacks because of it. */
  const meant = new Set<string>();
  const say = (d: any, n: number, at: { name: string; own: boolean; from: number; to: number }) => {
    const { name, own, from: start, to } = at;
    const { message, right, from } = absent(name, own, path, p);
    if (right) meant.add(right);
    // Headers of libraries bring these along.
    else for (const h of ["stddef.h", "stdint.h"]) meant.add(h);
    const fixes = right ? [change(n, start, to, right, `Change to ${right}`)] : from ? getting(name, from, p) : [];
    const range = { start: { line: n, character: start }, end: { line: n, character: to } };
    return { ...d, said: d.said ?? d.message, at: range, message, fixes };
  };
  const out = list.flatMap((d) => {
    // It stands in the first line, and what it counts are not the program's mistakes.
    if (d.code === "fatal_too_many_errors") return [];
    const n = d.range.start.line;
    // Missed where the next line begins.
    const open = /^Expected '>'/.test(d.message) && /^\s*#\s*include\s*<[^>]*?(?=\s*$)/.exec(lines[n - 1] ?? "");
    if (open) {
      const at = { line: n - 1, character: open[0].length };
      return [{ ...d, said: d.said ?? d.message, at: { start: at, end: at }, message: "The > is missing here.", fixes: [change(n - 1, at.character, at.character, ">", "Add >")] }]; // prettier-ignore
    }
    const name = /^'(.+)' file not found$/.exec(d.said ?? d.message)?.[1];
    if (!name) return [d];
    const at = included(lines[n] ?? "");
    if (at?.name !== name) return [d];
    // It may be in a folder that only its library names. Then it is known from now on, and the server starts again.
    if (!at.own && p.libs.has(name)) return [];
    missing ??= { d, n };
    return [say(d, n, at)];
  });
  if (!missing) return out;
  // The server says it of the first, and does not look for those below it.
  const plain = inPlainC(path, p);
  let depth = 0;
  for (const [n, line] of lines.entries()) {
    depth += /^\s*#\s*if/.test(line) ? 1 : /^\s*#\s*endif/.test(line) ? -1 : 0;
    const at = n > missing.n && !depth && included(line);
    if (!at || at.own || standard(plain)[at.name] || p.libs.where(at.name)) continue;
    if (out.some((d) => d.range.start.line === n) || !(libraryOf(at.name) || misnamed(at.name, path, plain))) continue;
    out.push({ ...say(missing.d, n, at), range: { start: { line: n, character: at.from }, end: { line: n, character: at.to } } }); // prettier-ignore
  }
  // The compiler stops at the header. The editor goes on, and what it then does not know is no mistake of the program's.
  const spelled = (d: any) =>
    /did you mean/i.test(d.message) || d.relatedInformation?.some((n: any) => /^Did you mean/i.test(n.message));
  const follows = (d: any) =>
    d.fixes?.length
      ? d.fixes.some((f: Fix) => meant.has(/^Add #include <(.+)>$/.exec(f.title)?.[1] ?? ""))
      : lost.test(d.message) && !spelled(d);
  const dark = new Set(out.filter(follows).map((d) => d.range.start.line));
  return out.filter((d) => !follows(d) && !(confused.test(d.message) && dark.has(d.range.start.line)));
}

/* ── Which there are ─────────────────────────────────────────────────────── */

/** Folders and files that are there for other headers, not for programs. */
const inner = /^(asm|asm-generic|bits|c\+\+|debug|decimal|experimental|ext|finclude|gnu|openacc|parallel|pstl|tr1|tr2|backward|[\w-]+-linux-gnu)(\/|$)|(^|\/)_|\.(tcc|def|modulemap)$/; // prettier-ignore
function headers(p: Place, path: string, typed: string, theirs: string[]) {
  const plain = inPlainC(path, p);
  const all = new Map<string, { order: string; note: string }>();
  const add = (names: Iterable<string>, order: string, note = "") => {
    for (const n of names) if (!all.has(n)) all.set(n, { order, note });
  };
  add(often[plain ? "c" : "cpp"], "0");
  if (plain) add(Object.keys(inC), "1");
  else {
    add(Object.keys(inCpp), "1");
    // C++ has these under names of its own.
    const twice = new Set(Object.keys(inC).filter((n) => inCpp["c" + n.slice(0, -2)]));
    add(Object.keys(inC).filter((n) => !twice.has(n)), "3"); // prettier-ignore
    add(twice, "5");
  }
  add(Object.keys(inUnix), plain ? "2" : "4");
  for (const l of libraries) {
    const here = !!p.libs.where(l.main);
    if (!plain || !l.plus) add([l.main], here ? "3" : "7", here ? l.name : "not installed yet");
  }
  // The server lists one folder at a time, each name with the sign that ends the line.
  const folder = typed.replace(/[^/]*$/, "");
  add(theirs.map((n) => folder + n).filter((n) => !inner.test(n)), "8"); // prettier-ignore
  return all;
}

/* ── What clangd offers ──────────────────────────────────────────────────── */

/** The comment above another function of the same name, when this one has none: `push_back(value_type &&)` in the library of GNU
 *  is only described where `push_back(const value_type &)` is. */
export function sibling(text: string, line: number, name: string): string {
  const lines = text.split("\n");
  // zlib describes each function below it.
  if (/^\/\* zlib\.h /.test(text)) {
    const end = lines.findIndex((l, i) => i >= line && /;\s*$/.test(l));
    const to = lines.findIndex((l, i) => i > end && /\*\/\s*$/.test(l));
    return /^\/\*/.test(lines[end + 1] ?? "")
      ? lines
          .slice(end + 1, to + 1)
          .map((l) => l.replace(/^\s*\/\*|\*\/\s*$/g, "").trim())
          .join("\n")
      : "";
  }
  const own = new RegExp(`\\b${name}\\s*\\(`);
  for (let i = line - 1; i > line - 90 && i > 0; i--) {
    if (!own.test(lines[i]) || /^\s*[*/]|\breturn\b|;.*\b${name}\b/.test(lines[i])) continue;
    let end = i - 1;
    while (end > i - 6 && !/\*\/\s*$/.test(lines[end])) end--;
    if (!/\*\/\s*$/.test(lines[end] ?? "")) continue;
    let from = end;
    while (from > 0 && !/^\s*\/\*\*/.test(lines[from])) from--;
    return lines
      .slice(from, end + 1)
      .map((l) => l.replace(/^\s*\/?\*+\/? ?|\s*\*\/\s*$/g, ""))
      .join("\n");
  }
  return "";
}

/** Types as one writes them, without what only compilers read. */
const clean = (s: string) =>
  natural(plainly(s))
    .replace(/\bsize_type\b/g, "size_t")
    .replace(/\b__(\w+_t)\b/g, "$1")
    .replace(/\bbasic_(\w+)<CharT(?:, Traits)?(?:, Alloc)?>/g, "$1")
    .replace(/\s*\b_(?:Nonnull|Nullable|Null_unspecified)\b\s*/g, " ")
    .replace(/\s*\b(?:__restrict(?:__)?|restrict|__extension__)\b\s*/g, " ")
    .replace(/([*&])\s+(?=[\w,)])/g, "$1")
    .replace(/ {2,}/g, " ");
const basic = /^(char|int|long|short|unsigned|signed|float|double|complex|void|bool|const|struct|union|enum)$/;
/** One of the things that a function takes: "void *__restrict dest" is "dest", and a "void *". */
const parameter = (what: string) => {
  const all = clean(what.replace(/, \.\.\.$/, "")).trim();
  const name = /\(\*\s*(\w+)\)/.exec(all)?.[1] ?? /[\s*&](\w+)(?:\[\w*\])*$/.exec(all)?.[1];
  return !name || basic.test(name)
    ? { all, type: all }
    : { all, name, type: all.replace(new RegExp(`\\b${name}\\b(?!.*\\b${name}\\b)`), "").trim() };
};
/** Into a call go the names of what it takes, to be written over. */
export const placeholders = (snippet: string) =>
  snippet.replace(/\$\{(\d+):((?:[^{}\\]|\\.)*)\}/g, (_, n, what: string) => {
    const { all, name } = parameter(what);
    return `\${${n}:${name ?? all}}`;
  });
/** "const char *format, ..." is one place to fill in. */
const taken = (list: string) => list.split(/,(?! *\.\.\.)(?![^(]*\))/).map((x) => x.trim());

/** A function as its header has it. `from`: the header, of those that a library brings. */
type Declared = Map<string, { gives: string; takes: string[]; from?: string }>;
/**
 * clang knows the functions of C by heart. Until `printf` is written out it offers its own idea of it, which has no names for what
 * it takes. The headers have them, and the compiler writes them out, also of those that a macro declares.
 */
export async function declarations(p: Place): Promise<Declared> {
  const gcc = which("gcc") || which("clang");
  const files: string[] = gcc ? p.memo.readers : [];
  const args = ["-E", "-P", "-D_GNU_SOURCE"];
  const texts = await Promise.all(files.map((f) => p.tools.run(gcc!, [...args, f], { ms: 10_000 }).catch(() => "")));
  const all: Declared = new Map();
  for (const [i, text] of texts.entries()) {
    const from = i ? /<(.+)>/.exec(readFileSync(files[i], "utf8"))?.[1] : undefined;
    for (const one of text.replace(/__attribute__ *\(\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)\)/g, "").split(/[;{}]/)) {
      const m = /^\s*(?!return\b|else\b|typedef\b)((?:\w+[\s*]+)+?)(\w+)\s*\(((?:[^()]|\([^()]*\))+)\)/.exec(one);
      if (!m || all.has(m[2])) continue;
      const list = m[3]
        .replace(/\s+/g, " ")
        .replace(/\b__(?=\w+(?:\[\w*\]|\))*(?:,|$))/g, "")
        .trim();
      const gives = clean(m[1].replace(/\s+/g, " ").replace(/\b(extern|static|inline|__inline(__)?|_Noreturn) /g, ""));
      all.set(m[2], { gives: gives.trim(), takes: list === "void" ? [] : taken(list), from });
    }
  }
  return all;
}
const holes = (takes: string[]) => `(${takes.map((x, n) => `\${${n + 1}:${x}}`).join(", ")})`;
/** With the names, where the types are the same: a program may have a function of its own that is called like one of these.
 *  `called`: the call stands there already. */
function written(item: any, all: Declared, called: boolean) {
  const name = String(item.label).trim();
  const detail: string = item.labelDetails?.detail ?? "";
  const whole = all.get(name.replace(/^std::/, ""));
  const known = whole?.takes;
  // C++ has the functions of C in std:: as well, by `using`, which does not say what they are.
  if (item.kind === 18 && whole && !whole.from && item.textEdit)
    return {
      ...item,
      kind: 3,
      detail: whole.gives,
      labelDetails: { ...item.labelDetails, detail: `(${whole.takes.join(", ")})` },
      insertTextFormat: 2,
      textEdit: { ...item.textEdit, newText: item.textEdit.newText + (called ? "" : holes(whole.takes)) },
    };
  if (item.kind !== 3 || !/^\(.+\)$/.test(detail) || !known) return item;
  const own = taken(detail.slice(1, -1)).map(parameter);
  const now = known.map(parameter);
  const type = (x: { type: string }) =>
    x.type
      .replace(/\bwchar_t\b/g, "int")
      .replace(/\b(long|short) int\b/g, "$1")
      .replace(/\s/g, "");
  if (own.every((x) => x.name) || own.map(type).join() !== now.map(type).join()) return item;
  const text: string = item.textEdit?.newText ?? "";
  return {
    ...item,
    labelDetails: { ...item.labelDetails, detail: `(${known.join(", ")})` },
    ...(text.startsWith(name + "(${") ? { textEdit: { ...item.textEdit, newText: name + holes(known) } } : {}),
  };
}

/** Of the functions of the headers, those first that one meets first: `printf` before `pause`. What else is offered keeps its place. */
function familiar(items: any[], known: Declared) {
  const theirs = items.filter((i) => i.kind === 3 && known.has(i.label));
  const places = theirs.map((i) => i.sortText).sort();
  const key = (i: any) => i.sortText[0] + (homeOf(i.label) ? "0" : "1") + i.sortText;
  const order = theirs.map((i) => ({ i, key: key(i) })).sort((a, b) => (a.key < b.key ? -1 : 1));
  order.forEach(({ i }, n) => (i.sortText = places[n]));
  return items;
}

/** What a library keeps to itself, or has for those who mix its versions: `fmt::detail`, `fmt::v10`. */
const aside = /^(_.*|v\d+|details?|impl|internal|priv|private_\w*)$/;
/** `sqrt` for five more kinds of numbers: `sqrtf32x`, `sqrtf128`. */
const rare = /\wf(32x?|64x?|128)$/;
/** <math.h> is in C++ also <cmath>, and the other way round. */
const twin = (h: string) =>
  inherited.test(h)
    ? h.slice(1) + ".h"
    : h.endsWith(".h") && inherited.test("c" + h.slice(0, -2))
      ? "c" + h.slice(0, -2)
      : h;
/** `typed`: the letters of it that stand there already. `before`: what stands before them. */
function offer(item: any, plain: boolean, typed: string, before: string, all: string[], known: Declared): any[] {
  const name = String(item.label).trim();
  const got = new Set([...brought(all)].flatMap((h) => [h, twin(h)]));
  // Whoever has typed out "else" goes on in the next line. This would leave a semicolon there.
  if (/^\s*else\s*\$0;$/.test(item.textEdit?.newText ?? "")) return [];
  if (plain ? name.includes("::") : name.startsWith("std::pmr::")) return [];
  let edits = item.additionalTextEdits?.map((e: any) => {
    const h = /^#include <([^>]+)>\n$/.exec(e.newText)?.[1];
    return h ? { ...e, newText: `#include <${proper(h, plain)}>\n` } : e;
  });
  // It counts only the very file that has the name.
  if (edits?.some((e: any) => got.has(/^#include <([^>]+)>/.exec(e.newText)?.[1] ?? ""))) edits = undefined;
  // Of some libraries it knows the names and not the header.
  const from = !edits && /^\w+$/.test(name) && libraryWith(name);
  if (from && !got.has(from)) edits = missing(`Use of undeclared identifier '${name}'`, all)?.fix.edits;
  // Of others the compiler knows it. A function of the program's own may have the same name, and takes something else.
  const theirs = !edits && !from && item.kind === 3 ? known.get(name) : undefined;
  const close = (s: string) => clean(s).replace(/\s/g, "");
  if (theirs?.from && close(item.labelDetails?.detail ?? "") === close(`(${theirs.takes.join(", ")})`)) {
    const lib = libraryOf(theirs.from);
    if (![...got].some((h) => lib?.own.test(h))) edits = brings(all, theirs.from);
  }
  const kin = !edits && familyOf(name);
  // One of the program's own headers may have it already, and this one has everything.
  if (kin && !all.some((l) => included(l)?.own) && !got.has("bits/stdc++.h")) {
    if (!got.has(kin)) edits = brings(all, plain ? kin : twin(kin));
  }
  const bring = /^#include <([^>]+)>/.exec(edits?.[0]?.newText ?? "")?.[1];
  // Parts of the library's insides, and in C what only C++ has.
  if (bring && (inner.test(bring) || (plain && inCpp[bring]))) return [];
  // Of all that would have to be included first, what begins like this, and of libraries only what is nearly written out.
  if (bring && typed) {
    const word = String(item.filterText ?? name).toLowerCase();
    const starts = word.startsWith(typed);
    if (libraryOf(bring) ? !starts || typed.length < 4 : !starts && !word.includes("_" + typed)) return [];
  }
  // Behind std:: first what one meets first.
  const met = /\bstd::$/.test(before) && name.toLowerCase().startsWith(typed) && headerOf.get(name);
  const first = met && " " + (typed ? rank(met) : "");
  // What is there comes before what has yet to be included.
  const away = !bring ? "0" : often[plain ? "c" : "cpp"].includes(bring) ? "1" : "2";
  const order = rare.test(name) || (aside.test(name) && !typed.startsWith(name[0])) ? "3" : away;
  const detail = item.labelDetails?.detail;
  // In C the name of a structure stands behind that word.
  const word = plain && [7, 22].includes(item.kind) && !/\b(struct|union)\s+$/.test(before) ? "struct " : "";
  const text = item.textEdit?.newText;
  const call = item.insertTextFormat === 2 && /\w[>]?\((?=\$|\))/.test(text ?? "");
  return [
    {
      ...item,
      sortText: (first || order) + (item.sortText ?? name),
      additionalTextEdits: edits,
      ...(item.detail ? { detail: clean(item.detail).trim() } : {}),
      ...(item.documentation?.value
        ? {
            documentation: {
              ...item.documentation,
              value: plainDoc(item.documentation.value, detail)
                .replace(/^From `<(.+)>`/, (_: string, h: string) => `From \`<${proper(h, plain)}>\``)
                // Of the six ways of `std::sqrt` only the one for complex numbers is described.
                .replace(/\bReturn complex (?=[a-z])/, detail === "(…)" ? "Return the " : "$&"),
            },
          }
        : {}),
      ...(detail ? { labelDetails: { ...item.labelDetails, detail: clean(detail) } } : {}),
      ...(word ? { label: word + name } : {}),
      ...(call || word ? { textEdit: { ...item.textEdit, newText: word + placeholders(text) } } : {}),
    },
  ];
}

/** While a call is written: what it takes, without what only compilers read, and the words about it. */
function calls(r: any) {
  for (const s of r?.signatures ?? []) {
    const label: string = s.label;
    let done = 0;
    let now = "";
    for (const x of s.parameters ?? []) {
      const [a, b] = Array.isArray(x.label) ? x.label : [label.indexOf(x.label, done), label.indexOf(x.label, done) + x.label.length]; // prettier-ignore
      if (a < done) continue;
      now += clean(label.slice(done, a)).replace(/^ (?=\()/, "");
      const own = clean(label.slice(a, b)).trim();
      x.label = Array.isArray(x.label) ? [now.length, now.length + own.length] : own;
      now += own;
      done = b;
    }
    s.label = now + clean(label.slice(done));
    const words = s.documentation?.value ?? s.documentation;
    if (words) s.documentation = { kind: "markdown", value: plainDoc(words, label) };
  }
  // A list in braces is what one means least often.
  r?.signatures?.sort((a: any, b: any) => +/\(initializer_list/.test(a.label) - +/\(initializer_list/.test(b.label));
  // Of two that take the same, only one is described.
  for (const s of r?.signatures ?? [])
    s.documentation ??= r.signatures.find(
      (o: any) => o.documentation && o.parameters?.length === s.parameters?.length,
    )?.documentation;
  return r;
}

/** Before each name the server writes in brackets where it has it from. B is all that it has ever read: nothing of that is at hand. */
const origin = ({ label, ...i }: any) => ({ ...i, label: label.replace(/^\s*\[\w+\]/, ""), far: /^\s*\[[BM]+\]/.test(label) }); // prettier-ignore
/** Ordinary words that mean one thing in these languages, where nobody has made another. */
const sure = {
  c: new Set("abs exit free exp log time assert abort".split(" ")),
  cpp: new Set("abs exit free exp log vector string array list queue stack map set pair sort max min swap".split(" ")),
};
/** Whose a name is that the file does not have. */
function whose({ label, far, additionalTextEdits: edits }: any, plain: boolean): Whose | undefined {
  const [, sign] = /^#include ([<"])/.exec(edits?.[0]?.newText ?? "") ?? [];
  if (!sign) return far || rare.test(label) ? "any" : undefined;
  const name = label.replace(/^std::/, "");
  const whose = foreign(name.split("::").at(-1), plain ? sure.c : sure.cpp);
  return whose === "maybe" && (sign === '"' || homeOf(name) || headerOf.has(name)) ? "known" : whose;
}

/** Headers in the order in which one meets them. */
const rank = (h: string) => String(often.cpp.indexOf(h) >>> 0).padStart(10, "0");
/** Behind std:: stand thousands of names, and the server sends some hundred of them. These are the ones that one meets first. */
function everyday(lines: string[], at: { line: number; character: number }, there: any[]) {
  const has = new Set(there.map((i) => i.label));
  const got = brought(lines);
  return [...headerOf]
    .filter(([name]) => !has.has(name))
    .map(([name, header]) => ({
      label: name,
      kind: /^(algorithm|cmath|numeric|print)$/.test(header) || /^(make|to|sto|get)/.test(name) ? 3 : 7,
      sortText: " " + rank(header) + name,
      labelDetails: { description: `<${header}>` },
      documentation: { kind: "markdown", value: `From \`<${header}>\`: ${inCpp[header]}.` },
      textEdit: { range: { start: at, end: at }, newText: name },
      additionalTextEdits: got.has(header) ? undefined : brings(lines, header),
    }));
}

export const around: Record<string, (x: Around) => Promise<Message>> = {
  async "textDocument/completion"({ place: p, session, path, text, params, ask }) {
    const { line, character } = params.position;
    const all = text.split("\n")[line] ?? "";
    const m = /^(\s*#\s*include\s*)([<"])([^>"]*)$/.exec(all.slice(0, character));
    const inside = /(\.|->|::)\w*$/.exec(all.slice(0, character))?.[1];
    if (inside) await whenRead(p, path, text, () => session.text(path));
    let r = await ask();
    // What a namespace has it knows a moment after it has read the file.
    for (let i = 0; i < 20 && inside === "::" && !count(r) && session.text(path) === text; i++) {
      if (Date.now() - (p.memo.readAt?.get(path) ?? 0) > 8000) break;
      await new Promise((r) => setTimeout(r, 150));
      r = await ask();
    }
    const list: any[] = (Array.isArray(r.result) ? r.result : (r.result?.items ?? [])).map(origin);
    if (!m) {
      const plain = inPlainC(path, p);
      const typed = /\w*$/.exec(all.slice(0, character))![0];
      const before = all.slice(0, character - typed.length);
      const lines = text.split("\n");
      const met = new Set<string>();
      const known: Declared = await p.memo.declared;
      const called = /^\w*\(/.test(all.slice(character));
      const whole = new Set(list.filter((i) => i.kind === 3).map((i) => i.label.trim()));
      const offered = list
        .filter((i) => i.kind !== 18 || !whole.has(i.label.trim()))
        .flatMap((i) => offer(written(i, known, called), plain, typed.toLowerCase(), before, lines, known))
        // C has no two functions of one name: the other is a macro of the library's.
        .filter((i) => !plain || !/^\w+$/.test(i.label) || (!met.has(i.label) && met.add(i.label)));
      const items = familiar(offered, known).map(({ far, ...i }) => ({ ...i, whose: inside ? undefined : whose({ ...i, far }, plain) })); // prettier-ignore
      if (!typed && /\bstd::$/.test(before)) items.push(...everyday(lines, params.position, items));
      return { ...r, result: Array.isArray(r.result) ? items : r.result && { ...r.result, items } };
    }
    const [, before, sign, typed] = m;
    const end = sign === "<" ? ">" : '"';
    const rest = /^[^<>"#\s]*[>"]?/.exec(all.slice(character))![0].length;
    const range = {
      start: { line, character: before.length + 1 },
      end: { line, character: character + rest },
    };
    const theirs = list.map((i) => i.label.trim().replace(/[>"]$/, ""));
    const own =
      sign === '"'
        ? p
            .files()
            .filter((f) => f !== path && isHeader.test(f))
            .map((f) => relative(dirname(path), f))
        : [];
    const names = new Map(own.map((n) => [n, { order: " ", note: "" }]));
    // Its letters in their order: the rest would not be shown.
    const like = new RegExp([...typed].map((x) => x.replace(/[^\w]/, "\\$&")).join(".*"), "i");
    for (const [n, x] of headers(p, path, typed, theirs)) if (!names.has(n)) names.set(n, x);
    const items = [...names]
      .filter(([n]) => n.startsWith(typed.replace(/[^/]*$/, "")) && like.test(n))
      .map(([label, { order, note }], i) => {
        const folder = label.endsWith("/");
        const what = about(label);
        return {
          label,
          kind: folder ? 19 : 17,
          sortText: order + (order === "0" ? String(i).padStart(3, "0") : label),
          filterText: label,
          labelDetails: { description: note || (own.includes(label) ? "" : (what?.what ?? "")) },
          documentation: note && what && { kind: "markdown", value: `${what.what}.` },
          textEdit: { range, newText: label + (folder ? "" : end) },
          ...(folder ? { command: { command: "editor.action.triggerSuggest", title: "" } } : {}),
        };
      });
    return { result: { isIncomplete: true, items } };
  },

  async "textDocument/signatureHelp"({ ask }) {
    const r = await ask();
    return { ...r, result: calls(r.result) };
  },

  async "textDocument/hover"({ place: p, session, path, text, params, ask }) {
    const { line, character } = params.position;
    const at = included(text.split("\n")[line] ?? "");
    const what = at && character >= at.from - 1 && character <= at.to + 1 && about(at.name);
    const mine = at?.own && p.files().some((f) => f.endsWith("/" + at.name));
    if (!what || mine) {
      const r = await ask();
      const v: string = r.result?.contents?.value ?? "";
      // A macro that stands before a function of the same name, to check what it is given. The function is what one wants to see.
      const macro = /^### macro `(\w+)`[^]*```cpp\n#define \1\(/.exec(v)?.[1];
      if (macro) {
        const l = text.split("\n")[line];
        const open = l.indexOf(macro + "(", Math.max(character - macro.length, 0)) + macro.length + 1;
        const inside = { ...params, position: { line, character: open } };
        const said = open > macro.length && (await session.ask("textDocument/signatureHelp", inside)).result;
        const [, takes, gives] = new RegExp(`^${macro}(\\(.*\\)) -> (.+)$`).exec(said?.signatures?.[0]?.label) ?? [];
        if (gives)
          r.result.contents.value = v.replace(/```cpp\n[^]*$/, () => `\`\`\`cpp\n${gives} ${macro}${takes}\n\`\`\``);
        return r;
      }
      const name = /^### (?:instance-method|function|static-method|constructor) `(\w+)`/.exec(v)?.[1];
      if (!name || !(/\n```$/.test(cHover(r.result).contents.value) || /^provided by `<zlib\.h>`/m.test(v))) return r;
      const [d] = [(await session.ask("textDocument/definition", params)).result].flat().filter(Boolean);
      const uri: string = d?.targetUri ?? d?.uri ?? "";
      if (!uri.startsWith("file:") || uri.startsWith(`file://${p.dir}/`)) return r;
      const source = readFileSync(fileURLToPath(uri), "utf8");
      const said = sibling(source, (d.targetSelectionRange ?? d.range).start.line, name);
      const at = v.lastIndexOf("\n---\n```cpp\n");
      const facts = v.indexOf("\n---\n");
      if (said && at > 0)
        r.result.contents.value = v.slice(0, Math.max(facts, 0)) + "\n---\n" + said + "\n" + v.slice(at);
      return r;
    }
    return {
      result: {
        contents: {
          kind: "markdown",
          value: `\`\`\`cpp\n#include <${at.name}>\n\`\`\`\n\n${libraryOf(at.name) ? what.what : sentence(what.what)}.`,
        },
        range: { start: { line, character: at.from }, end: { line, character: at.to } },
      },
    };
  },
};

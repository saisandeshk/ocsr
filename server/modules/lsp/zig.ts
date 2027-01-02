// What an IDE knows of Zig's library beyond the language server: names that are not imported yet, what one meets first of the
// hundreds that a part of it has, and which name was meant.
import { readFileSync } from "node:fs";
import { basename, dirname, relative } from "node:path";
import { fileURLToPath } from "node:url";
import type { Whose } from "../../../shared/lsp.ts";
import type { Around, Place } from "./servers.ts";
import type { Message } from "./session.ts";
import { change, closest, type Fix } from "./slips.ts";

/** Where the names are that a program uses most, in the order in which one meets them. */
const often = [
  ...["std.debug.print", "std.debug.assert", "std.ArrayList", "std.AutoHashMap", "std.StringHashMap", "std.mem.eql"],
  ...["std.mem.Allocator", "std.heap.page_allocator", "std.heap.ArenaAllocator", "std.heap.DebugAllocator"],
  ...["std.fmt.bufPrint", "std.fmt.allocPrint", "std.fmt.parseInt", "std.fmt.parseFloat", "std.math.maxInt"],
  ...["std.math.minInt", "std.math.sqrt", "std.math.pi", "std.testing.expect", "std.testing.expectEqual"],
  ...["std.testing.expectEqualStrings", "std.testing.allocator", "std.mem.indexOf", "std.mem.splitScalar"],
  ...["std.mem.tokenizeScalar", "std.mem.startsWith", "std.mem.trim", "std.sort.block", "std.Io"],
];
const home = new Map(often.map((n) => [n.split(".").at(-1)!, n]));
/** Of a list, a map or an allocator these come first. */
const parts = [
  ...["items", "append", "appendSlice", "get", "put", "getPtr", "contains", "count", "pop", "insert", "remove"],
  ...["orderedRemove", "swapRemove", "iterator", "next", "alloc", "free", "create", "destroy", "allocator", "deinit"],
  ...["init", "empty"],
];
/** What one meets first behind a dot. The library may go by another name: `const mem = std.mem;`. */
function first(before: string, text: string): string[] {
  const [, head, rest = ""] = /(?<![\w.])(\w+)((?:\.\w+)*)\.\w*$/.exec(before) ?? [];
  if (!head) return parts;
  const alias = head === "std" ? head : new RegExp(`^\\s*(?:pub )?const ${head} = (std[\\w.]*);`, "m").exec(text)?.[1];
  if (!alias) return parts;
  const at = alias + rest + ".";
  return [...new Set(often.flatMap((n) => (n.startsWith(at) ? n.slice(at.length).split(".")[0] : [])))];
}
/** For those who count what each step costs. */
const rare = /Unmanaged$|Aligned|AssumeCapacity|Bounded|Fallible|WithRetAddr|Sentinel|^dump|^_/;

const imported = /^\s*(?:pub\s+)?const\s+std\s*=/m;
/** The change that brings the library, above everything but what is said of the file itself. */
function bring(text: string) {
  const lines = text.split("\n");
  const at = lines.findIndex((l) => !/^\s*\/\/!/.test(l));
  const start = { line: Math.max(at, 0), character: 0 };
  const gap = /^\s*(const\b.*@import|$)/.test(lines[start.line]) ? "\n" : "\n\n";
  return { range: { start, end: start }, newText: `const std = @import("std");${gap}` };
}

/* ── What is wrong ───────────────────────────────────────────────────────── */

const read = (uri: string) => {
  try {
    return readFileSync(fileURLToPath(uri), "utf8");
  } catch {
    return "";
  }
};
/** What a file offers to others. */
const names = (text: string) =>
  [...text.matchAll(/^\s*pub (?:inline |extern )?(?:fn|const|var) (\w+)/gm)].map((m) => m[1]);
/** ".../lib/std/heap/arena.zig" is std.heap.arena to a program. */
const called = (uri: string) => {
  const m = /\/lib\/std\/(.+)\.zig$/.exec(uri);
  return m ? (m[1] === "std" ? "std" : "std." + m[1].replaceAll("/", ".")) : basename(uri);
};
/** `list`: what the server says of a file, or the compiler of a program, with the path of the file that it is about. */
export function told(list: any[], p: Place, text = (path: string) => read("file://" + path)): any[] {
  return list.map((d) => {
    const { line, character } = d.range.start;
    const swap = (to: string, more = 0): Fix =>
      change(line, character + more, d.range.end.character + more, to, `Change to ${to}`);
    const note = d.relatedInformation?.[0]?.location;
    // Said of the file that is not there. Whoever wrote its name wants to know it there.
    const lost = /^unable to load "(.+)": FileNotFound$/.exec(d.message)?.[1];
    if (lost && note) {
      const path = fileURLToPath(note.uri);
      const files = p.files().flatMap((f) => (/\.zig$/.test(f) && f !== path ? [relative(dirname(path), f)] : []));
      const meant = closest(lost, files) || files.find((f) => basename(f) === basename(lost));
      const { start } = note.range;
      const range = { start, end: { ...start, character: start.character + lost.length + 2 } };
      const message = `There is no file ${lost} here.${meant ? ` Did you mean ${meant}?` : ""}`;
      const fixes = meant ? [change(start.line, start.character + 1, range.end.character - 1, meant, `Change to ${meant}`)] : []; // prettier-ignore
      return { ...d, path, range, message, fixes, relatedInformation: [] };
    }
    const module = /^no module named '(.+)' available within/.exec(d.message)?.[1];
    if (module) {
      const files = p.files().map((f) => relative(dirname(d.path), f));
      const meant = closest(module, ["std", "builtin"]) || files.find((f) => f === module + ".zig");
      const range = { ...d.range, end: { line, character: character + module.length + 2 } };
      const message = meant
        ? `There is no module ${module}. Did you mean ${meant}?`
        : `There is no module ${module} here. A project names the packages it takes in its build.zig.`;
      const fixes = meant ? [change(line, character + 1, character + 1 + module.length, meant, `Change to ${meant}`)] : []; // prettier-ignore
      return { ...d, range, message, fixes };
    }
    const unknown = /^use of undeclared identifier '(\w+)'/.exec(d.message)?.[1];
    if (unknown === "std") {
      const edit = bring(text(d.path));
      const title = 'Add const std = @import("std")';
      return { ...d, message: `'std' needs 'const std = @import("std");'`, fixes: [{ title, edits: [edit] }] };
    }
    if (unknown && home.has(unknown)) {
      const full = home.get(unknown)!;
      return { ...d, message: `There is no ${unknown} here. Did you mean ${full}?`, fixes: [swap(full)] };
    }
    const [, part, member] =
      /^(?:root source file )?\w+ '(.+)' has no member named '(\w+)'$/.exec(
        d.message.replace(/^no field or member function named ('\w+') in ('.+')$/, "struct $2 has no member named $1"),
      ) ?? [];
    if (!member || !note) return d;
    const whose = /^\w+$/.test(part) ? called(note.uri) : part.replace(/^array_list\.Aligned\((\w+),null\)$/, "std.ArrayList($1)"); // prettier-ignore
    const meant = closest(member, names(read(note.uri)));
    // The place is that of the dot, or of the name behind it.
    const more = text(d.path).split("\n")[line]?.[character] === "." ? 1 : 0;
    return {
      ...d,
      message: `${whose} has no ${member}.${meant ? ` Did you mean ${meant}?` : ""}`,
      fixes: meant
        ? [change(line, character + more, character + more + member.length, meant, `Change to ${meant}`)]
        : [],
      relatedInformation: [],
    };
  });
}

/* ── What the server offers ──────────────────────────────────────────────── */

/** Comments begin with the space that stands behind their slashes. */
const flush = (s: string) => s.replace(/^ (?=\S)/gm, "");
const words = (x: any) => {
  if (typeof x?.documentation === "string") x.documentation = flush(x.documentation);
  else if (x?.documentation?.value) x.documentation.value = flush(x.documentation.value);
  return x;
};
/** What a call has to be given, by its name alone. Its type stands in the box above the call, and is no Zig where a value stands. */
export const named = (snippet: string) =>
  snippet.replace(/\$\{(\d+):(?:(?:comptime|noalias) )?(\w+): (?:[^\\}]|\\.)*\}/g, "${$1:$2}");

export const around: Record<string, (x: Around) => Promise<Message>> = {
  async "textDocument/completion"({ path, text, params, ask }) {
    const { line, character } = params.position;
    const before = (text.split("\n")[line] ?? "").slice(0, character);
    const r = await ask();
    let items: any[] = Array.isArray(r.result) ? r.result : (r.result?.items ?? []);
    for (const i of items)
      if (i.textEdit) i.textEdit.newText = named(i.textEdit.newText);
      else if (i.insertText) i.insertText = named(i.insertText);
    const typed = /\w*$/.exec(before)![0];
    if (/@import\("[^"]*$/.test(before)) {
      const what: Record<string, string> = { std: "Zig's own library", builtin: "the machine it is built for" };
      items = items
        .filter((i) => !/^\./.test(i.label) && i.label !== basename(path))
        .map((i) => ({ ...i, ...(what[i.label] ? { labelDetails: { description: what[i.label] } } : {}) }));
    } else if (/\.\w*$/.test(before)) {
      const known = first(before, text);
      const rank = (n: string) => (known.includes(n) ? String(known.indexOf(n)).padStart(3, "0") : rare.test(n) ? "9" : "5"); // prettier-ignore
      items = items.map((i) => ({ ...words(i), sortText: rank(i.label) + (i.sortText ?? i.label) }));
    } else if (typed && !/[@"]\w*$/.test(before)) {
      // Names of the library, whole, with the line that brings it.
      const there = new Set(items.map((i) => i.label));
      const range = { start: { line, character: character - typed.length }, end: params.position };
      const additionalTextEdits = imported.test(text) ? undefined : [bring(text)];
      // The server's own snippets take it for granted.
      items = items.map((i) => (/\bstd\./.test(i.textEdit?.newText ?? i.insertText ?? "") ? { ...i, additionalTextEdits } : i)); // prettier-ignore
      const add = (label: string, full: string, note: string, whose?: Whose) => {
        if (!there.has(label) && label.toLowerCase().startsWith(typed.toLowerCase()))
          items.push({ label, kind: 9, filterText: label, sortText: "3" + label, labelDetails: { description: note }, textEdit: { range, newText: full }, additionalTextEdits, whose }); // prettier-ignore
      };
      if (!imported.test(text)) add("std", "std", '@import("std")', "known");
      if (typed.length > 2) for (const [name, full] of home) add(name, full, full);
    }
    return { ...r, result: Array.isArray(r.result) ? items : { ...r.result, items } };
  },

  async "textDocument/signatureHelp"({ ask }) {
    const r = await ask();
    r.result?.signatures?.forEach(words);
    return r;
  },

  // First the declaration, then the same once more as a type, then links to what stands in it, where F12 goes as well.
  async "textDocument/hover"({ ask }) {
    const r = await ask();
    const v = r.result?.contents?.value;
    const m = v && /^(```zig\n[^]*?\n```)\n```zig\n\(([^]*?)\)\n```([^]*)$/.exec(v);
    if (!m) return r;
    const plain = /^type$/.test(m[2]) || /^```zig\n(?:(?:pub|inline|extern|export) )*fn /.test(m[1]);
    const said = flush(m[3].replace(/^Go to \[.*\n?/m, "")).trim();
    r.result.contents.value = [m[1], plain ? "" : `Type \`${m[2]}\``, said].filter(Boolean).join("\n\n");
    return r;
  },
};

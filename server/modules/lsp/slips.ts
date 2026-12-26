// The slips one makes in a hurry, or in a language that is new. A server says what it did not expect, often three times over;
// here it is said once, as what was meant, and with the change that puts it right.

import { unended } from "./clang.ts";
import { classic, missing, silent, wanted } from "./classics.ts";

type Spot = { line: number; character: number };
export type Range = { start: Spot; end: Spot };
/** `unsure`: one of several ways, or a guess. `command`: what is done beside the text, by the window. */
export type Fix = {
  title: string;
  edits: { range: Range; newText: string }[];
  unsure?: boolean;
  command?: { command: string; arguments: unknown[] };
};
/** `fixes`: changes that the desk offers itself, before those of the server. `said`: the server's own words. */
type Said = {
  code?: any;
  severity?: number;
  message: string;
  range: Range;
  said?: string;
  fixes?: Fix[];
  /** Where it is shown, when that is not where the server found it. */
  at?: Range;
  relatedInformation?: { message: string }[];
  /** It says nothing that another does not say better. */ gone?: boolean;
};
export const change = (line: number, from: number, to: number, newText: string, title: string): Fix => ({
  title,
  edits: [{ range: { start: { line, character: from }, end: { line, character: to } }, newText }],
});
const say = <T extends Said>(d: T, message: string, fix?: Fix): T => ({
  ...d,
  said: d.said ?? d.message,
  message,
  fixes: fix ? [fix] : d.fixes,
  // What was noted belongs to the words it came with.
  relatedInformation: message === d.message ? d.relatedInformation : undefined,
});
/** The changes that complaints bring along, as the editor takes them. */
export const offers = (asked: { textDocument: { uri: string }; context: { diagnostics: Said[] } }) =>
  asked.context.diagnostics.flatMap((d) =>
    (d.fixes ?? []).map((f) => ({
      title: f.title,
      kind: "quickfix",
      isPreferred: !f.unsure,
      diagnostics: [d],
      edit: f.edits.length ? { changes: { [asked.textDocument.uri]: f.edits } } : undefined,
      command: f.command && { title: f.title, ...f.command },
    })),
  );

/** How many letters are wrong, missing, too many or in each other's place. */
export function apart(a: string, b: string) {
  const rows = [Array.from({ length: b.length + 1 }, (_, i) => i)];
  for (let i = 1; i <= a.length; i++) {
    rows[i] = [i];
    for (let j = 1; j <= b.length; j++) {
      const same = a[i - 1] === b[j - 1];
      rows[i][j] = Math.min(rows[i - 1][j] + 1, rows[i][j - 1] + 1, rows[i - 1][j - 1] + (same ? 0 : 1));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1])
        rows[i][j] = Math.min(rows[i][j], rows[i - 2][j - 2] + 1);
    }
  }
  return rows[a.length][b.length];
}
/** The name that was probably meant. */
export function closest(name: string, names: Iterable<string>) {
  let best = "";
  let least = name.length < 3 ? 0 : name.length < 6 ? 1 : 2;
  for (const n of names) {
    if (n === name || Math.abs(n.length - name.length) > least) continue;
    const k = n.toLowerCase() === name.toLowerCase() ? 0 : apart(name, n);
    if (k < least || (k === least && !best)) [best, least] = [n, k];
  }
  return best;
}

/* ── Python ──────────────────────────────────────────────────────────────── */

const builtins =
  "abs all any bin bool bytes callable chr dict dir divmod enumerate eval filter float format frozenset getattr hasattr hash hex id input int isinstance iter len list map max min next object oct open ord pow print property range repr reversed round set setattr slice sorted staticmethod str sum super tuple type zip True False None Exception ValueError TypeError KeyError IndexError self".split(
    " ",
  );
const reserved =
  "and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield".split(
    " ",
  );
const taken = new RegExp(`^\\s*(${reserved.join("|")})\\s*=(?!=)`);
const others: Record<string, string> = {
  true: "True",
  false: "False",
  null: "None",
  NULL: "None",
  nil: "None",
  this: "self",
};
const packages: Record<string, string> = {
  np: "numpy as np",
  plt: "matplotlib.pyplot as plt",
  pd: "pandas as pd",
  sns: "seaborn as sns",
};
/** What only follows from an earlier mistake: the parser has lost its place. */
const lost = /^(Statements must be separated|Expected expression$|Unexpected indentation|Unindent not expected)/;

/** What was meant by a line that Python cannot read. */
function meant(d: Said, line: string): Said {
  const { line: n, character: p } = d.range.start;
  const end = line.replace(/\s*(#[^"']*)?$/, "").length;
  let m = taken.exec(line);
  if (m) return say(d, `"${m[1]}" is a word of Python itself and cannot be a name.`);
  if ((m = /^(\s*)else\s+if\b/.exec(line)))
    return say(d, 'Python writes "elif".', change(n, m[1].length, m[0].length, "elif", "Change to elif"));
  if ((m = /^(\s*)switch\b(?=.*:\s*$)/.exec(line)))
    return say(d, 'Python writes "match".', change(n, m[1].length, m[0].length, "match", "Change to match"));
  if ((m = /^(\s*)for\s*\(\s*(?:int\s+)?(\w+)\s*=\s*([\w.]+)\s*;\s*\w+\s*<\s*(.+?)\s*;.*\)\s*[:{]?\s*$/.exec(line))) {
    const loop = `for ${m[2]} in range(${m[3] === "0" ? "" : m[3] + ", "}${m[4]}):`;
    return say(d, `Python counts like this: ${loop}`, change(n, m[1].length, line.length, loop, `Change to ${loop}`));
  }
  if (d.message === 'Expected ":"') {
    if (line[p] === "=" && line[p + 1] !== "=")
      return say(
        d,
        'To compare, write "==". One "=" gives a name its value.',
        change(n, p, p + 1, "==", "Change to =="),
      );
    if (line[p] === "{")
      return say(
        d,
        'A block begins with ":" and is indented. Python has no braces for it.',
        change(n, line.slice(0, p).trimEnd().length, p + 1, ":", "Change { to :"),
      );
    if (p >= end) return say(d, d.message, change(n, end, end, ":", "Add :"));
  }
  const two = line.slice(p - 1, p + 1);
  if (two === "&&" || two === "||") {
    const word = two === "&&" ? "and" : "or";
    const from = line.slice(0, p - 1).trimEnd().length;
    const to = p + 1 + /^\s*/.exec(line.slice(p + 1))![0].length;
    return say(d, `Python writes "${word}".`, change(n, from, to, ` ${word} `, `Change to ${word}`));
  }
  if (line[p] === "!" && line[p + 1] !== "=")
    return say(d, 'Python writes "not".', change(n, p, p + 1, "not ", "Change to not"));
  if ((m = /^(\s*)([\w.[\]]+)(\+\+|--)\s*;?\s*$/.exec(line))) {
    const step = `${m[2]} ${m[3][0]}= 1`;
    return say(
      d,
      `Python has no "${m[3]}": write ${step}`,
      change(n, m[1].length, line.length, step, `Change to ${step}`),
    );
  }
  if ((m = /^(\s*)print\s+([^\s(=].*?)\s*$/.exec(line)))
    return say(
      d,
      "print is a function: what it prints stands in brackets.",
      change(n, m[1].length, line.length, `print(${m[2]})`, "Add the brackets"),
    );
  return d;
}

/** Whether the function whose head is on this line has nothing in it yet but `pass`, `...` or a promise. That it returns nothing is
 *  what an exercise begins with, and nobody needs to be told. */
export function unwritten(text: string, line: number): boolean {
  const lines = text.split("\n");
  const indent = (l: string) => l.search(/\S/);
  let i = line;
  while (i >= 0 && !/^\s*(?:async\s+)?def\b/.test(lines[i])) i--;
  if (i < 0) return false;
  const head = indent(lines[i]);
  i = line;
  while (i < lines.length && !/:\s*(?:#.*)?$/.test(lines[i])) i++;
  const body: string[] = [];
  for (i++; i < lines.length && (!lines[i].trim() || indent(lines[i]) > head); i++) body.push(lines[i]);
  const said = body
    .join("\n")
    .replace(/^\s*[rRuU]?("""|''')[^]*?\1/, "")
    .replace(/^\s*(?:"[^"\n]*"|'[^'\n]*')\s*$/m, "")
    .split("\n")
    .map((l) => l.replace(/^\s*#.*$/, "").trim())
    .filter(Boolean);
  return said.length === 1 && /^(?:pass|\.\.\.|raise NotImplementedError\b.*)$/.test(said[0]);
}

/**
 * One complaint for a line that cannot be read, and none for what follows from it. Python itself stops at the first; here
 * mistakes in other places are told as well.
 */
export function python<T extends Said>(list: T[], text: string): T[] {
  const all = text.split("\n");
  const at = (d: Said) => d.range.start.line;
  const grammar = list
    .filter((d) => !d.code && (d.severity ?? 1) === 1)
    .sort((a, b) => at(a) - at(b) || a.range.start.character - b.range.start.character);
  const broken = new Set(grammar.map(at));
  /** The line of code before this one. */
  const before = (n: number) => all.slice(0, n).findLastIndex((l) => l.trim() && !/^\s*#/.test(l));
  /** The complaint that is kept for a line, and how it is said. */
  const first = new Map<number, { of: Said; as: Said }>();
  for (const d of grammar) {
    const n = at(d);
    const old = first.get(n);
    const open = old && / was not closed$/.test(old.of.message);
    if (old && (open || lost.test(old.of.message)) && /^String literal is unterminated/.test(d.message))
      first.set(n, { of: d, as: d });
    else if (open && /^Statements must be separated/.test(d.message)) {
      const end = all[n].slice(0, d.range.start.character).trimEnd().length;
      const as = say(d, 'A "," is missing here, or an operator.', change(n, end, end, ",", "Add a comma"));
      first.set(n, { of: d, as });
    } else if (!old && !(first.size && (!all[n]?.trim() || (lost.test(d.message) && broken.has(before(n))))))
      first.set(n, { of: d, as: d });
  }
  const names = new Set([
    ...builtins,
    ...(text.replace(/#.*|(["'])(?:\\.|(?!\1).)*\1/g, "").match(/(?<!\.)\b[A-Za-z_]\w*/g) ?? []),
  ]);
  const unknown = (d: Said) =>
    d.code === "reportUndefinedVariable" ? /^"(\w+)" is not defined/.exec(d.message)?.[1] : undefined;
  for (const n of [...reserved, ...list.map(unknown)]) names.delete(n!);
  const top =
    all.findLastIndex((l) => /^(import|from)\s/.test(l)) + 1 || all.findIndex((l) => l.trim() && l[0] !== "#");
  return list.flatMap((d): T[] => {
    const n = at(d);
    if (broken.has(n)) {
      // What else is said of such a line is about something that is not there.
      const kept = first.get(n);
      return kept?.of === d ? [meant(kept.as, all[n]) as T] : d.severity === 4 ? [d] : [];
    }
    if (/^Expression cannot be assignment target/.test(d.message))
      return [
        {
          ...say(d, 'Only a name, or a place in something, can be given a value. To compare, write "==".'),
          severity: 1,
        },
      ];
    const name = unknown(d);
    if (!name) return [d];
    const as = (word: string, more: string) => [
      say(
        d,
        `${d.message}. ${more}`,
        change(n, d.range.start.character, d.range.end.character, word, `Change to ${word}`),
      ),
    ];
    if (others[name]) return as(others[name], `Python writes ${others[name]}.`);
    if (packages[name])
      return [say(d, d.message, change(top, 0, 0, `import ${packages[name]}\n`, `import ${packages[name]}`))];
    const near = closest(name, names);
    return near ? as(near, `Did you mean ${near}?`) : [d];
  });
}

/* ── C and C++ ───────────────────────────────────────────────────────────── */

/** Where the names of the C++ library that one meets first are declared. */
export const headerOf = new Map(
  Object.entries({
    algorithm:
      "all_of any_of binary_search clamp copy count count_if equal fill find find_if for_each lower_bound max max_element min min_element none_of remove remove_if replace reverse rotate shuffle sort stable_sort transform unique upper_bound",
    array: "array",
    atomic: "atomic",
    bitset: "bitset",
    chrono: "chrono",
    cmath: "ceil cos exp fabs floor fmod hypot log log10 log2 pow round sin sqrt tan trunc",
    condition_variable: "condition_variable",
    cstdint: "int8_t int16_t int32_t int64_t uint8_t uint16_t uint32_t uint64_t",
    deque: "deque",
    filesystem: "filesystem",
    format: "format",
    fstream: "fstream ifstream ofstream",
    functional: "bind function greater hash",
    future: "async future promise",
    iomanip: "setfill setprecision setw",
    iostream: "cerr cin clog cout endl",
    limits: "numeric_limits",
    list: "list",
    map: "map multimap",
    memory: "make_shared make_unique shared_ptr unique_ptr weak_ptr",
    mutex: "lock_guard mutex scoped_lock unique_lock",
    numeric: "accumulate gcd iota lcm",
    optional: "nullopt optional",
    print: "print println",
    queue: "priority_queue queue",
    random: "mt19937 random_device uniform_int_distribution uniform_real_distribution",
    set: "multiset set",
    span: "span",
    sstream: "istringstream ostringstream stringstream",
    stack: "stack",
    stdexcept: "invalid_argument logic_error out_of_range runtime_error",
    string: "getline stod stoi string to_string",
    string_view: "string_view",
    thread: "thread this_thread",
    tuple: "make_tuple tie tuple",
    unordered_map: "unordered_map",
    unordered_set: "unordered_set",
    utility: "exchange forward make_pair move pair swap",
    variant: "holds_alternative variant visit",
    vector: "vector",
  }).flatMap(([header, names]) => names.split(" ").map((n) => [n, header] as const)),
);
const words = "break char const double else float for return static struct switch void while".split(" ");
const nameless =
  /^(No (member|type|template) named|Too few template arguments|Use of undeclared identifier|Unknown type name|Implicit instantiation of undefined|Variable has incomplete type)/;

export function c<T extends Said>(list: T[], text: string, path: string): T[] {
  return [...meantInC(list, text, path), ...(silent(text.split("\n")) as unknown as T[])];
}
function meantInC<T extends Said>(list: T[], text: string, path: string): T[] {
  const all = text.split("\n");
  /** What only follows from a slip: on its line, or where a name is used that it should have declared. */
  const follows: { line: number; what: RegExp; by: T }[] = [];
  const lineOf = (d: T) => (d.at ?? unended(d, text) ?? d.range).start.line;
  const meant = list.flatMap((d): T[] => {
    if (/fall.?through/i.test(d.message) && wanted(d.range, all)) return [];
    const m = classic(d.message, d.range, all);
    if (!m) return [d];
    const better = say(d, m.message, m.fix);
    if (m.follows) follows.push({ line: m.declares ? -1 : lineOf(d), what: m.follows, by: better });
    return [better];
  });
  for (const f of follows)
    for (const d of meant)
      if (d !== f.by && !f.by.gone && [-1, lineOf(d)].includes(f.line) && f.what.test(d.said ?? d.message)) {
        // It is as grave as the gravest of what it stands for.
        f.by.severity = Math.min(f.by.severity ?? 1, d.severity ?? 1);
        d.gone = true;
      }
  list = meant.filter((d) => !d.gone);
  const plus = !/\.[ch]$/.test(path);
  const using = /^\s*using\s+namespace\s+std\b/m.test(text);
  const letters = (s: string) => [...s].sort().join("");
  const told = new Set<string>();
  /** Lines of which more is said than what they lack: the rest follows from that. */
  const settled = new Set<number>();
  /** Names that would be there, were it not for a slip in the line that declares them. */
  const unmade = new Set<string>();
  const better = list.map((d): T | null => {
    const { line: n, character: p } = d.range.start;
    const line = all[n] ?? "";
    if (/^Expected expression/.test(d.message) && /^else\b/.test(line.slice(p)))
      return say(d, "This else belongs to no if.");
    const own = /'(\w+)'/.exec(d.message)?.[1] ?? "";
    // Two letters in each other's place are two mistakes to clang, too many for a short name.
    if (
      own.length > 2 &&
      line.startsWith(own, p) &&
      /^(No member|Use of undeclared|Unknown type)[^;]*$/.test(d.message)
    ) {
      const near = [...words, ...text.match(/\b[A-Za-z_]\w*/g)!].find((n) => n !== own && letters(n) === letters(own));
      if (near)
        return say(d, `${d.message}; did you mean '${near}'?`, change(n, p, p + own.length, near, `Change to ${near}`));
    }
    // A name that it knows a better spelling of is no other library's.
    const near = d.relatedInformation?.some((r) => /^Did you mean/.test(r.message));
    const lacks = near ? undefined : missing(d.message, all, n, plus);
    if (lacks) {
      // Of a type that is not known, the name it was to give is not known either.
      const made = new RegExp(`\\b${lacks.name}\\b[\\w:<>]*\\s+\\**\\s*(\\w+)`).exec(line)?.[1];
      if (made) unmade.add(made);
      if (told.has(lacks.header)) return null;
      told.add(lacks.header);
      return say(d, lacks.message, lacks.fix);
    }
    if (!plus) {
      if (!/^Use of undeclared identifier 'string'/.test(d.message)) return d;
      settled.add(n);
      const to = p + /^string\s*/.exec(line.slice(p))![0].length;
      const type = "const char *";
      return say(d, "C has no type string: a text is an array of char.", change(n, p, to, type, `Change to ${type}`));
    }
    if (!nameless.test(d.message)) return d;
    // Without `std::` it may as well be a name of the program's own: `count++`.
    const next = line[p + own.length];
    const bare =
      !/(\.|->)$/.test(line.slice(0, p)) &&
      (/^(c(out|in|err|log)|endl|string)$/.test(own) ||
        next === "<" ||
        (using && (next === "(" || /^Unknown type/.test(d.message))))
        ? own
        : "";
    const whole = [...line.matchAll(/\bstd::(\w+)/g)].find((m) => m.index <= p && p <= m.index + m[0].length)?.[1];
    const name = whole ?? bare;
    const header = headerOf.get(name);
    if (!header || new RegExp(`^\\s*#\\s*include\\s*<${header}>`, "m").test(text)) return d;
    settled.add(n);
    if (told.has(header)) return null;
    told.add(header);
    const last = all.findLastIndex((l) => /^\s*#\s*include\b/.test(l)) + 1;
    const include = `#include <${header}>`;
    return say(
      d,
      `std::${name} needs ${include}`,
      change(last, 0, 0, include + (last || !all[0].trim() ? "\n" : "\n\n"), `Add ${include}`),
    );
  });
  if (!settled.size && !unmade.size) return better.filter((d): d is T => !!d);
  const theirs = new Set([...settled].flatMap((n) => all[n].match(/\b\w+\b/g) ?? []));
  return better.filter((d, i): d is T => {
    if (!d || d !== list[i]) return !!d;
    const name = /^Use of undeclared identifier '(\w+)'/.exec(d.message)?.[1];
    return !settled.has(d.range.start.line) && !(name && (name === "std" || theirs.has(name) || unmade.has(name)));
  });
}

/* ── Shell ───────────────────────────────────────────────────────────────── */

/** ShellCheck tells of one mistake up to four times: what is wrong, what it began to read, where it gave up, and in which command. */
export function shell<T extends Said>(list: T[], text: string): T[] {
  const all = text.split("\n");
  const code = (d: Said) => Number(/\d+$/.exec(String(d.code))?.[0]);
  const codes = new Set(list.map(code));
  const known = [...codes].some((c) => c > 1009 && c < 1090 && c !== 1072 && c !== 1073);
  // 'then', 'fi' and 'done' are missed where the block begins, and once more where it ends.
  const twice: Record<number, number> = { 1047: 1046, 1050: 1049, 1058: 1057, 1062: 1061, 1020: 1035 };
  // Something that begins and never ends: said where it begins.
  const open = list.map((d) => /^Expected end of (.+?)\. Fix any/.exec(d.message)?.[1]).find(Boolean);
  const began = list.find((d) => code(d) === 1073);
  const spaced = /^(\s*(\w+))\s+=\s+(?=\S)/;
  const given = new Set(list.map((d) => code(d) === 2283 && spaced.exec(all[d.range.start.line])?.[2]));
  return list
    .filter((d) => {
      const c = code(d);
      if (c === 1072 || c === 1073) return !known && !(open && c === 1072 && codes.has(1073));
      if (c === 2154) return !given.has(/^\w+/.exec(d.message)?.[0] ?? "");
      return c !== 1009 && !codes.has(twice[c]);
    })
    .map((d) => {
      const c = code(d);
      const { line: n, character: p } = d.range.start;
      const line = all[n] ?? "";
      const message = d.message.replace(/ Fix (to allow more checks|any mentioned problems and try again)\.$/, "");
      if (c === 1073 && open) return say(d, `This ${open} has no end.`);
      // Missed at the end of the file, where nobody looks.
      if (c === 1056 && began)
        return { ...say(d, "This { has no }, or none at the beginning of a command."), at: began.range };
      let m = c === 2283 && spaced.exec(line);
      if (m) return say(d, message, change(n, m[1].length, m[0].length, "=", "Remove the spaces"));
      if (c === 1010) {
        const end = line.slice(0, p).trimEnd().length;
        // To ShellCheck a warning: `echo then` is fine. With its `if` on the same line the shell reads none of the script.
        const severity = /^\s*(if|elif|for|while|until)\b/.test(line) ? 1 : d.severity;
        return { ...say(d, message, change(n, end, end, ";", "Add ;")), severity };
      }
      // `then` is missed at its `if`, `do` only at the word that stands in its place.
      const word = c === 1049 ? "then" : c === 1057 || c === 1058 ? "do" : "";
      const i = c === 1058 && !line.slice(0, p).trim() ? all.slice(0, n).findLastIndex((l) => l.trim()) : n;
      if (word && /^\s*(if|elif|for|while|until)\b(?!.*(\bthen\b|\bdo\b|#|\\$|[&|]\s*$))/.test(all[i])) {
        const end = all[i].trimEnd().replace(/\s*;$/, "").length;
        const fix = change(i, end, all[i].length, "; " + word, "Add ; " + word);
        const to = fix.edits[0].range.start;
        return { ...say(d, message, fix), at: i < n ? { start: to, end: to } : undefined };
      }
      m = c === 1035 && /\[\s*([^\s[\]](?:[^\]]*[^\s\]])?)\s*\]/.exec(line);
      if (m) return say(d, message, change(n, m.index, m.index + m[0].length, `[ ${m[1]} ]`, "Add the spaces"));
      return say(d, message);
    });
}

/* ── Go, TypeScript, Zig ─────────────────────────────────────────────────── */

export function go<T extends Said>(list: T[], text: string): T[] {
  const all = text.split("\n");
  return list
    .filter((d) => list.length === 1 || !/^No packages found for open file/.test(d.message))
    .map((d) => {
      const n = d.range.start.line;
      const line = all[n] ?? "";
      const own = /\(but have (\w+)\)$/.exec(d.message)?.[1];
      const word = own && new RegExp(`\\b${own}\\b`, "i").exec(line.slice(d.range.start.character));
      if (word) {
        const from = d.range.start.character + word.index;
        return say(d, d.message, change(n, from, from + own.length, own, `Change to ${own}`));
      }
      let m = /^(\s*(?:if|for)\b[^=]*[^=!<>:])=(?!=)/.exec(line);
      if (m && /found assignment/.test(d.message))
        return say(
          d,
          'expected a condition, found an assignment. To compare, write "=="',
          change(n, m[1].length, m[0].length, "==", "Change to =="),
        );
      m = /^(\s*)while\b/.exec(line);
      return m && /^expected/.test(d.message)
        ? say(d, 'Go writes "for"', change(n, m[1].length, m[0].length, "for", "Change to for"))
        : d;
    });
}

/** TypeScript's own server names the right spelling, and offers no fix for it yet. */
export function typescript<T extends Said>(list: T[]): T[] {
  const same = (a: Said, b: Said) =>
    a !== b && a.range.start.line === b.range.start.line && a.range.start.character === b.range.start.character;
  return list
    .filter(
      (d) => !/^Cannot find name /.test(d.message) || !list.some((o) => same(d, o) && /Did you mean/.test(o.message)),
    )
    .map((d) => {
      const right = /Did you mean (?:the \w+ member )?'([\w$.]+)'\?$/.exec(d.message)?.[1];
      return right
        ? { ...d, fixes: [{ title: `Change to ${right}`, edits: [{ range: d.range, newText: right }] }] }
        : d;
    });
}

export function zig<T extends Said>(list: T[]): T[] {
  return list.map((d) => {
    const { line, character } = d.range.start;
    if (/^expected ';' after /.test(d.message))
      return { ...d, fixes: [change(line, character, character, ";", "Add ;")] };
    // The error set that a function is given without having named it.
    return /@typeInfo\(@typeInfo\(/.test(d.message)
      ? { ...d, message: d.message.replace(/@typeInfo\(@typeInfo\(@TypeOf\([^)]*\)\)[^!]*!/g, "!") }
      : d;
  });
}

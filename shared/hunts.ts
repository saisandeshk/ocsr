// Find the mistake: a program that is right but for one place, and is to be found by reading, running and debugging it.
import type { Lang } from "./types.ts";

/** What may be known before it is found. Nothing here says anything about the mistake, and its id does not either. */
export type Hunt = {
  /** The exercise or problem whose solution it is, and four letters: "oser/lru-cache/linked-list/3f0a". */ id: string;
  ref: string;
  title: string;
  lang: Lang;
  /** From 1, short and with a clear trail, to 3. */ level: number;
  topic?: string;
  /** `shown`: the reader has given up on it for now. After `due` it comes back, and is `new` again. */
  state: "new" | "begun" | "found" | "shown";
  /** The exercise itself is not solved yet, and this would show how it is done. */ spoils: boolean;
};
/** Some lines, and what stands there in the other text. `at` counts from 1; where only something is missing, it is the line before which. */
export type Piece = { at: number; was: string[]; now: string[] };
/** What is known at its end. The lines are HTML, in color. */
export type HuntEnd = {
  says: string;
  /** As it was and as it was meant, with the line above for finding the place. */ mistake: (Piece & {
    above?: string;
  })[];
  /** What the reader changed, where that is something else. */ yours?: Piece[];
  /** Lines that were changed beyond those in `yours`. */ more?: number;
  /** The mistake was much smaller than the change. */ large?: boolean;
  /** When it comes back, for one that was shown. */ due?: number;
};
export type HuntPage = Hunt & {
  /** What the program should do, in the words of the exercise: HTML. `more`: what else it says about that, for whoever wants it. */
  text: string;
  more: { title: string; html: string }[];
  lines: number;
  /** Where its explanation stands: in the exercise itself, or in a lesson. */ read?: { ref: string; title: string };
  /** The file, once it was begun: here, or in another workspace. */ path?: string;
  other?: { workspace: string; name: string };
  end?: HuntEnd;
  next?: Hunt;
};
/** Help beyond the first failing test, which the tests themselves tell: the function, and then the lines. */
export type HuntHelp = {
  /** Undefined when the program has only one function, or it is in none of them. */ inside?: string;
  /** From and to in the reader's own text. `missing`: something is missing between the two. */
  lines: { from: number; to: number; missing?: boolean }[];
  /** The reader has changed exactly that place already. */ touched?: boolean;
};
/** The one of today. `says`: what it was, once that is known. */
export type HuntToday = { hunt: Hunt; says?: string } | null;
export type HuntTopic = { all: number; found: number; next?: Hunt };

/** Its marks are kept beside those of the exercises: `passed` is found, `read` is shown, `due` is when it comes back. */
export const markOf = (id: string) => "hunt/" + id;
/** The statement at the beginning of a sentence about a mistake, without the explanation behind the colon. */
export const briefly = (says: string) => says.split(/:\s/)[0].replace(/\.$/, "") + ".";

/** Where two texts differ, line by line, from top to bottom. Two very long texts that have little in common count as one difference. */
export function differing(a: string[], b: string[]): Piece[] {
  let top = 0;
  while (top < a.length && top < b.length && a[top] === b[top]) top++;
  let end = 0;
  while (end < a.length - top && end < b.length - top && a[a.length - 1 - end] === b[b.length - 1 - end]) end++;
  const x = a.slice(top, a.length - end);
  const y = b.slice(top, b.length - end);
  if (!x.length && !y.length) return [];
  if (x.length * y.length > 2_000_000) return [{ at: top + 1, was: x, now: y }];
  const t = Array.from({ length: x.length + 1 }, () => new Uint32Array(y.length + 1));
  for (let i = x.length - 1; i >= 0; i--)
    for (let j = y.length - 1; j >= 0; j--)
      t[i][j] = x[i] === y[j] ? t[i + 1][j + 1] + 1 : Math.max(t[i + 1][j], t[i][j + 1]);
  const out: Piece[] = [];
  let open: Piece | null = null;
  for (let i = 0, j = 0; i < x.length || j < y.length;) {
    if (i < x.length && j < y.length && x[i] === y[j]) {
      open = null;
      i++;
      j++;
      continue;
    }
    if (!open) out.push((open = { at: top + i + 1, was: [], now: [] }));
    if (j >= y.length || (i < x.length && t[i + 1][j] >= t[i][j + 1])) open.was.push(x[i++]);
    else open.now.push(y[j++]);
  }
  return out;
}
/** Where a line of the first text stands in the second, and whether it was changed. */
export function follow(pieces: Piece[], line: number): { line: number; changed: boolean } {
  let by = 0;
  for (const p of pieces) {
    if (p.at > line) break;
    if (line < p.at + p.was.length)
      return { line: Math.min(line, p.at + Math.max(0, p.now.length - 1)) + by, changed: true };
    by += p.now.length - p.was.length;
  }
  return { line: line + by, changed: false };
}

/** A program without its comments. Every line stays where it was. */
export const bare = (text: string, lang: Lang) =>
  text.replace(
    lang === "python"
      ? /("""[^]*?"""|'''[^]*?'''|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')|#.*/g
      : lang === "bash"
        ? /("(?:\\.|[^"\\])*"|'[^']*')|(?<=^|\s)#.*/gm
        : /("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')|\/\/.*|\/\*[^]*?\*\//g,
    (all, string) => string ?? all.replace(/[^\n]+/g, ""),
  );

const WORDS = new Set(["if", "for", "while", "switch", "return", "else", "do", "catch", "sizeof", "match", "loop"]);
const indent = (l: string) => /^\s*/.exec(l)![0].length;
/** The name of the function that begins on this line, if one does. */
function begins(l: string, lang: Lang): string | undefined {
  if (lang === "python") return /^\s*(?:async\s+)?def\s+(\w+)/.exec(l)?.[1];
  if (lang === "rust") return /^\s*(?:pub(?:\([^)]*\))?\s+)?(?:const\s+|unsafe\s+|async\s+)*fn\s+(\w+)/.exec(l)?.[1];
  if (lang === "bash") return /^\s*(?:function\s+)?([\w-]+)\s*\(\)/.exec(l)?.[1];
  // C and C++: something before a bracket that is not a word of the language, on a line that does not end a statement.
  if (/^\s*(#|\/|\*|\})|;\s*(\/[/*].*)?$|^\s*[\w.>[\]-]+\s*[-+*/|&]?=[^=]/.test(l)) return;
  const m = /^\s*(?:[\w:<>,&*~[\]\s]+?[\s*&])?(~?[\w:]+|operator\S+)\s*\(/.exec(l);
  const name = m?.[1].split("::").pop();
  return name && !WORDS.has(name) && !/^\s*(return|else|throw|co_\w+|case)\b/.test(l) ? name : undefined;
}
const CLASS = /^\s*(?:template\s*<.*>\s*)?(?:class|struct|impl(?:<.*?>)?|trait)\s+(?:\[\[\w+\]\]\s*)?(\w+)/;
/** The function around a line, "Queue.push" when it belongs to a class, and how many functions the program has. */
export function around(text: string[], line: number, lang: Lang): { name?: string; functions: number } {
  type Fn = { name: string; at: number; in: number };
  /** Whether something before this line has come back as far to the left as the function began. */
  const over = (f: Fn, line: number) =>
    line > f.at &&
    ((lang !== "python" && /\}\s*$/.test(text[f.at - 1])) ||
      text
        .slice(f.at, lang === "python" ? line : line - 1)
        .some((l) => l.trim() && indent(l) <= f.in && (lang === "python" ? !/^\s*\)/.test(l) : /^\s*\}/.test(l))));
  // A function inside another one is a part of it.
  const all: Fn[] = [];
  text.forEach((l, i) => {
    const name = begins(l, lang);
    if (name && !all.some((f) => f.in < indent(l) && !over(f, i + 1))) all.push({ name, at: i + 1, in: indent(l) });
  });
  const mine = all.findLast((f) => f.at <= line && !over(f, line));
  if (!mine) return { functions: all.length };
  const home = mine.in ? text.slice(0, mine.at - 1).findLast((l) => CLASS.test(l) && indent(l) < mine.in) : undefined;
  return { name: home ? `${CLASS.exec(home)![1]}.${mine.name}` : mine.name, functions: all.length };
}

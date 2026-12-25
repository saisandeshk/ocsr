// What the servers complain of, said once, where the mistake is, and in the words of whoever writes the program.
import { plainly } from "../../cpp.ts";

type At = { line: number; character: number };
/** `said` and `was`: the message and the place it came with. A server finds its fixes by them. */
type Said = { code?: any; message: string; range: { start: At; end: At }; said?: string; was?: { start: At; end: At } };

/** clangd marks what comes after a missing semicolon, often on the next line. It belongs behind what comes before. */
export function semicolons<T extends Said>(list: T[], text: string): T[] {
  if (!list.some((d) => d.message.startsWith("Expected ';'"))) return list;
  const lines = text.split("\n");
  return list.map((d) => {
    const { line, character } = d.range.start;
    if (!d.message.startsWith("Expected ';'") || lines[line]?.slice(0, character).trim()) return d;
    // Only blank lines are between the two: at a comment it marks the right place itself.
    let n = line - 1;
    while (n >= 0 && !lines[n].trim()) n--;
    if (n < 0) return d;
    const end = lines[n].trimEnd().length;
    const range = { start: { line: n, character: end - 1 }, end: { line: n, character: end } };
    return { ...d, was: d.range, range };
  });
}
/** Types as one writes them. Of a long one and the one it stands for, the shorter. */
export const clang = (message: string) =>
  plainly(message)
    .replace(/ \(fix(es)? available\)$/, "")
    .replace(/'([^']+)' \(aka '([^']+)'\)/g, (all, a, b) =>
      all.length < 60 ? all : `'${a.length < b.length ? a : b}'`,
    );

const signs: Record<string, string> = {
  SEMICOLON: ";",
  COMMA: ",",
  COLON: ":",
  EQ: "=",
  FAT_ARROW: "=>",
  THIN_ARROW: "->",
  L_PAREN: "(",
  R_PAREN: ")",
  L_CURLY: "{",
  R_CURLY: "}",
  L_BRACK: "[",
  R_BRACK: "]",
  L_ANGLE: "<",
  R_ANGLE: ">",
  PIPE: "|",
};
/** What is wrong with the grammar comes from rust-analyzer at once, and after a save from the compiler again, which says it better. */
export function rust<T extends Said>(list: T[]): T[] {
  const ours = /^Syntax Error: /;
  const said = new Set(list.filter((d) => /^expected\b/.test(d.message)).map((d) => d.range.start.line));
  return list
    .filter((d) => !ours.test(d.message) || !said.has(d.range.start.line))
    .map((d) =>
      ours.test(d.message)
        ? {
            ...d,
            said: d.message,
            message: d.message.replace(ours, "").replace(/\b[A-Z_]{2,}\b/g, (s) => signs[s] ?? s),
          }
        : d,
    );
}

/** ShellCheck tells of one mistake three times when it cannot read on: what it began to read, where it gave up, and in which command. */
export const shell = <T extends Said>(list: T[]): T[] =>
  list
    .filter((d) => !/^(SC)?1009$/.test(String(d.code)))
    .map((d) => ({
      ...d,
      said: d.message,
      message: d.message.replace(/ Fix (to allow more checks|any mentioned problems and try again)\.$/, ""),
    }));

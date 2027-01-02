// What a check of someone's work says.
import type { Problem, Shapes } from "./types.ts";
type Place = { path: string; line: number };
export type Result = {
  /** In words: "Mean of two", "Example 1". */
  name: string;
  id: string;
  /** null: skipped. */ ok: boolean | null;
  ms?: number;
  /** The call that went wrong, and what came back. */
  call?: string;
  returned?: string | null;
  /** How the two sides were compared: "==", "is close to". */ op?: string;
  got?: string;
  want?: string;
  /** The condition, when there are no two sides. */ asserted?: string;
  error?: string;
  message?: string;
  /** In the test, and in the reader's own code when it failed there. */ at?: Place;
  own?: Place;
  /** Nothing failed on the way, and the answer is wrong: where that begins in their code which the test has asked. */ from?: Place;
  out?: string;
  /** Programs checked by what they print: how it was started. */ args?: string;
  stdin?: string;
  /** What can be said about a wrong answer from its input, itself and the right one. A sentence may hold `code`. */ why?: string[];
  /** The input by itself, for a problem with cases: so it can be watched and kept. `text`: as one types the arguments of a call. */
  given?: { input: Record<string, unknown>; text: string; /** Its picture, as SVG. */ drawn?: string };
};
/** How the time of an answer grows with its input, measured beside the problem's own solution on the same inputs. */
export type Growth = {
  /** Sentences, with `code` in them. */ say: string[];
  /** Where the time goes, and the line of it. */ where?: string;
  at?: Place;
  /** Milliseconds, or how often a list is read. */ of: "ms" | "reads";
  what: "input" | "cells" | "n";
  /** Size, yours, the reference. */ points: [number, number, number][];
  /** What the problem can be done in. */ goal?: string;
};
export type Checked = {
  kind: "tests" | "cases";
  path: string;
  /** The exercise or problem this belongs to. */ ref?: string;
  /** Or the program with a mistake that it is (shared/hunts.ts). */ hunt?: string;
  title?: string;
  results: Result[];
  passed: number;
  total: number;
  ms: number;
  /** Nothing could be tested, and why. */ broken?: string;
  missing?: string[];
  /** Those of them that the desk does not know as packages, and what to type to install them all by hand. */
  unknown?: { names: string[]; command: string };
  problems?: Problem[];
  /** What the lines of the solution made, in the first test that fails, or in the last. */ shapes?: Shapes;
  /** It was built once more, and passes: when it comes back, and when it was built before. */
  again?: { in: string; last: number };
  /** All of it is right, whether fast enough or not, so how its time grows can be asked for. It is kept here once it is known. */
  grows?: true | Growth;
};
/** A case someone wrote for a program of their own. What is left out is not checked. For a problem with cases it is only `args`, the
 *  arguments of the call: what is right comes from its solution. */
export type OwnCase = { name?: string; args?: string; stdin?: string; stdout?: string; code?: number };
/** A check from before: when it was, and the text it was about. */
export type Kept = {
  at: number;
  code: string;
  result: Checked;
  /** A lab: its files are others by now. */ old?: boolean;
};
export type Checkable = {
  kind: Checked["kind"];
  ref?: string;
  hunt?: string;
  title?: string;
  solution?: boolean;
  /** Its language runs the tests in it by itself: Rust, Go, Zig. */ langs?: boolean;
  /** It is part of a lab, which is checked as a whole: which, whether its open tests can be run here or by its own program alone, the
   *  folder that is judged, and the file to begin with. */
  lab?: { ref: string; tests: boolean; under: string; file?: string };
  /** The names of what its function takes, where an input is enough for a case of one's own. */ takes?: string[];
  /** What the last check of it said. */ last?: Kept;
} | null;
const ASKED: Record<string, string> = {
  "<": "Less than",
  "<=": "At most",
  ">": "More than",
  ">=": "At least",
  "!=": "Not",
  "is not": "Not",
  in: "In",
  "not in": "Not in",
  "is close to": "Close to",
  "prints, in any order": "In any order",
};
/** What stands before the side a test asks for: `assert slope > 0.15` does not expect 0.15. */
export const asks = (op?: string) => ASKED[op ?? ""] ?? "Expected";
/** Two texts as runs of what is alike and what is not, by word: [text, where it stands: both, only the first, only the second]. */
export function differ(a: string, b: string): { a: [string, boolean][]; b: [string, boolean][] } {
  // Where a number only has to be about right, 2.9999999 is no difference, nor are the spaces with which numpy fills its
  // columns: what is far off should be seen at once.
  if (b.startsWith("about ")) {
    const d = apart(a, b.slice(6), (x, y) => {
      const [m, n] = [Number(x), Number(y)];
      return (
        x === y ||
        !(x.trim() || y.trim()) ||
        (/\d/.test(x) && /\d/.test(y) && Math.abs(m - n) <= 1e-3 * Math.max(1, Math.abs(n)))
      );
    });
    if (d.a.some((p) => p[1]) || d.b.some((p) => p[1])) return { a: d.a, b: [["about ", false], ...d.b] };
  }
  return apart(a, b, (x, y) => x === y);
}
function apart(a: string, b: string, same: (x: string, y: string) => boolean): ReturnType<typeof differ> {
  const cut = (s: string) => s.match(/\s+|[\w.+-]+|[^\s\w]/g) ?? [];
  const x = cut(a);
  const y = cut(b);
  if (x.length * y.length > 400_000) return { a: [[a, true]], b: [[b, true]] };
  const t = Array.from({ length: x.length + 1 }, () => new Uint16Array(y.length + 1));
  for (let i = x.length - 1; i >= 0; i--)
    for (let j = y.length - 1; j >= 0; j--)
      t[i][j] = same(x[i], y[j]) ? t[i + 1][j + 1] + 1 : Math.max(t[i + 1][j], t[i][j + 1]);
  const A: [string, boolean][] = [];
  const B: [string, boolean][] = [];
  const put = (l: [string, boolean][], s: string, d: boolean) => {
    const e = l.at(-1);
    if (e && e[1] === d) e[0] += s;
    else l.push([s, d]);
  };
  let i = 0;
  let j = 0;
  while (i < x.length || j < y.length)
    if (i < x.length && j < y.length && same(x[i], y[j])) {
      put(A, x[i++], false);
      put(B, y[j++], false);
    } else if (j >= y.length || (i < x.length && t[i + 1][j] >= t[i][j + 1])) put(A, x[i++], true);
    else put(B, y[j++], true);
  return { a: A, b: B };
}

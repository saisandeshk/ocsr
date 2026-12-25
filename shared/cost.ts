// What a program cost, line by line. For programs that were compiled, valgrind has counted: the numbers are the same every time.
// For Python, how often each line ran and how long that took.

/** By position: instructions, values read or written, those that missed the first cache, those that missed the last one,
 *  branches, those that were guessed wrongly. For Python: times it ran, and nanoseconds in place of the reads. */
export type Sum = number[];
export const [WORK, REFS, NEAR, FAR, TURNS, WRONG] = [0, 1, 2, 3, 4, 5];
export const TIMES = 0;
export const TIME = 1;
export const none = (): Sum => [0, 0, 0, 0, 0, 0];
export const plus = (a: Sum, b: Sum) => {
  for (let i = 0; i < 6; i++) a[i] += b[i] ?? 0;
  return a;
};
/** An estimate, as KCachegrind makes it: ten for a value from the second cache or a wrong guess, a hundred for one from memory. */
export const cycles = (s: Sum) => s[WORK] + 10 * (s[NEAR] + s[WRONG]) + 100 * s[FAR];

export type Fn = {
  name: string;
  /** In the workspace. Without it, it belongs to a library. */ path?: string;
  line?: number;
  self: Sum;
  /** With what it calls. */ all: Sum;
  calls: number;
};
/** From a function to another, by their places in the list; `line` is where the call stands. */
export type Call = { from: number; to: number; line: number; count: number; all: Sum };
export type Cache = { size: number; line: number; ways: number };
export type Cost = {
  id: string;
  path: string;
  lang: string;
  kind: "counts" | "times";
  /** How it was built: "-O2". */ opt?: string;
  near?: Cache;
  far?: Cache;
  total: Sum;
  /** What is not in a file of the workspace: libraries, and the start of the program. */ outside: Sum;
  /** For each file, its lines and what they cost by themselves. */ files: Record<string, [line: number, sum: Sum][]>;
  fns: Fn[];
  calls: Call[];
};

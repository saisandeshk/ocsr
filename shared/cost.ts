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
  /** The functions the compiler has put it into, so that nothing calls it there. */ into?: string[];
};
/** From a function to another, by their places in the list; `line` is where the call stands. `count` is 0 where the compiler has
 *  put the one into the other. What a library's function costs there is in the line's own cost already. */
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

/* ── Names ── */

/** Without what a compiler adds to a name for its own variants of a function, and without a hash. */
export const bare = (name: string) =>
  name
    .replace(/(?:\s*\[clone [^\]]*\])+$/, "")
    .replace(/(?:\.(?:constprop|isra|part|cold|llvm|lto_priv|localalias)(?:\.\d+)*)+(?=$|\()/, "")
    .replace(/::h[\da-f]{16}$/, "")
    .replace(/'\d+$/, "")
    // glibc has one of these for each kind of processor.
    .replace(/^__(?:GI_)?((?:w?mem|w?str|wcs)\w*?)_(?:avx|sse|evex|erms|ssse|unaligned|generic)\w*$/, "$1")
    .replace(/^__GI_/, "");
/** A name as one would say it: C++ and Rust write out what their templates are made of, what is given and what comes back. */
export function plain(name: string): string {
  // Brackets that belong to an operator's name are none.
  const signs = ["()", "[]", "<=>", "<<=", ">>=", "->*", "->", "<<", ">>", "<=", ">=", "<", ">"];
  let s = bare(name)
    .replace(/\(anonymous namespace\)::/g, "")
    .replace(/\{lambda\([^{}]*\)(?:#\d+)?\}(?:::operator\(\))?/g, "\u0001")
    .replace(/\{\{?closure\}?(?:#\d+)?\}/g, "\u0002")
    .replace(/\boperator\s*(\(\)|\[\]|[-<>]=?>?[=*]?>?)/g, (all, sign: string) => {
      const i = signs.indexOf(sign);
      return i < 0 ? all : "operator" + String.fromCharCode(0x10 + i);
    });
  // Rust: `<Vec<T> as Index<I>>::index` is Vec's, and so is what an `impl` in some other place adds to it.
  const inside = "((?:[^<>]|<(?:[^<>]|<[^<>]*>)*>)+?)";
  s = s
    .replace(new RegExp(`^.*<impl (?:${inside} for )?${inside}>(?=::)`), "$2")
    .replace(new RegExp(`^<${inside}(?: as ${inside})?>(?=::)`), "$1");
  for (let last = ""; last !== s;) s = (last = s).replace(/<[^<>]*>/g, "");
  s = s.replace(/^::|::(?=::)/g, "").replace(/(?:\b[a-z_]\w*::)+(?=[A-Z])/g, "");
  s = s.replace(/\(.*$/, "").replace(/\s+const$/, "");
  // What comes back stands before the name.
  s = /\boperator\s+\S/.test(s) ? s.replace(/^.*?(\S*operator\s.*)$/, "$1") : (s.trim().split(/\s+/).at(-1) ?? "");
  s = s.replace(/[\u0010-\u001f]/g, (c) => signs[c.charCodeAt(0) - 0x10] ?? "").replace(/::$/, "");
  const inner = /^(.*?)(?:::)?([\u0001\u0002])/.exec(s);
  if (inner) return inner[1] ? `${inner[1]}’s ${inner[2] === "\u0001" ? "lambda" : "closure"}` : "a lambda";
  return s || name;
}

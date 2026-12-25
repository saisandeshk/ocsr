// What a stack says that strace wrote under a call: which programs and libraries it leads through, and which lines of the reader's.
import { existsSync, readFileSync, realpathSync } from "node:fs";
import type { Spot } from "../../../shared/kernel.ts";
import { places } from "../../../shared/trace/dwarf.ts";
import { Files } from "../run/problems.ts";

export type Stack = {
  /** The reader's own lines, the innermost first. */ own: Spot[];
  /** The program or library of every function, the innermost first. */ modules: string[];
};
type Module = { line: (offset: number) => Spot | undefined };

export class Stacks {
  private files: Files;
  private known = new Map<string, Stack>();
  private modules = new Map<string, Module | null>();
  private program: string;
  /** `dir`: the reader's folder. `program`: what was built from it, which may lie elsewhere. */
  constructor(dir: string, cwd: string, program = "") {
    this.files = new Files(dir, cwd);
    this.program = program && existsSync(program) ? realpathSync(program) : program;
    this.dir = existsSync(dir) ? realpathSync(dir) : dir;
  }
  private dir: string;
  /** Whether a file is the reader's: in the workspace, or the program itself. */
  mine = (path: string) => path === this.program || path.startsWith(this.dir + "/");
  /** Whether the lines of a program are known. */
  has = (path: string) => !!this.module(path);
  source = (path: string, line: number) => this.files.line(path, line);

  private module(path: string): Module | null {
    let m = this.modules.get(path);
    if (m === undefined) {
      m = null;
      if (this.mine(path))
        try {
          const body = readFileSync(path);
          const look = places(body);
          const at = addresses(body);
          const line = (offset: number): Spot | undefined => {
            const address = at(offset);
            const l = look.line(address);
            const file = l && this.files.path(l.file);
            return file ? [file, l.line, plain(look.within(address))] : undefined;
          };
          m = { line };
        } catch {
          m = null; // it has no debug information, or in a form that is not read here
        }
      this.modules.set(path, m);
    }
    return m;
  }
  /** `exact`: the innermost address is where the program stands. Otherwise all are where it goes on after a call. */
  read(text: string, exact = false): Stack {
    const key = exact ? "!" + text : text;
    let s = this.known.get(key);
    if (!s) {
      s = { own: [], modules: [] };
      for (const l of text.split("\n")) {
        const m = /^ > (.*?)\(.*\) \[0x([\da-f]+)\]$/.exec(l);
        if (!m) continue;
        const at = parseInt(m[2], 16) - (exact && !s.modules.length ? 0 : 1);
        s.modules.push(m[1]);
        const spot = this.module(m[1])?.line(at);
        if (spot) s.own.push(spot);
      }
      if (this.known.size > 20_000) this.known.clear(); // deep recursion makes a new one for every call
      this.known.set(key, s);
    }
    return s;
  }
}
/** strace counts from the beginning of the file. The debug information counts as the program lies in memory. */
function addresses(b: Buffer) {
  const parts: { from: number; to: number; add: number }[] = [];
  const [table, each, count] = [Number(b.readBigUInt64LE(32)), b.readUInt16LE(54), b.readUInt16LE(56)];
  for (let i = 0; i < count; i++) {
    const at = table + i * each;
    if (b.readUInt32LE(at) !== 1) continue;
    const from = Number(b.readBigUInt64LE(at + 8));
    parts.push({
      from,
      to: from + Number(b.readBigUInt64LE(at + 32)),
      add: Number(b.readBigUInt64LE(at + 16)) - from,
    });
  }
  return (offset: number) => offset + (parts.find((p) => offset >= p.from && offset < p.to)?.add ?? 0);
}
/** The name as it was written: "_ZN4shop5Order4sendEv" is `shop::Order::send`, and "_RNvCsdPvdY952tzG_1a4main" is `main`. */
function plain(name: string) {
  if (!/^_(?:ZN?K?\d|R[NIMX])/.test(name))
    return name.replace(/\.(?:constprop|isra|part|cold)\b.*$/, "").replace(/^main\./, "");
  const rust = name[1] === "R";
  const parts: string[] = [];
  for (let i = 2; i < name.length;) {
    const m = /^(?:(\d+)_?|s[\da-zA-Z]*_)/.exec(name.slice(i));
    if (m?.[1]) {
      parts.push(name.slice(i + m[0].length, i + m[0].length + Number(m[1])));
      i += m[0].length + Number(m[1]);
      if (name[2] !== "N" && !rust) break; // a function on its own: what follows are the types it takes
    } else if (parts.length && /[EI]/.test(name[i])) break;
    else i += rust && m ? m[0].length : 1;
  }
  return parts
    .slice(rust ? 1 : 0)
    .filter((p) => !/^h[\da-f]{16}$|^_GLOBAL__N/.test(p))
    .join("::");
}

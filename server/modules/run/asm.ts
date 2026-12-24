// The assembly of a file as the compiler writes it, without what only the assembler needs: each instruction with the
// line it came from, labels something jumps to, and data something uses. Reads the text in the editor, saved or not.
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { basename, dirname, join } from "node:path";
import type { Asm, AsmLine, AsmOptions } from "../../../shared/asm.ts";
import { langOf } from "../../../shared/syntax.ts";
import type { App } from "../../app.ts";
import { cache } from "../../config.ts";
import { Fail, inside } from "../../http.ts";
import type { Workspaces } from "../workspaces.ts";
import { program } from "./belong.ts";
import type { Builder } from "./build.ts";
import { tool, which, words, type Out } from "./guard.ts";

type Block = {
  name: string;
  fn: boolean;
  global: boolean;
  weak: boolean;
  section: string;
  mine?: boolean;
  lines: AsmLine[];
  refs: Set<string>;
};
const symbol = /"[^"]+"|[A-Za-z_.$][\w.$]*/g;
const dataOp =
  /^\.(byte|2byte|value|short|hword|word|4byte|long|int|8byte|quad|xword|octa|ascii|asciz|string|zero|skip|space|single|float|double)$/;
const quiet =
  /^\.(debug|note|comment|eh_frame|gcc_except|init_array|fini_array|group|llvm|deplibs|rela?\.)|gdb_scripts/;
const refer = (b: Block, args: string) => {
  for (const m of args.matchAll(symbol)) b.refs.add(m[0]);
};
const doubles = (n: number) => (Number.isInteger(n) && Math.abs(n) < 1e15 ? n.toFixed(1) : String(+n.toPrecision(17)));

/** Reads a compiler's assembly. `mine` recognizes the reader's own file among those it names. */
export function clean(text: string, mine: (name: string) => boolean): { lines: AsmLine[]; hidden: number } {
  const files = new Map<string, { mine: boolean; name: string }>();
  const blocks: Block[] = [];
  const fns = new Set<string>();
  const globals = new Set<string>();
  const weak = new Set<string>();
  const pads = new Set<string>();
  let section = ".text";
  let block: Block | null = null;
  let at: { src?: number; col?: number; lib?: string } = {};
  let stack: string[] = [];
  const open = (name: string) => {
    const b: Block = { name, fn: false, global: false, weak: false, section, lines: [], refs: new Set() };
    blocks.push(b);
    return b;
  };
  for (const raw of text.replace(/\.Lanon\.[0-9a-f]{32}\./g, ".Lanon.").split("\n")) {
    const l = raw.trim();
    if (!l || l[0] === "#" || l[0] === "/") continue;
    const label = /^("[^"]+"|[\w.$@]+):/.exec(l);
    if (label) {
      const name = label[1];
      const code = /^\.text/.test(section);
      if (quiet.test(section)) continue;
      // In code only a function begins a block. Among data every name does.
      if (!code || !name.startsWith(".L") || !block) {
        block = open(name);
        at = {};
        if (!code || name.startsWith(".L")) block.lines.push({ t: "label", text: name });
      } else block.lines.push({ t: "label", text: name });
      continue;
    }
    const [, op, rest = ""] = /^(\S+)\s*(.*)$/.exec(l)!;
    if (op[0] === ".") {
      if (op === ".loc") {
        const [f, line, col] = rest.split(/\s+/);
        const file = files.get(f);
        at =
          !file || +line < 1
            ? {}
            : file.mine
              ? { src: +line, ...(+col ? { col: +col } : {}) }
              : { lib: `${file.name}:${line}` };
        if (block && file?.mine) block.mine = true;
      } else if (op === ".file") {
        const m = /^(\d+)\s+"([^"]*)"(?:\s+"([^"]*)")?/.exec(rest);
        if (m) {
          const name = m[3] ?? m[2];
          files.set(m[1], {
            name: basename(name),
            mine: mine(m[3] ? (name[0] === "/" ? name : join(m[2], name)) : name),
          });
        }
      } else if (op === ".section" || op === ".pushsection") {
        if (op === ".pushsection") stack.push(section);
        section = rest.split(",")[0].replace(/"/g, "");
        block = null;
      } else if (op === ".text" || op === ".data" || op === ".bss") {
        section = op;
        block = null;
      } else if (op === ".popsection") section = stack.pop() || section;
      else if (op === ".type") {
        const m = /^("[^"]+"|[^,\s]+)\s*,\s*[@%]?(\w+)/.exec(rest);
        if (m?.[2] === "function") fns.add(m[1]);
      } else if (op === ".globl" || op === ".global") globals.add(rest);
      else if (op === ".weak") weak.add(rest);
      else if (op === ".comm" || op === ".lcomm") {
        const [name, size] = rest.split(",");
        section = ".bss";
        globals.add(name);
        open(name).lines.push({ t: "label", text: name }, { t: "data", op: ".zero", text: size });
        block = null;
      } else if (dataOp.test(op) && block && !quiet.test(section)) {
        block.lines.push({ t: "data", op, text: rest.replace(/\s+#.*$/, "") });
        refer(block, rest.replace(/"(?:[^"\\]|\\.)*"/g, ""));
      }
      // Where a C++ function continues when an exception passes through it. Nothing jumps there in plain sight.
      else if (/^\.gcc_except/.test(section)) for (const m of rest.matchAll(/\.L\d+\b/g)) pads.add(m[0]);
      continue;
    }
    if (!block || quiet.test(section)) continue;
    const prefix = /^(rep\w*|lock|notrack|bnd|data16)[\s;]+(\S+)\s*(.*)$/.exec(l);
    const o = prefix ? `${prefix[1]} ${prefix[2]}` : op;
    const args = tidy(prefix ? prefix[3] : rest);
    block.lines.push({ t: "op", op: o, text: args, ...at });
    refer(block, args);
  }
  for (const b of blocks) {
    b.fn = fns.has(b.name) || (/^\.text/.test(b.section) && !b.name.startsWith(".L"));
    b.global = globals.has(b.name);
    b.weak = weak.has(b.name) || /\.(gnu\.linkonce|rodata\._Z|data\.rel\.ro\._Z)/.test(b.section);
  }

  // Keep the reader's functions, then the data they use, then what that data points to.
  const own = blocks.filter((b) => b.fn && b.mine);
  const byName = new Map(blocks.map((b) => [b.name, b]));
  const data: Block[] = [];
  const seen = new Set<Block>();
  const take = (name: string, from: Block) => {
    const b = byName.get(name);
    if (!b || b.fn || seen.has(b) || (!from.fn && !name.startsWith(".L"))) return;
    seen.add(b);
    data.push(b);
    for (const r of b.refs) take(r, b);
  };
  for (const f of own) for (const r of f.refs) take(r, f);
  for (const b of blocks)
    if (!b.fn && b.global && !b.weak && !seen.has(b) && mine("")) {
      seen.add(b);
      data.push(b);
    }
  const used = new Set([...own, ...data].flatMap((b) => [...b.refs]));
  const lines: AsmLine[] = [];
  for (const b of own) {
    if (lines.length) lines.push({ t: "gap", text: "" });
    lines.push(
      { t: "fn", text: b.name, src: b.lines.find((l) => l.t === "op" && l.src)?.src },
      ...b.lines
        .filter((l) => l.t !== "label" || used.has(l.text) || pads.has(l.text))
        .map((l) => (l.t === "label" && pads.has(l.text) ? { ...l, note: "an exception arrives here" } : l)),
    );
  }
  for (const b of data) {
    lines.push(
      { t: "gap", text: "" },
      ...(b.lines.length > 80
        ? [
            ...b.lines.slice(0, 64),
            { t: "data" as const, op: "", text: `… ${(b.lines.length - 64).toLocaleString("en")} more` },
          ]
        : b.lines),
    );
    number(b, lines);
  }
  const where = new Map(lines.flatMap((l, i) => (l.t === "fn" || l.t === "label" ? [[l.text, i] as const] : [])));
  for (const l of lines)
    if (l.t === "op")
      for (const m of l.text.matchAll(symbol)) {
        const i = where.get(m[0]);
        if (i !== undefined) {
          l.to = i;
          break;
        }
      }
  return { lines, hidden: blocks.filter((b) => b.fn && !b.mine).length };
}
const tidy = (args: string) =>
  args
    .replace(/\s+#\s.*$/, "")
    .replace(/\b(byte|word|dword|qword|xmmword|ymmword|zmmword|tbyte) ptr\b/g, (m) => m.toUpperCase())
    .replace(/\[[^\]]*\]/g, (m) => m.replace(/\s+/g, ""))
    .replace(/@PLT\b/g, "")
    .replace(/,\s*(?![^()]*\))/g, ", ")
    .replace(/\t+/g, " ");
// ".long 0, .long 1071644672" is the number 0.5. Constants for the floating point unit say what they are.
function number(b: Block, lines: AsmLine[]) {
  const kind = /cst(4|8)$/.exec(b.section)?.[1];
  const first = lines.length - b.lines.length;
  const words = b.lines.filter((l) => l.t === "data").map((l) => [l.op, Number(l.text)] as const);
  if (!kind || words.some(([, n]) => !Number.isFinite(n))) return;
  const bytes = Buffer.alloc(16);
  let n = 0;
  for (const [op, v] of words) {
    if (n > 8) return;
    if (op === ".long" || op === ".4byte") {
      bytes.writeUInt32LE(v >>> 0, n);
      n += 4;
    } else if (op === ".quad" || op === ".8byte") return;
    else return;
  }
  lines[first] = {
    ...lines[first],
    note:
      kind === "8" && n === 8
        ? doubles(bytes.readDoubleLE(0))
        : kind === "4" && n === 4
          ? doubles(+bytes.readFloatLE(0).toPrecision(9))
          : undefined,
  };
}

const simpler = (s: string) =>
  s
    .replace(/\[[0-9a-f]{8,}\]/g, "")
    .replace(
      /, std::(?:allocator|char_traits|less|default_delete|equal_to|hash)<(?:[^<>]|<(?:[^<>]|<[^<>]*>)*>)*>/g,
      "",
    )
    .replace(
      /std::(?:__cxx11::)?basic_(string|ostream|istream|iostream|ostringstream|istringstream|stringstream|ofstream|ifstream|string_view)<char ?>/g,
      "std::$1",
    )
    .replace(/std::__cxx11::/g, "std::")
    .replace(/ >/g, ">")
    .replace(/\(anonymous namespace\)::/g, "");
async function demangle(lines: AsmLine[]) {
  const names = new Set<string>();
  const mangled = /(?<![\w.$])_[ZR][\w.$]+/g;
  for (const l of lines) for (const m of l.text.matchAll(mangled)) names.add(m[0]);
  const filt = names.size ? which("c++filt") : "";
  if (!filt) return;
  const list = [...names];
  const r = await tool(filt, [], { input: list.join("\n") + "\n" }).catch(() => null);
  const plain = new Map(
    r
      ? r.out
          .split("\n")
          .slice(0, list.length)
          .map((s, i) => [list[i], simpler(s)] as const)
      : [],
  );
  for (const l of lines) l.text = l.text.replace(mangled, (m) => plain.get(m) ?? m);
}

const rustLevel: Record<string, string> = { "-O0": "0", "-Og": "1", "-O1": "1", "-O2": "2", "-O3": "3", "-Os": "s" };
const zigMode: Record<string, string> = {
  "-O0": "Debug",
  "-Og": "Debug",
  "-O1": "ReleaseSafe",
  "-O2": "ReleaseSafe",
  "-O3": "ReleaseFast",
  "-Os": "ReleaseSmall",
};

export default function (app: App, builder: Builder) {
  const spaces = app.use<Workspaces>("workspaces");
  const kept = new Map<string, Asm>();
  app.route("POST", "/api/asm/:workspace", async (c) => {
    const dir = spaces.dir(c.params.workspace);
    const { path, text, options: o = {} } = await c.json<{ path: string; text?: string; options?: AsmOptions }>();
    const entry = inside(dir, path);
    const code = text ?? readFileSync(entry, "utf8");
    const gone = new AbortController();
    c.res.on("close", () => gone.abort());
    const key = JSON.stringify([entry, o, code]);
    const old = kept.get(key);
    if (old) {
      kept.delete(key);
      kept.set(key, old);
      return old;
    }
    try {
      const a = await make(dir, entry, code, o, gone.signal);
      if (a.ok) {
        kept.set(key, a);
        if (kept.size > 24) kept.delete(kept.keys().next().value!);
      }
      return a;
    } catch (e: any) {
      if (e?.name === "AbortError") return;
      throw e;
    }
  });

  async function make(dir: string, entry: string, code: string, o: AsmOptions, signal: AbortSignal): Promise<Asm> {
    const lang = langOf(entry);
    const cwd = dirname(entry);
    const name = basename(entry);
    const level = o.opt || "-Og";
    const t = performance.now();
    let r: Out;
    let out = "";
    let command: string;
    let mine: (n: string) => boolean = (n) => n === "<stdin>" || n === "";
    let syntax = o.syntax || "att";
    if (lang === "c" || lang === "cpp") {
      const { gcc, args } = await builder.compiler(
        { entry, dir, cwd, o: { std: o.std, opt: level, flags: o.flags } },
        entry,
        program(entry, dir),
      );
      const flags = [
        ...args.filter((a) => !/^-(g|Wall|Wextra)$/.test(a)),
        ...(syntax === "intel" ? ["-masm=intel"] : []),
      ];
      command = `${basename(gcc)} ${flags.join(" ")} -S ${name}`;
      // What a distribution switches on by itself (stack canaries, landing pads, checked string functions) hides the program.
      r = await tool(
        gcc,
        [
          ...flags,
          "-g1",
          "-w",
          "-fno-asynchronous-unwind-tables",
          ...(o.hardening
            ? []
            : ["-U_FORTIFY_SOURCE", "-fcf-protection=none", "-fno-stack-protector", "-fno-stack-clash-protection"]),
          "-x",
          lang === "c" ? "c" : "c++",
          "-S",
          "-o",
          "-",
          "-",
        ],
        { cwd, input: code, signal },
      );
      out = r.out;
    } else if (lang === "rust") {
      const rustc = await builder.find("rustc", "rust");
      const flags = [
        "--edition",
        o.std || "2024",
        "-C",
        `opt-level=${rustLevel[level]}`,
        ...words(o.flags),
        ...(syntax === "intel" ? ["-C", "llvm-args=--x86-asm-syntax=intel"] : []),
      ];
      command = `rustc ${flags.join(" ")} --emit asm ${name}`;
      mine = (n) => /<anon>$/.test(n);
      r = await tool(
        rustc,
        [
          ...flags,
          "--crate-name",
          name.replace(/\.rs$/, "").replace(/\W/g, "_"),
          ...(/\bfn\s+main\s*\(/.test(code) ? [] : ["--crate-type", "lib"]),
          "-A",
          "warnings",
          "-C",
          "debuginfo=1",
          "-C",
          "link-dead-code",
          "-C",
          "codegen-units=1",
          "-C",
          "force-unwind-tables=no",
          "-C",
          "panic=abort",
          "--error-format=short",
          "--emit",
          "asm",
          "-o",
          "-",
          "-",
        ],
        { cwd, input: code, signal },
      );
      out = r.out;
    } else if (lang === "zig") {
      // Zig reads files only. Changes that are not saved go into a copy, unless the file imports its neighbors.
      const zig = await builder.find("zig");
      const scratch = join(cache, "asm");
      const flags = ["-O", zigMode[level], ...words(o.flags)];
      mkdirSync(scratch, { recursive: true });
      const temp = mkdtempSync(join(scratch, "zig-"));
      const s = join(temp, "out.s");
      const saved = code === readFileSync(entry, "utf8") || /@import\("[^"]+\.zig"\)/.test(code);
      const file = saved ? entry : join(temp, name);
      if (!saved) writeFileSync(file, code);
      command = `zig build-obj ${flags.join(" ")} -femit-asm ${name}`;
      syntax = "intel";
      mine = (n) => n === file;
      try {
        r = await tool(
          zig,
          [
            "build-obj",
            file,
            ...flags,
            "-fllvm",
            "-fno-strip",
            "-fno-emit-bin",
            `-femit-asm=${s}`,
            "--cache-dir",
            join(scratch, "zig-cache"),
          ],
          { cwd, signal },
        );
        out = r.code ? "" : readFileSync(s, "utf8");
      } finally {
        rmSync(temp, { recursive: true, force: true });
      }
    } else throw new Fail(400, "The assembly view knows C, C++, Rust and Zig.");
    const base = { lang, syntax, arch: process.arch === "arm64" ? ("aarch64" as const) : ("x86-64" as const), command };
    if (r.code) {
      const m = /^[^\n]*?:(\d+):(\d+): (?:fatal )?error(?:\[\w+\])?: (.*)$/m.exec(r.err);
      return {
        ...base,
        ok: false,
        lines: [],
        hidden: 0,
        ms: performance.now() - t,
        error: m
          ? { line: +m[1], column: +m[2], message: m[3] }
          : { message: r.err.trim().split("\n")[0] || "The compiler stopped without saying why." },
      };
    }
    const a = clean(out, mine);
    await demangle(a.lines);
    return { ...base, ok: true, ...a, ms: performance.now() - t };
  }
}

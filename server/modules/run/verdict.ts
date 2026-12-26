// How a run ended, in words: from what the guard reports, what gdb saw, and what the program printed last.
import type { Crash, Frame, Problem, RunState } from "../../../shared/types.ts";
import { EVERYBODY, type Report } from "./guard.ts";
import { Files, fromBash, fromNode, fromPanic, fromPython, fromSanitizer, plain } from "./problems.ts";
import { size } from "./tty.ts";

const signals: Record<number, [string, string]> = {
  1: ["SIGHUP", "a hang-up"],
  2: ["SIGINT", "Ctrl+C"],
  3: ["SIGQUIT", "Ctrl+\\"],
  4: ["SIGILL", "an illegal instruction"],
  5: ["SIGTRAP", "a trap"],
  6: ["SIGABRT", "abort"],
  7: ["SIGBUS", "a bus error"],
  8: ["SIGFPE", "an arithmetic error"],
  9: ["SIGKILL", "a kill signal"],
  10: ["SIGUSR1", "the signal USR1"],
  11: ["SIGSEGV", "a segmentation fault"],
  12: ["SIGUSR2", "the signal USR2"],
  13: ["SIGPIPE", "a broken pipe"],
  14: ["SIGALRM", "an alarm"],
  15: ["SIGTERM", "a request to end"],
  24: ["SIGXCPU", "a limit on processor time"],
  25: ["SIGXFSZ", "a limit on file size"],
  31: ["SIGSYS", "a forbidden system call"],
};
export const signalName = (n: number) => signals[n]?.[0] ?? `signal ${n}`;
const upper = (s: string) => s.replace(/^./, (c) => c.toUpperCase());
const number = (n: number) => n.toLocaleString("en");

/** "__isoc23_scanf" and "__strlen_avx2" are what the C library calls scanf and strlen inside. */
const library = (s: string) =>
  s
    .replace(/^_+(?:GI_+)?(?:isoc\d+_)?/, "")
    .replace(/_(?:avx|sse|evex|erms|ssse|unaligned)\w*$/, "")
    .replace(/_internal$/, "");
/** Reads a crash of a native program: which call, which line, and why. `built`: what the compiler had said before. */
export function crashOf(r: Report, output: string, f: Files, built: Problem[] = []): Crash {
  const w = r.where;
  const frames: Frame[] = (w?.frames || []).map((x) => ({
    name: x.name,
    path: (x.file && f.path(x.file)) || undefined,
    line: x.line || undefined,
    values: x.values
      .filter((v) => !v.later && v.text !== "<optimized out>" && v.text !== "?")
      .map((v) => ({ name: v.name, text: v.text, ...(v.null ? { null: true } : {}) })),
  }));
  const i = frames.findIndex((x) => x.path);
  const at = frames[i];
  const called = i > 0 ? library(frames[i - 1].name) : "";
  const addr = BigInt("0x" + (r.addr || "0"));
  const text = plain(output).trimEnd().split("\n").slice(-12).join("\n");
  let what = upper(signals[r.signal]?.[1].replace(/^an? /, "") ?? signalName(r.signal));
  let why = "";
  if (r.signal === 11 || r.signal === 7) {
    const end = w?.stackEnd ?? null;
    const sp = w?.sp ?? 0;
    const below = Number(addr) - sp;
    const full = !!w && w.depth > 100 && ((end !== null && Math.abs(sp - end) < 1 << 17) || Math.abs(below) < 1 << 16);
    const wide =
      end !== null &&
      !w!.thread &&
      sp < end + 4096 &&
      end - sp < 2 ** 36 &&
      below > -(1 << 16) &&
      Number(addr) < end + 4096;
    const out = w?.outside?.[0];
    const nil = w?.nulls?.[0];
    // What lies in a variable that nobody has set is chance. That it was null this time is not what went wrong.
    const warned = built.find(
      (p) => at && p.path === at.path && p.line === at.line && /^-W(maybe-)?uninitialized$/.test(p.code ?? ""),
    );
    const unset = /^[‘'](.+?)[’']/.exec(warned?.message ?? "")?.[1];
    if (wide && !full) {
      what = "Stack overflow";
      why = `The local variables${at ? ` of \`${at.name}\`` : ""} need more room than the stack has, which is 8 MB. Large arrays belong on the heap (malloc) or outside the function.`;
    } else if (full) {
      const names = new Map<string, number>();
      for (const x of frames) if (x.path) names.set(x.name, (names.get(x.name) || 0) + 1);
      const name = [...names].sort((a, b) => b[1] - a[1])[0]?.[0] || "A function";
      what = "Stack overflow";
      why = `\`${name}\` called itself until the stack was full, ${w!.more ? "more than " : ""}${number(w!.depth)} calls deep.`;
    } else if (unset && (nil ?? out?.name ?? unset) === unset)
      why = `\`${unset}\` is used here, but it was never set to anything.`;
    else if (out)
      why = `${/^\d+$/.test(out.name) ? `The index ${out.index} is outside` : `\`${out.name}\` is ${number(out.index)}, outside`} \`${out.expr.slice(0, out.expr.lastIndexOf("["))}\`, which has ${number(out.length)} ${out.length === 1 ? "element" : "elements"}.`;
    else if (/^(hlt|cli|sti|in|out|lgdt|lidt|ltr|mov\s.*%[cd]r\d|wrmsr|rdmsr|invlpg)\b/.test(w?.insn || "")) {
      what = "Forbidden instruction";
      why = `\`${w!.insn!.split(/\s/)[0]}\` is an instruction that only the operating system may use.`;
    } else if (r.sicode === 128)
      why = "It used an address that cannot exist: a pointer that was never set, or was overwritten.";
    else if (addr < 65536n)
      why = nil
        ? `\`${nil}\` is null.`
        : called
          ? `\`${called}\` was given a null pointer, or the number 0 where it wants an address.`
          : "It used a null pointer.";
    else if (r.signal === 7)
      why = "The address is mapped, but nothing is behind it. This happens past the end of a mapped file.";
    else if (r.sicode === 2) why = "It tried to change memory that can only be read, such as a string literal.";
    else
      why = `There is no memory at the address 0x${addr.toString(16)}. The pointer or index that led there is wrong.`;
  } else if (r.signal === 8) {
    const d = w?.divisor;
    why =
      d?.value === "0"
        ? `It divided by \`${d.expr}\`, which is 0.`
        : d?.value === "-1"
          ? `The smallest number divided by -1 (\`${d.expr}\`) does not fit its type.`
          : r.sicode === 1
            ? "It divided an integer by zero, or the result did not fit."
            : "The arithmetic had no valid result.";
  } else if (r.signal === 6) {
    let m = /^(?:\S+: )?\S+?:\d+: .*?Assertion [`'](.+)' failed\.?$/m.exec(text);
    if (m) {
      what = "Failed assertion";
      why = `\`${m[1]}\` was not true.`;
    } else if ((m = /terminate called after throwing an instance of '(.+?)'(?:\n\s*what\(\):\s*(.*))?/.exec(text))) {
      what = `Uncaught ${m[1]}`;
      why = m[2] || "Nothing caught it.";
    } else if (/stack smashing detected/.test(text)) {
      what = "Stack buffer overflow";
      why = `Something wrote past the end of a local array${at ? ` in \`${at.name}\`` : ""}.`;
    } else if (
      (m =
        /^(?:(?:free|malloc|realloc|calloc|munmap_chunk|malloc_consolidate|unlink_chunk)\(\)|corrupted (?:size|double)|double free)[^\n]*$/m.exec(
          text,
        ))
    ) {
      what = /double free/.test(m[0])
        ? "Double free"
        : /invalid (pointer|size)/.test(m[0])
          ? "Invalid free"
          : "Damaged heap";
      why = `The C library found: ${m[0]}.`;
    } else if (/buffer overflow detected/.test(text)) {
      what = "Buffer overflow";
      why = "A library call was about to write past the end of an array.";
    } else why = "The program called abort.";
  } else if (r.signal === 13)
    why = "It wrote to a pipe or socket that nobody reads any more, and did not handle SIGPIPE.";
  else if (r.signal === 14) why = "The alarm it had set went off, and nothing handled it.";
  else if (r.signal === 31) [what, why] = ["Signal to everybody", EVERYBODY];
  else if (r.signal === 4)
    why = "The processor met an instruction it does not have. Compilers put one where the program should never arrive.";
  return {
    what,
    why,
    path: at?.path,
    line: at?.line,
    frames:
      what === "Stack overflow"
        ? frames.filter((x) => x.path).slice(0, 4)
        : at
          ? frames.slice(0, 1 + frames.findLastIndex((x) => x.path))
          : frames.slice(0, 8),
  };
}

type Ended = Pick<RunState, "ok" | "code" | "signal" | "message" | "crash" | "runMs" | "peakKb"> & {
  problems: Problem[];
};
/** Everything there is to say about a finished run. `exit` is used when there is no report; `drew`: it has shown figures; `built`: what
 *  the compiler had said. */
export function verdict(
  r: Report | null,
  exit: { code: number; signal: number },
  output: string,
  f: Files,
  o: { lang: string; sanitize?: string; asked?: boolean; drew?: boolean; built?: Problem[] },
): Ended {
  const signal = r ? r.signal : exit.signal || (exit.code > 128 && exit.code < 160 ? exit.code - 128 : 0);
  const code = signal ? null : r ? r.code : exit.code;
  const native = ["c", "cpp", "asm", "rust", "zig"].includes(o.lang);
  const base = {
    code,
    signal: signal ? signalName(signal) : null,
    runMs: r?.ms,
    peakKb: r?.peakKb,
    problems: [] as Problem[],
  };
  if (r?.why === "start")
    return {
      ...base,
      ok: false,
      message:
        r.errno === 2
          ? "Could not start: the program is missing"
          : r.errno === 13
            ? "Could not start: it may not be executed"
            : "Could not start",
    };
  if (r?.why === "memory")
    return { ...base, ok: false, signal: null, message: `Stopped: it held ${size(r.peakKb * 1024)} of memory` };
  if (r?.why === "stopped" || o.asked) return { ...base, ok: false, message: "Stopped" };
  if (signal === 2) return { ...base, ok: false, message: "Stopped with Ctrl+C" };
  const fail = o.sanitize ? fromSanitizer(output, f) : null;
  const gentle = fail && (code === 0 || fail.crash.what === "Memory leak");
  if (fail)
    return {
      ...base,
      ok: false,
      crash: fail.crash,
      problems: fail.problems,
      message:
        fail.crash.what === "Memory leak"
          ? "Finished, but leaked memory"
          : gentle
            ? `Finished, with ${fail.crash.what.toLowerCase()}`
            : fail.crash.what,
    };
  const own =
    code || signal
      ? o.lang === "python"
        ? fromPython(output, f)
        : o.lang === "javascript" || o.lang === "typescript"
          ? fromNode(output, f)
          : ["rust", "zig", "go", "java"].includes(o.lang)
            ? fromPanic(output, f, o.lang)
            : null
      : null;
  if (own)
    return {
      ...base,
      ok: false,
      crash: own.crash,
      problems: own.problems,
      message: `Stopped by ${own.crash.what === "Panic" ? "a panic" : /^[A-Z]\w*[a-z][A-Z]/.test(own.crash.what) || o.lang === "python" ? own.crash.what : `${/^[AEIOU]/.test(own.crash.what) ? "an" : "a"} ${own.crash.what.toLowerCase()}`}`,
    };
  if (signal) {
    if (native && r) {
      const c = crashOf(r, output, f, o.built);
      return {
        ...base,
        ok: false,
        crash: c,
        message: c.what.startsWith("Uncaught")
          ? `Stopped by an uncaught ${c.what.slice(9)}`
          : `Stopped by ${/^(Memory|Damaged)/.test(c.what) ? "a damaged heap" : `${/^[AEIOU]/.test(c.what) ? "an" : "a"} ${c.what.toLowerCase()}`}`,
        problems:
          c.path && c.line
            ? [
                {
                  path: c.path,
                  line: c.line,
                  ...f.find(c.path, c.line, ""),
                  endLine: c.line,
                  severity: "error",
                  message: `${c.what}. ${c.why}`,
                  source: "run",
                  code: signalName(signal),
                },
              ]
            : [],
      };
    }
    if (signal === 31) return { ...base, ok: false, message: `Stopped. ${EVERYBODY}` };
    return { ...base, ok: false, message: `Stopped by ${signals[signal]?.[1] ?? `signal ${signal}`}` };
  }
  return {
    ...base,
    ok: code === 0,
    message: code
      ? `Ended with exit code ${code}`
      : output.trim() || o.drew
        ? "Finished"
        : "Finished, and printed nothing",
    problems: o.lang === "bash" ? fromBash(output, f) : [],
  };
}

// What happened, the way one person would tell another.
import { basename } from "node:path";
import type { Point } from "../../../shared/debug.ts";
import { EVERYBODY } from "../run/guard.ts";
import type { Ending, Seen, Why } from "./engine.ts";

const signals: Record<string, [string, string]> = {
  SIGSEGV: ["Segmentation fault", "The program used memory that is not its own."],
  SIGBUS: ["Bus error", "The program used an address that cannot be read that way."],
  SIGFPE: ["Arithmetic error", "Usually a division by zero."],
  SIGILL: ["Illegal instruction", "The processor met something that is not an instruction."],
  SIGABRT: ["Aborted", "The program gave up: a failed assert, a heap that was damaged, or an exception nobody caught."],
  SIGSYS: ["Signal to everybody", EVERYBODY],
  SIGTRAP: ["Trap", "The program stopped itself."],
  SIGINT: ["Interrupted", "Ctrl+C."],
  SIGTERM: ["Terminated", "Something asked the program to end."],
  SIGKILL: ["Killed", "Something ended the program by force, perhaps for using too much memory."],
  SIGPIPE: ["Broken pipe", "It wrote to something that was no longer reading."],
  SIGALRM: ["Alarm", "A timer ran out."],
  SIGHUP: ["Hangup", "Its terminal closed."],
};
export const signalNames = [
  "SIGINT",
  "SIGTERM",
  "SIGUSR1",
  "SIGUSR2",
  "SIGCHLD",
  "SIGALRM",
  "SIGPIPE",
  "SIGHUP",
  "SIGQUIT",
  "SIGTSTP",
  "SIGCONT",
  "SIGWINCH",
  "SIGIO",
];
const lower = (s: string) => s[0].toLowerCase() + s.slice(1);
const article = (s: string) => (/^[aeiou]/i.test(s) ? "an " : "a ") + s;

function address(a: string) {
  const n = Number(a);
  return n === 0
    ? "It used a null pointer (address 0x0)."
    : n < 4096
      ? `It used address ${a}: a null pointer, ${n} bytes in.`
      : `It used address ${a}, which is not its own.`;
}

const nth = (n: number) => n + (n % 100 > 10 && n % 100 < 14 ? "th" : (["th", "st", "nd", "rd"][n % 10] ?? "th"));
/** A program that aborts has nearly always just printed the reason. */
function abort(printed: string): [string, string] | undefined {
  const text = printed.slice(-20_000).replace(/\x1b\[[\d;]*m/g, "");
  const last = (r: RegExp) => [...text.matchAll(r)].at(-1);
  let m = last(/ERROR: \w+Sanitizer: ([\w-]+)[^\n]*(?:\n[^\n]*?\b(READ|WRITE) of size (\d+))?/g);
  if (m)
    return [
      m[1][0].toUpperCase() + m[1].slice(1).replaceAll("-", " "),
      m[2]
        ? `It ${m[2] === "READ" ? "read" : "wrote"} ${m[3]} byte${m[3] === "1" ? "" : "s"} there. The program's output has the whole report.`
        : "The program's output has the whole report.",
    ];
  if ((m = last(/runtime error: ([^\r\n]+)/g)))
    return ["Undefined behavior", m[1][0].toUpperCase() + m[1].slice(1) + "."];
  if ((m = last(/Assertion [`'](.+)' failed/g))) return ["Assertion failed", m[1]];
  if ((m = last(/terminate called after throwing an instance of '([^']+)'(?:\s*what\(\): *([^\r\n]*))?/g)))
    return [`Nobody caught ${m[1]}`, m[2] ?? ""];
  if ((m = last(/^((?:free|malloc|realloc|munmap_chunk|double free|corrupted)[^\r\n]*)/gm)))
    return ["The heap is damaged", m[1] + ". Something wrote outside its memory, or freed it twice, before this line."];
}

export function why(
  w: Why,
  seen: Seen,
  points: Point[],
  before?: number,
  printed = "",
): { title: string; detail?: string; bad?: boolean } {
  const top = seen.frames[0];
  const own = seen.frames[seen.frame];
  const called = seen.frames[seen.frame - 1];
  const away =
    own?.mine && called && !called.mine && !(w.kind === "signal" && w.signal === "SIGABRT")
      ? `In ${called.name}, called from ${own.name}.`
      : undefined;
  const with_ = (title: string, detail?: string, bad?: boolean) => ({
    title,
    detail: [away ? detail?.replace(/[^.!?:]$/, "$&.") : detail, away].filter(Boolean).join(" ") || undefined,
    bad,
  });
  const hit = points.find((p) => w.points?.includes(p.id));
  if (hit?.kind === "exception" && hit.name === "panic") return with_("Panicked", w.message, true);
  switch (w.kind) {
    case "start":
      return with_("Paused at the start");
    case "pause":
      return with_(
        "Paused",
        seen.knot?.length ? `${seen.knot.length} threads wait for each other. None of them can go on.` : undefined,
        !!seen.knot?.length,
      );
    case "jump":
      return with_("Moved here", "Nothing in between has run.");
    case "point":
      return hit?.kind === "function" && hit.name
        ? with_(`${hit.name} was called`)
        : with_(
            "Stopped at a breakpoint",
            hit?.if
              ? `${hit.if} is true.`
              : hit?.hits
                ? `The ${nth(seen.points?.find((p) => p.id === hit.id)?.hits ?? 1)} time here.`
                : before !== undefined && before !== seen.thread && seen.threads.length > 1
                  ? `In thread ${seen.thread}. You were in thread ${before}.`
                  : undefined,
          );
    case "data":
      return w.gone
        ? with_(`${hit?.expr ?? "The value"} is gone`, "The function it belongs to returned.")
        : with_(
            `${hit?.expr ?? "A value"} changed`,
            w.old !== undefined && w.new !== undefined ? `From ${w.old} to ${w.new}.` : undefined,
          );
    case "signal": {
      const said = w.signal === "SIGABRT" && abort(printed);
      if (said) return with_(said[0], said[1], true);
      const [title, text] = signals[w.signal!] ?? [
        `Signal ${w.signal}`,
        "The program received it and has not handled it yet.",
      ];
      return with_(title, w.address ? address(w.address) : text, !!signals[w.signal!]);
    }
    case "exception":
      return with_(
        !w.name ? "Exception" : /[A-Z]|::|error|exception/.test(w.name) ? w.name : `Threw ${article(w.name)}`,
        w.message,
        true,
      );
    default:
      return with_(w.out ? `Returned from ${w.out}` : "Paused");
  }
}

export function ending(e: Ending, stopped: boolean, printed = ""): { title: string; detail?: string; bad?: boolean } {
  if (stopped) return { title: "Stopped" };
  if (e.signal) {
    const [title, detail] =
      (e.signal === "SIGABRT" && abort(printed)) || (signals[e.signal] ?? [`signal ${e.signal}`, undefined]);
    if (e.signal === "SIGABRT" && title !== signals.SIGABRT[0])
      return { title, detail: detail || undefined, bad: true };
    return {
      title:
        e.signal === "SIGABRT" ? "Ended by abort" : /ed$/.test(title) ? title : `Ended by ${article(lower(title))}`,
      detail,
      bad: true,
    };
  }
  if (e.code === null) return { title: "The debugger ended", detail: "Start again to go on.", bad: true };
  return e.code ? { title: `Ended with code ${e.code}`, bad: true } : { title: "Ended normally" };
}
/** Breakpoints where a program that is over never stopped. */
export function unreached(list: Point[], path?: string) {
  const [p] = list;
  if (list.length > 1) return `It stopped at none of its ${list.length} breakpoints.`;
  if (p.kind === "function") return `${p.name} was never called.`;
  if (p.kind === "data") return `${p.expr} never changed.`;
  return `It never stopped at line ${p.line}${p.path === path ? "" : ` of ${basename(p.path!)}`}.`;
}

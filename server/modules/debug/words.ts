// What happened, the way one person would tell another.
import type { Point } from "../../../shared/debug.ts";
import type { Ending, Seen, Why } from "./engine.ts";

const signals: Record<string, [string, string]> = {
  SIGSEGV: ["Segmentation fault", "The program used memory that is not its own."], SIGBUS: ["Bus error", "The program used an address that cannot be read that way."], SIGFPE: ["Arithmetic error", "Usually a division by zero."], SIGILL: ["Illegal instruction", "The processor met something that is not an instruction."],
  SIGABRT: ["Aborted", "The program gave up: a failed assert, a heap that was damaged, or an exception nobody caught."], SIGSYS: ["Bad system call", "The kernel refused a call."], SIGTRAP: ["Trap", "The program stopped itself."],
  SIGINT: ["Interrupted", "Ctrl+C."], SIGTERM: ["Terminated", "Something asked the program to end."], SIGKILL: ["Killed", "Something ended the program by force, perhaps for using too much memory."], SIGPIPE: ["Broken pipe", "It wrote to something that was no longer reading."], SIGALRM: ["Alarm", "A timer ran out."], SIGHUP: ["Hangup", "Its terminal closed."],
};
export const signalNames = ["SIGINT", "SIGTERM", "SIGUSR1", "SIGUSR2", "SIGCHLD", "SIGALRM", "SIGPIPE", "SIGHUP", "SIGQUIT", "SIGTSTP", "SIGCONT", "SIGWINCH", "SIGIO"];
const lower = (s: string) => s[0].toLowerCase() + s.slice(1), article = (s: string) => (/^[aeiou]/i.test(s) ? "an " : "a ") + s;

function address(a: string) { const n = Number(a); return n === 0 ? "It used a null pointer (address 0x0)." : n < 4096 ? `It used address ${a}: a null pointer, ${n} bytes in.` : `It used address ${a}, which is not its own.`; }

export function why(w: Why, seen: Seen, points: Point[], before?: number): { title: string; detail?: string; bad?: boolean } {
  const top = seen.frames[0], own = seen.frames[seen.frame], away = top && own && !top.mine && own.mine ? `In ${top.name}, called from ${own.name}.` : undefined;
  const with_ = (title: string, detail?: string, bad?: boolean) => ({ title, detail: [detail, away].filter(Boolean).join(" ") || undefined, bad });
  const hit = points.find((p) => w.points?.includes(p.id));
  if (hit?.kind === "exception" && hit.name === "panic") return with_("Panicked", w.message, true);
  switch (w.kind) {
    case "start": return with_("Paused at the start");
    case "pause": return with_("Paused", seen.knot?.length ? `${seen.knot.length} threads wait for each other. None of them can go on.` : undefined, !!seen.knot?.length);
    case "jump": return with_("Moved here", "Nothing in between has run.");
    case "point": return hit?.kind === "function" && hit.name ? with_(`${hit.name} was called`) : with_("Stopped at a breakpoint", hit?.if ? `${hit.if} is true.` : hit?.hits ? `Hit count ${hit.hits}.` : before !== undefined && before !== seen.thread && seen.threads.length > 1 ? `In thread ${seen.thread}. You were in thread ${before}.` : undefined);
    case "data": return w.gone ? with_(`${hit?.expr ?? "The value"} is gone`, "The function it belongs to returned.") : with_(`${hit?.expr ?? "A value"} changed`, w.old !== undefined && w.new !== undefined ? `From ${w.old} to ${w.new}.` : undefined);
    case "signal": { const [title, text] = signals[w.signal!] ?? [`Signal ${w.signal}`, "The program received it and has not handled it yet."]; return with_(title, w.address ? address(w.address) : text, !!signals[w.signal!]); }
    case "exception": return with_(!w.name ? "Exception" : /[A-Z]|::|error|exception/.test(w.name) ? w.name : `Threw ${article(w.name)}`, w.message, true);
    default: return with_(w.out && seen.returned ? `Returned from ${seen.returned.name}` : "Paused");
  }
}

export function ending(e: Ending, stopped: boolean): { title: string; detail?: string; bad?: boolean } {
  if (stopped) return { title: "Stopped" };
  if (e.signal) { const [title, detail] = signals[e.signal] ?? [e.signal, undefined]; return { title: `Ended by ${article(lower(title))}`, detail, bad: true }; }
  if (e.code === null) return { title: "The debugger ended", detail: "Start again to go on.", bad: true };
  return e.code ? { title: `Ended with code ${e.code}`, bad: true } : { title: "Ended normally" };
}

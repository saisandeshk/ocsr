// Whether a program printed what a lesson says it prints. When the lessons were recorded, what changes from run to run was
// replaced by a placeholder (<time>, <pid>, …), and how a program ended was written as a last line. This does the same to a new run.
export type Ended = { code?: number | null; signal?: string | null; lang?: string };
const MASKS: Record<string, [RegExp, string][]> = {
  pid: [
    [/==\d+==/g, "==<pid>=="],
    [/\b(pid|PID|process|Process)([ =:]+)\d+/g, "$1$2<pid>"],
  ],
  addr: [[/0x[0-9a-fA-F]{6,}/g, "0x<addr>"]],
  time: [[/\b\d+(?:\.\d+)?\s?(?:ns|us|µs|ms|s)\b/g, "<time>"]],
};
const ENDED = /^\[(?:terminated by|exit status|timed out)[^\]]*\]$/;
const TAG =
  /^(?:(?:CREATE|DROP|ALTER) [A-Z ]+|INSERT 0 \d+|(?:UPDATE|DELETE|COPY|SELECT|MERGE) \d+|BEGIN|COMMIT|ROLLBACK|SET|RESET|ANALYZE|VACUUM|DO|PREPARE|DEALLOCATE|TRUNCATE TABLE|GRANT|REVOKE|DISCARD ALL)$/;

/** Text without colors and trailing blanks. */
export const plain = (s: string) =>
  s
    .replace(/\x1b\[[\d;?]*[a-zA-Z]|\x1b\][^\x07]*\x07/g, "")
    .replace(/\r\n?/g, "\n")
    .split("\n")
    .map((l) => l.trimEnd())
    .join("\n")
    .replace(/^\n+|\n+$/g, "");
function lines(text: string, attrs: Record<string, string>, lang = ""): string[] {
  // Where the stack begins depends on who runs a program, and is never what a lesson is about.
  let t = plain(text).replace(/\(BuildId: [0-9a-f]+\)/g, "(BuildId: <id>)");
  for (const m of (attrs.mask ?? "").split(",")) for (const [re, to] of MASKS[m.trim()] ?? []) t = t.replace(re, to);
  t = t.replace(/0x(?:0000)?7ff[0-9a-f]{6,}/g, "0x7ff…");
  // How wide a column is drawn, and the word that ends a statement, are the client's business.
  return t
    .split("\n")
    .filter((l) => lang !== "sql" || !TAG.test(l.trim()))
    .map((l) => (lang !== "sql" ? l : /^[-+\s]+$/.test(l) ? "---" : l.replace(/\s*\|\s*/g, "|").trim()))
    .filter((l) => lang !== "sql" || l);
}
/** Some lessons wrote the placeholders by hand. */
const hinted = (attrs: Record<string, string>, want: string) => {
  const m = Object.keys(MASKS).filter((k) => want.includes(`<${k}>`));
  return m.length ? { ...attrs, mask: [...new Set([...(attrs.mask ?? "").split(","), ...m])].join(",") } : attrs;
};
const bare = (l: string[]) => {
  while (l.length && !l.at(-1)) l.pop();
  while (l.length && !l[0]) l.shift();
  return l;
};
/** The same but for its numbers: transaction ids, times, addresses, whatever a machine counts for itself. */
export function alike(got: string, want: string, attrs: Record<string, string>, lang = ""): boolean {
  attrs = hinted(attrs, want);
  const shape = (s: string) =>
    bare(lines(s, attrs, lang))
      .filter((l) => !ENDED.test(l))
      .map((l) =>
        l
          .replace(/0x[0-9a-f]+|\d[\d.,]*/gi, "#")
          .replace(/#+(?:\s*#)*/g, "#")
          .replace(/\s+/g, " ")
          .replace(/-{2,}/g, "-")
          .trim(),
      )
      .join("\n");
  return shape(got) === shape(want);
}
/** `attrs` are the block's own, as written in the lesson. */
export function same(got: string, want: string, attrs: Record<string, string>, end: Ended = {}): boolean {
  attrs = hinted(attrs, want);
  const w = lines(want, attrs, end.lang);
  const g = lines(got, attrs, end.lang);
  const last = w.at(-1) ?? "";
  if (ENDED.test(last)) {
    w.pop();
    const signal = /by (SIG\w+)/.exec(last)?.[1];
    const code = /status (\d+)/.exec(last)?.[1];
    if (
      (signal && end.signal !== undefined && end.signal !== signal) ||
      (code && end.code !== undefined && end.code !== Number(code))
    )
      return false;
  }
  bare(w);
  bare(g);
  // A line that is only "..." stands for any number of lines.
  const rx = w
    .map((l) => (l === "..." ? "(?:[^\\n]*\\n)*?" : (l + "\n").replace(/[.*+?^${}()|[\]\\]/g, "\\$&")))
    .join("");
  return new RegExp(`^${rx}$`).test(g.map((l) => l + "\n").join(""));
}

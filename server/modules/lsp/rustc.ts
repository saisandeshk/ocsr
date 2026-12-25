// What the compiler says of a Rust program without Cargo: borrow errors are known to nobody else. The desk asks rustc itself,
// for each program by itself. rust-analyzer runs one check at a time, and forgets what it found in one program when another
// is saved.
import { pathToFileURL } from "node:url";
import type { Fix, Range } from "./slips.ts";

type Span = {
  file_name: string;
  line_start: number;
  column_start: number;
  line_end: number;
  column_end: number;
  is_primary: boolean;
  label: string | null;
  suggested_replacement: string | null;
  suggestion_applicability: string | null;
  expansion: { span: Span } | null;
};
type Rustc = { message: string; code: { code: string } | null; level: string; spans: Span[]; children: Rustc[] };

/** Labels that repeat the message, or are true of any mistake. */
const idle =
  /^(not found in this scope|use of undeclared type .+|unexpected token|expected one of \d+ possible tokens|closing delimiter possibly meant for this)$/;
/** How rustc itself works, and where to read more. */
const aside =
  / on by default$|^(this (error|warning) originates in|for more information|the full (name|type)|consider using `--verbose)/;

/** A complaint as editors take it. `lines` gives the lines of a file of the workspace, and nothing for others. */
export function fromRustc(d: Rustc, lines: (path: string) => string[] | undefined) {
  /** Where it is for whoever wrote the program: not in the insides of `println!`, but where that stands. */
  const at = (s?: Span | null): { path: string; range: Range } | undefined => {
    while (s && !lines(s.file_name)) s = s.expansion?.span;
    if (!s) return;
    const all = lines(s.file_name)!;
    // rustc counts characters, editors what JavaScript takes for them.
    const spot = (line: number, column: number) => ({
      line: line - 1,
      character: [...(all[line - 1] ?? "")].slice(0, column - 1).join("").length,
    });
    return {
      path: s.file_name,
      range: { start: spot(s.line_start, s.column_start), end: spot(s.line_end, s.column_end) },
    };
  };
  const open = d.spans.find((s) => s.label === "unclosed delimiter");
  const first = open ?? d.spans.find((s) => s.is_primary);
  const main = at(first);
  if (!main || !/^(error|warning)$/.test(d.level)) return;

  const relatedInformation: { location: { uri: string; range: Range }; message: string }[] = [];
  const note = (s: Span, message: string) => {
    const to = at(s);
    if (to) relatedInformation.push({ location: { uri: pathToFileURL(to.path).href, range: to.range }, message });
  };
  for (const s of d.spans) if (s !== first && s.label && !idle.test(s.label)) note(s, s.label);
  const { line, character } = main.range.start;
  let message = open ? `\`${lines(main.path)![line][character]}\` is never closed` : d.message;
  if (first!.label && !open && !message.includes(first!.label) && !idle.test(first!.label))
    message += "\n" + first!.label;
  const fixes: Fix[] = [];
  for (const c of d.children) {
    if (!c.spans.length) {
      if (!aside.test(c.message)) message += "\n" + c.message;
      continue;
    }
    // "expected one of `!`, `(`, `)`, `+`, `,`, `::`, or `<`, found `b`", and then: "missing `,`".
    const lack = /^missing (`.+`)$/.exec(c.message)?.[1];
    if (lack) message = c.message;
    const edits = c.spans.flatMap((s) => {
      const to = s.suggested_replacement === null ? undefined : at(s);
      return to?.path === main.path ? [{ range: to.range, newText: s.suggested_replacement!, span: s }] : [];
    });
    // Several for one place are several ways.
    const ways = edits.some((e, i) => i && e.span.line_start === edits[0].span.line_start && e.span.column_start === edits[0].span.column_start) ? edits.map((e) => [e]) : [edits]; // prettier-ignore
    for (const way of ways) {
      const text = way.length === 1 ? way[0].newText.trim() : "";
      const says = lack
        ? `add ${lack}`
        : c.message + (text && !text.includes("\n") && !c.message.includes("`" + text + "`") ? `: \`${text}\`` : "");
      if (!lack) note(way[0]?.span ?? c.spans[0], says);
      if (way.length && way.every((e) => e.span.suggestion_applicability !== "HasPlaceholders"))
        fixes.push({
          title: says,
          edits: way.map(({ range, newText }) => ({ range, newText })),
          unsure: way.some((e) => e.span.suggestion_applicability !== "MachineApplicable"),
        });
    }
  }
  const code = d.code?.code;
  return {
    path: main.path,
    range: main.range,
    severity: d.level === "error" ? 1 : 2,
    source: "rustc",
    code,
    codeDescription: /^E\d+$/.test(code ?? "")
      ? { href: `https://doc.rust-lang.org/error_codes/${code}.html` }
      : undefined,
    tags: /^(unused|dead_code)/.test(code ?? "") ? [1] : undefined,
    message,
    relatedInformation,
    fixes,
  };
}

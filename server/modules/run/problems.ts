// What compilers and interpreters say, turned into problems with exact places. One function per dialect; each takes
// the tool's text and a Files, which knows the reader's own files by any name a tool gives them.
import { existsSync, readFileSync, realpathSync } from "node:fs";
import { isAbsolute, join, normalize, relative, resolve } from "node:path";
import type { Crash, Fix, Frame, Problem, Severity } from "../../../shared/types.ts";

export const plain = (s: string) =>
  s.replace(/\x1b\[[0-9;:?]*[A-Za-z]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)/g, "").replace(/\r+\n/g, "\n");

export class Files {
  private dir: string;
  private cwd: string;
  private lines = new Map<string, string[]>();
  constructor(dir: string, cwd = dir) {
    this.dir = existsSync(dir) ? realpathSync(dir) : dir;
    this.cwd = existsSync(cwd) ? realpathSync(cwd) : cwd;
  }
  /** The workspace path of a file a tool names, or null when it is not the reader's (a system header, a library). */
  path(name: string): string | null {
    const full = isAbsolute(name) ? normalize(name) : resolve(this.cwd, name);
    const r = relative(this.dir, full);
    return !r || r.startsWith("..") || isAbsolute(r) || !existsSync(full) ? null : r;
  }
  line(path: string, n: number) {
    if (!this.lines.has(path))
      try {
        this.lines.set(path, readFileSync(join(this.dir, path), "utf8").split("\n"));
      } catch {
        this.lines.set(path, []);
      }
    return this.lines.get(path)![n - 1] ?? "";
  }
  /** Tools count columns in characters, bytes or screen cells. The editor counts UTF-16 units. */
  column(path: string, line: number, n: number, unit: "chars" | "bytes" | "cells") {
    if (n < 1) return 1;
    const s = this.line(path, line);
    if (/^[\x20-\x7e]*$/.test(s)) return n;
    let at = 1;
    let i = 0;
    for (const c of s) {
      if (at >= n) break;
      at =
        unit === "chars"
          ? at + 1
          : unit === "bytes"
            ? at + Buffer.byteLength(c)
            : c === "\t"
              ? (Math.floor((at - 1) / 8) + 1) * 8 + 1
              : at +
                (/[\u1100-\u115f\u2e80-\ua4cf\uac00-\ud7a3\uf900-\ufaff\ufe30-\ufe6f\uff00-\uff60]|\p{Extended_Pictographic}/u.test(
                  c,
                )
                  ? 2
                  : 1);
      i += c.length;
    }
    return i + 1;
  }
  /** The end of the word that starts at a column, for tools that only point at its first letter. */
  word(path: string, line: number, column: number) {
    const s = this.line(path, line).slice(column - 1);
    const m = /^(?:"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|[\p{L}\w$]+|[^\s\w])/u.exec(s);
    return column + (m ? m[0].length : 1);
  }
  /** Where a name stands on a line, or the line's first letter. */
  find(path: string, line: number, name: string): { column: number; endColumn: number } {
    const s = this.line(path, line);
    const m = name && new RegExp(`(?<![\\w$])${name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}(?![\\w$])`).exec(s);
    if (m) return { column: m.index + 1, endColumn: m.index + 1 + name.length };
    const from = s.search(/\S/) + 1 || 1;
    return { column: from, endColumn: Math.max(from + 1, s.trimEnd().length + 1) };
  }
}
const short = (s: string) =>
  JSON.stringify(s.trim().length > 30 ? s.trim().slice(0, 28) + "…" : s.trim())
    .slice(1, -1)
    .replaceAll('\\"', '"');
function title(f: Files, e: Fix["edits"][number]) {
  const old = e.line === e.endLine ? f.line(e.path, e.line).slice(e.column - 1, e.endColumn - 1) : "";
  return !e.text
    ? `Remove ${short(old)}`
    : old.trim()
      ? `Change ${short(old)} to ${short(e.text)}`
      : `Add ${short(e.text)}`;
}

// Declared only when a program asks for more than the C standard. The message alone never says so.
const posix = new Set(
  "strdup strndup getline getdelim usleep fork kill sigaction sigemptyset sigfillset sigaddset sigdelset sigprocmask sigsuspend fdopen fileno popen pclose nanosleep clock_gettime strtok_r rand_r random srandom gethostname getaddrinfo freeaddrinfo ftruncate truncate symlink readlink realpath mkstemp mkdtemp setenv unsetenv putenv strsignal strnlen stpcpy strcasecmp strncasecmp mmap madvise pread pwrite lstat snprintf_l posix_memalign isatty ttyname pthread_rwlock_init dprintf vdprintf asprintf vasprintf strsep memmem timegm wait4 setpgid alarm inet_aton M_PI".split(
    " ",
  ),
);

/** gcc 15 and later: SARIF beside its usual text. */
export function fromSarif(json: string, f: Files): Problem[] {
  let doc: any;
  try {
    doc = JSON.parse(json);
  } catch {
    return [];
  }
  const place = (l: any) => {
    const p = l?.physicalLocation;
    const path = p?.artifactLocation && f.path(decodeURIComponent(p.artifactLocation.uri));
    const r = p?.region;
    if (!path || !r?.startLine) return null;
    const endLine = r.endLine ?? r.startLine;
    const column = f.column(path, r.startLine, r.startColumn ?? 1, "chars");
    return {
      path,
      line: r.startLine as number,
      column,
      endLine: endLine as number,
      endColumn: r.endColumn ? f.column(path, endLine, r.endColumn, "chars") : column + 1,
    };
  };
  const say = (m: any) =>
    String(m?.text ?? "")
      .replaceAll("{{", "{")
      .replaceAll("}}", "}");
  return (doc.runs || []).flatMap((run: any) =>
    (run.results || []).flatMap((r: any): Problem[] => {
      const notes = (r.relatedLocations || [])
        .filter((l: any) => l.message)
        .map((l: any) => ({ message: say(l.message), ...place(l) }));
      const at = place(r.locations?.[0]) ?? notes.find((n: any) => n.path);
      if (!at) return [];
      const message = say(r.message);
      const fixes: Fix[] = (r.fixes || []).flatMap((x: any) => {
        const edits = (x.artifactChanges || []).flatMap((c: any) =>
          (c.replacements || []).flatMap((e: any) => {
            const p = place({ physicalLocation: { artifactLocation: c.artifactLocation, region: e.deletedRegion } });
            return p
              ? [
                  {
                    ...p,
                    endColumn: e.deletedRegion.endColumn ? p.endColumn : p.column,
                    text: e.insertedContent?.text ?? "",
                  },
                ]
              : [];
          }),
        );
        return edits.length ? [{ title: title(f, edits[0]), edits }] : [];
      });
      const name = /implicit declaration of function ‘(\w+)’|‘(M_\w+)’ undeclared/
        .exec(message)
        ?.slice(1)
        .find(Boolean);
      if (name && (posix.has(name) || name.startsWith("M_"))) {
        notes.push({
          message: `${name} is not part of standard C. Your system has it, and declares it when the program asks for more than the standard.`,
        });
        fixes.unshift({
          title: "Add #define _DEFAULT_SOURCE",
          edits: [{ path: at.path, line: 1, column: 1, endLine: 1, endColumn: 1, text: "#define _DEFAULT_SOURCE\n" }],
        });
      }
      return [
        {
          ...at,
          severity: r.level === "error" ? "error" : r.level === "note" ? "info" : "warning",
          message,
          source: "gcc",
          ...(/^-W/.test(r.ruleId || "") ? { code: r.ruleId } : {}),
          ...(notes.length ? { notes } : {}),
          ...(fixes.length ? { fixes } : {}),
        },
      ];
    }),
  );
}

/** An error inside a library's template belongs to the line that used it: "main.cpp:28:14:   required from here". Only gcc's text says which. */
export function fromTemplates(text: string, f: Files): Problem[] {
  const out: Problem[] = [];
  let user: { path: string; line: number; column: number } | null = null;
  for (const line of plain(text).split("\n")) {
    if (/: In (?:instantiation|substitution) of /.test(line)) user = null;
    const from = /^(.+?):(\d+):(\d+):\s+required from here$/.exec(line);
    const path = from && f.path(from[1]);
    if (path) user = { path, line: +from[2], column: f.column(path, +from[2], +from[3], "cells") };
    const m = /^(.+?):\d+:(?:\d+:)? (?:fatal )?error: (.*)$/.exec(line);
    if (!m || !user || f.path(m[1]) || out.some((p) => p.line === user!.line && p.message === m[2])) continue;
    out.push({
      ...user,
      endLine: user.line,
      endColumn: f.word(user.path, user.line, user.column),
      severity: "error",
      message: m[2],
      source: "gcc",
    });
  }
  return out;
}

/** gcc, clang, zig, the assembler, javac and make: "file:line:column: error: message". Also the linker. */
export function fromText(text: string, f: Files, source = "gcc", unit: "bytes" | "cells" = "cells"): Problem[] {
  const out: Problem[] = [];
  const rank: Record<string, Severity> = { "fatal error": "error", error: "error", warning: "warning", note: "info" };
  for (const line of plain(text).split("\n")) {
    let m = /^(.+?):(\d+):(?:(\d+):)? (fatal error|[Ee]rror|[Ww]arning|note): (.*)$/.exec(line);
    if (m) {
      const path = f.path(m[1]);
      if (!path) continue;
      const n = +m[2];
      const kind = m[4].toLowerCase();
      const code = / \[(-W[^\]]+)\]$/.exec(m[5]);
      const message = code ? m[5].slice(0, code.index) : m[5];
      if (kind === "note") {
        const p = out.at(-1);
        if (p) (p.notes ??= []).push({ message, path, line: n, column: m[3] ? f.column(path, n, +m[3], unit) : 1 });
        continue;
      }
      const quoted = /[`'‘]([^`'’]+)['’]/.exec(message)?.[1].split(/\s/)[0].replace(/^%/, "") || "";
      const at = m[3] ? { column: f.column(path, n, +m[3], unit) } : f.find(path, n, quoted);
      out.push({
        path,
        line: n,
        column: at.column,
        endLine: n,
        endColumn: "endColumn" in at ? (at.endColumn as number) : f.word(path, n, at.column),
        severity: rank[kind],
        message,
        source,
        ...(code ? { code: code[1] } : {}),
      });
      continue;
    }
    // The linker: "/…/main.c:5:(.text+0x1e): undefined reference to `helper'"
    m =
      /^(?:\S*ld\S*: )?(.+?):(\d+):(?:\(\.\w+[^)]*\):)? (undefined reference to [`'](.+?)'|multiple definition of [`'](.+?)'; (.+?):(\d+): first defined here)/.exec(
        line,
      );
    if (m) {
      const path = f.path(m[1]);
      const n = +m[2];
      const name = (m[4] || m[5]).replace(/\(.*/, "").split("::").pop()!;
      if (!path || out.some((p) => p.line === n && p.path === path && p.message.includes(name))) continue;
      const other = m[6] && f.path(m[6].replace(/^.*?\.o:/, ""));
      out.push({
        path,
        line: n,
        endLine: n,
        ...f.find(path, n, name),
        severity: "error",
        source: "linker",
        message: m[4] ? `${name} is used here, but no file of this program defines it` : `${name} is defined twice`,
        code: m[4] ? "undefined-reference" : "multiple-definition",
        ...(other ? { notes: [{ message: "It is first defined here", path: other, line: +m[7], column: 1 }] } : {}),
      });
      continue;
    }
    m = /^(.+?):(\d+): \*\*\* (.+)$/.exec(line);
    if (m) {
      const path = f.path(m[1]);
      if (path)
        out.push({
          path,
          line: +m[2],
          endLine: +m[2],
          ...f.find(path, +m[2], ""),
          severity: "error",
          message: m[3].replace(/\.\s+Stop\.$/, ""),
          source: "make",
        });
    }
  }
  return out;
}

/** rustc and cargo: one JSON object per line. Returns their own colored text too. */
export function fromRust(lines: string, f: Files): { problems: Problem[]; text: string } {
  const problems: Problem[] = [];
  let text = "";
  for (const l of lines.split("\n")) {
    if (!l.startsWith("{")) {
      if (l.trim()) text += l + "\n";
      continue;
    }
    let d: any;
    try {
      d = JSON.parse(l);
    } catch {
      continue;
    }
    if (d.reason) {
      if (d.reason !== "compiler-message") continue;
      d = d.message;
    }
    if (d.rendered) text += d.rendered;
    if (!["error", "warning", "error: internal compiler error"].includes(d.level)) continue;
    const place = (s: any) => {
      while (s && !f.path(s.file_name) && s.expansion) s = s.expansion.span;
      const path = s && f.path(s.file_name);
      return path
        ? {
            path,
            line: s.line_start as number,
            column: f.column(path, s.line_start, s.column_start, "chars"),
            endLine: s.line_end as number,
            endColumn: f.column(path, s.line_end, s.column_end, "chars"),
          }
        : null;
    };
    const main = d.spans.find((s: any) => s.is_primary);
    const at = place(main);
    if (!at) continue;
    const notes = d.spans
      .filter((s: any) => !s.is_primary && s.label)
      .map((s: any) => ({ message: s.label, ...place(s) }));
    const fixes: Fix[] = [];
    for (const c of d.children) {
      const edits = c.spans
        .filter((s: any) => s.suggested_replacement !== null && s.suggestion_applicability !== "HasPlaceholders")
        .flatMap((s: any) => {
          const p = place(s);
          return p ? [{ ...p, text: s.suggested_replacement }] : [];
        });
      if (edits.length)
        fixes.push({ title: c.message.replace(/^./, (x: string) => x.toUpperCase()).replaceAll("`", ""), edits });
      else if (c.message && c.level !== "failure-note")
        notes.push({ message: c.message, ...(c.spans[0] ? place(c.spans[0]) : {}) });
    }
    problems.push({
      ...at,
      severity: d.level === "warning" ? "warning" : "error",
      message: d.message + (main.label && main.label !== d.message ? `: ${main.label}` : ""),
      source: "rustc",
      ...(d.code ? { code: d.code.code } : {}),
      ...(notes.length ? { notes } : {}),
      ...(fixes.length ? { fixes } : {}),
    });
  }
  return { problems, text };
}
/** go: "./main.go:5:2: message". */
export const fromGo = (text: string, f: Files): Problem[] =>
  [...plain(text).matchAll(/^(?:vet: )?(\S+?\.go):(\d+):(?:(\d+):)? (.+)$/gm)].flatMap((m) => {
    const path = f.path(m[1]);
    if (!path) return [];
    const line = +m[2];
    const column = f.column(path, line, +(m[3] || 1), "bytes");
    return [
      {
        path,
        line,
        column,
        endLine: line,
        endColumn: f.word(path, line, column),
        severity: "error" as const,
        message: m[4],
        source: "go",
      },
    ];
  });
/** tsc without --pretty: "main.ts(2,16): error TS2322: message". */
export const fromTsc = (text: string, f: Files): Problem[] =>
  [...plain(text).matchAll(/^(.+?)\((\d+),(\d+)\): (error|warning) (TS\d+): (.+(?:\n  .+)*)$/gm)].flatMap((m) => {
    const path = f.path(m[1]);
    return path
      ? [
          {
            path,
            line: +m[2],
            column: +m[3],
            endLine: +m[2],
            endColumn: f.word(path, +m[2], +m[3]),
            severity: m[4] as Severity,
            message: m[6],
            source: "ts",
            code: m[5],
          },
        ]
      : [];
  });

/* ── What a program printed as it failed ─────────────────────────────────── */

type Failure = { crash: Crash; problems: Problem[] };
const problem = (f: Files, at: Frame, message: string, source: string, end?: number, code?: string): Problem => {
  const column = at.column || f.find(at.path!, at.line!, "").column;
  return {
    path: at.path!,
    line: at.line!,
    column,
    endLine: at.line!,
    endColumn: end ?? (at.column ? f.word(at.path!, at.line!, at.column) : f.find(at.path!, at.line!, "").endColumn),
    severity: "error",
    message,
    source,
    ...(code ? { code } : {}),
  };
};

export function fromPython(output: string, f: Files): Failure | null {
  const text = plain(output);
  const from = text.lastIndexOf("Traceback (most recent call last):");
  const syntax = [
    ...text.matchAll(
      /^  File "(.+?)", line (\d+)\n    (.*)\n    ( *)([~^]+)?.*\n(\w*(?:Syntax|Indentation|Tab)Error): (.+)$/gm,
    ),
  ].at(-1);
  if (syntax) {
    const path = f.path(syntax[1]);
    if (path) {
      const line = +syntax[2];
      const real = f.line(path, line);
      const indent = real.length - real.trimStart().length;
      const column = indent + syntax[4].length + 1;
      const at: Frame = { name: "", path, line, column };
      return {
        crash: { what: syntax[6], why: syntax[7], path, line, frames: [] },
        problems: [
          problem(f, at, `${syntax[6]}: ${syntax[7]}`, "python", column + (syntax[5]?.length || 1), syntax[6]),
        ],
      };
    }
  }
  if (from < 0) return null;
  const lines = text.slice(from).split("\n").slice(1);
  const frames: (Frame & { end?: number })[] = [];
  let i = 0;
  for (; i < lines.length; i++) {
    const m = /^  File "(.+?)", line (\d+)(?:, in (.+))?$/.exec(lines[i]);
    if (!m) {
      if (/^\S/.test(lines[i])) break;
      continue;
    }
    const path = f.path(m[1]) ?? undefined;
    const fr: (typeof frames)[number] = { name: m[3] || "<module>", path, line: +m[2] };
    const marks = /^    ( *)([~^]+)\s*$/.exec(lines[i + 2] || "");
    if (path && marks && lines[i + 1]?.startsWith("    ")) {
      const real = f.line(path, fr.line!);
      const indent = real.length - real.trimStart().length;
      fr.column = indent + marks[1].length + 1;
      fr.end = fr.column + marks[2].length;
    }
    frames.unshift(fr);
  }
  const m = /^([\w.]+)(?:: ([\s\S]*))?$/.exec(
    lines
      .slice(i)
      .join("\n")
      .trimEnd()
      .split(/\n\n|\n(?=\S+@|\$ )/)[0],
  );
  if (!m) return null;
  const what = m[1].split(".").pop()!;
  const why = m[2]?.trim();
  const at = frames.find((x) => x.path);
  return {
    // Of a KeyError, Python only says the key.
    crash: {
      what,
      why: what === "KeyError" && why ? `There is no key ${why}.` : why,
      path: at?.path,
      line: at?.line,
      frames: frames.map(({ end: _, ...x }) => x),
    },
    problems: at ? [problem(f, at, why ? `${what}: ${why}` : what, "python", at.end, what)] : [],
  };
}
export function fromNode(output: string, f: Files): Failure | null {
  const m =
    /^(?:file:\/\/)?(\/.+?):(\d+)\n(.*)\n( *)(\^+)[^\n]*\n(?:[^\n]*\n)*?\n?(?:Uncaught )?(\w*(?:Error|Exception)\w*)(?: \[\w+\])?: ([^\n]+)((?:\n    at .*)*)/m.exec(
      plain(output),
    );
  if (!m) return null;
  const frames = [...m[8].matchAll(/^    at (?:(.+?) \()?(?:file:\/\/)?(\/.+?):(\d+):(\d+)\)?$/gm)].map((x): Frame => ({
    name: x[1]?.replace(/^Object\.<anonymous>$/, "<module>") || "<module>",
    path: f.path(x[2]) ?? undefined,
    line: +x[3],
    column: +x[4],
  }));
  const path = f.path(m[1]) ?? undefined;
  const first: Frame = { name: "<module>", path, line: +m[2], column: m[4].length + 1 };
  const at = frames.find((x) => x.path) ?? (path ? first : undefined);
  return {
    crash: { what: m[6], why: m[7], path: at?.path, line: at?.line, frames: frames.filter((x) => x.path) },
    problems: at ? [problem(f, at, `${m[6]}: ${m[7]}`, "node", undefined, m[6])] : [],
  };
}
export const fromBash = (output: string, f: Files): Problem[] =>
  [...plain(output).matchAll(/^(\S.*?): line (\d+): (.+)$/gm)].slice(0, 50).flatMap((m) => {
    const path = f.path(m[1]);
    return path
      ? [
          {
            path,
            line: +m[2],
            endLine: +m[2],
            ...f.find(path, +m[2], m[3].split(":")[0]),
            severity: "error" as const,
            message: m[3],
            source: "bash",
          },
        ]
      : [];
  });

/** Panics of Rust, Zig and Go, and Java's exceptions: a message, a place, sometimes the calls. */
export function fromPanic(output: string, f: Files, lang: string): Failure | null {
  const text = plain(output);
  let what = "Panic";
  let why = "";
  let frames: Frame[] = [];
  if (lang === "rust") {
    const m =
      /^thread '.*?'(?: \(\d+\))? panicked at (.+?):(\d+):(\d+):\n([\s\S]*?)(?=\nnote: |\nstack backtrace|$(?![\s\S]))/m.exec(
        text,
      );
    if (!m) return null;
    why = m[4].trim();
    frames = [
      { name: "", path: f.path(m[1]) ?? undefined, line: +m[2], column: +m[3] },
      ...[...text.matchAll(/^ +\d+: (.+)\n +at (.+?):(\d+):(\d+)$/gm)]
        .map((x) => ({
          name: x[1].replace(/::h[0-9a-f]{16}$/, ""),
          path: f.path(x[2]) ?? undefined,
          line: +x[3],
          column: +x[4],
        }))
        .filter((x) => x.path),
    ];
    if (frames.length > 1) frames.shift();
  } else if (lang === "zig") {
    const m = /^(?:thread \d+ )?panic: (.+)$/m.exec(text);
    if (!m) return null;
    why = m[1];
    frames = [...text.slice(m.index).matchAll(/^(.+?):(\d+):(\d+): 0x[0-9a-f]+ in (\S+)/gm)]
      .map((x) => ({ name: x[4], path: f.path(x[1]) ?? undefined, line: +x[2], column: +x[3] }))
      .filter((x) => x.path);
  } else if (lang === "go") {
    const m = /^(panic|fatal error): (.+)$/m.exec(text);
    if (!m) return null;
    if (m[1] !== "panic") what = "Fatal error";
    why = m[2].replace(/^runtime error: /, "");
    const own = text.slice(m.index).split(/\n\n/)[1] || "";
    frames = [...own.matchAll(/^(\S.*?)\(.*\)\n\t(.+?):(\d+)/gm)]
      .map((x) => ({ name: x[1], path: f.path(x[2]) ?? undefined, line: +x[3] }))
      .filter((x) => x.path);
  } else {
    const m = /^Exception in thread ".*?" ([\w.$]+)(?:: (.*))?$/m.exec(text);
    if (!m) return null;
    what = m[1].split(".").pop()!;
    why = m[2] || "";
    frames = [...text.slice(m.index).matchAll(/^\s+at (?:[\w.]+\/)?([\w.$<>]+)\((.+?):(\d+)\)$/gm)]
      .map((x) => ({ name: x[1], path: f.path(x[2]) ?? undefined, line: +x[3] }))
      .filter((x) => x.path);
  }
  const at = frames.find((x) => x.path);
  return {
    crash: { what, why, path: at?.path, line: at?.line, frames: frames.filter((x) => x.name) },
    problems: at ? [problem(f, at, why || what, lang)] : [],
  };
}

const sanitizer: Record<string, string> = {
  "heap-buffer-overflow": "Heap buffer overflow",
  "stack-buffer-overflow": "Stack buffer overflow",
  "global-buffer-overflow": "Global buffer overflow",
  "heap-use-after-free": "Use after free",
  "stack-use-after-return": "Use of a local variable after its function returned",
  "stack-use-after-scope": "Use of a variable outside its block",
  "attempting double-free": "Double free",
  "attempting free on address which was not malloc()-ed": "Free of memory that malloc did not give",
  "stack-overflow": "Stack overflow",
  "alloc-dealloc-mismatch": "Mismatched allocation and release",
  "stack-buffer-underflow": "Stack buffer underflow",
  "dynamic-stack-buffer-overflow": "Stack buffer overflow",
  "negative-size-param": "Negative size",
  "memcpy-param-overlap": "Overlapping copy",
  SEGV: "Segmentation fault",
  FPE: "Division by zero",
};
/** AddressSanitizer, LeakSanitizer, UndefinedBehaviorSanitizer and ThreadSanitizer. */
export function fromSanitizer(output: string, f: Files): Failure | null {
  const text = plain(output);
  const calls = (s: string): Frame[] => {
    const out: Frame[] = [];
    for (const l of s.split("\n")) {
      const m = /^\s+#(\d+) (?:0x[0-9a-f]+ in )?(.+?) (\/?[^\s()]+?):(\d+)(?::(\d+))?(?: \(.*)?$/.exec(l);
      if (m)
        out.push({
          name: m[2].replace(/\(.*/, ""),
          path: f.path(m[3]) ?? undefined,
          line: +m[4],
          ...(m[5] ? { column: +m[5] } : {}),
        });
      else if (out.length && !/^\s+#\d/.test(l)) break;
    }
    return out;
  };
  const near = (at: string) => {
    const i = text.indexOf(at);
    return i < 0 ? undefined : calls(text.slice(i + at.length)).find((x) => x.path);
  };
  const place = (x?: Frame) => (x ? ` at ${x.path}:${x.line}` : "");
  let m =
    /ERROR: AddressSanitizer: (attempting double-free|attempting free on address which was not malloc\(\)-ed|[\w-]+)(?:.*?0x([0-9a-f]+))?/.exec(
      text,
    );
  if (m) {
    const body = text.slice(m.index);
    const frames = calls(body);
    const at = frames.find((x) => x.path);
    const access = /^(READ|WRITE) of size (\d+)/m.exec(body);
    const where =
      /is located (\d+) bytes (after|before|inside of|to the right of|to the left of) (\d+)-byte region/.exec(body);
    const variable = /'(\w+)' \(line (\d+)\) <== Memory access at offset \d+ (overflows|underflows|is inside)/.exec(
      body,
    );
    const what = sanitizer[m[1]] || m[1].replaceAll("-", " ").replace(/^./, (c) => c.toUpperCase());
    const did = access
      ? `It ${access[1] === "READ" ? "read" : "wrote"} ${access[2]} ${+access[2] === 1 ? "byte" : "bytes"}`
      : "";
    let why = "";
    if (m[1] === "SEGV")
      why =
        /address points to the zero page/.test(body) || /^0*$/.test(m[2] || "0")
          ? "It used a null pointer."
          : "It used an address that is not its own.";
    else if (m[1] === "stack-overflow") why = `${at?.name || "A function"} called itself until the stack was full.`;
    else if (variable)
      why = `${did} ${variable[3] === "is inside" ? "of" : variable[3] === "underflows" ? "before the start of" : "past the end of"} ${variable[1]}, declared on line ${variable[2]}.`;
    else if (where) {
      const side = /after|right/.test(where[2])
        ? "past the end of"
        : /before|left/.test(where[2])
          ? "before the start of"
          : "inside";
      const gap = +where[1];
      why = `${did || "It touched memory"} ${side === "inside" || !gap ? "" : `${gap} ${gap === 1 ? "byte" : "bytes"} `}${side} a ${where[3]}-byte block allocated${place(near("previously allocated by") ?? near("allocated by"))}${/freed by/.test(body) ? ` and freed${place(near("freed by"))}` : ""}.`;
    } else if (did) why = `${did} it does not own.`;
    return {
      crash: { what, why, path: at?.path, line: at?.line, frames },
      problems: at ? [problem(f, at, `${what}. ${why}`.trim(), "asan", undefined, m[1])] : [],
    };
  }
  if ((m = /ERROR: LeakSanitizer: detected memory leaks/.exec(text))) {
    const leaks = [
      ...text.matchAll(
        /^(?:Direct|Indirect) leak of (\d+) byte\(s\) in (\d+) object\(s\) allocated from:\n((?:\s+#.*\n?)+)/gm,
      ),
    ].map((x) => ({ bytes: +x[1], blocks: +x[2], frames: calls(x[3]) }));
    const bytes = leaks.reduce((n, l) => n + l.bytes, 0);
    const blocks = leaks.reduce((n, l) => n + l.blocks, 0);
    const at = leaks[0]?.frames.find((x) => x.path);
    return {
      crash: {
        what: "Memory leak",
        why: `${bytes.toLocaleString("en")} bytes in ${blocks} ${blocks === 1 ? "block were" : "blocks were"} never freed.`,
        path: at?.path,
        line: at?.line,
        frames: leaks[0]?.frames || [],
      },
      problems: leaks
        .flatMap((l) => {
          const w = l.frames.find((x) => x.path);
          return w
            ? [
                {
                  ...problem(
                    f,
                    w,
                    `Memory leak: ${l.bytes.toLocaleString("en")} bytes allocated here were never freed`,
                    "asan",
                    undefined,
                    "leak",
                  ),
                  severity: "warning" as const,
                },
              ]
            : [];
        })
        .slice(0, 20),
    };
  }
  if ((m = /WARNING: ThreadSanitizer: (.+?) \(pid=\d+\)\n([\s\S]*?)\nSUMMARY/.exec(text))) {
    const sides = [...m[2].matchAll(/^  ((?:Previous |Atomic |As if )?\S.*? by .*?):\n((?:    #.*\n?)+)/gm)].map(
      (x) => ({ what: x[1], frames: calls(x[2]) }),
    );
    const at = sides[0]?.frames.find((x) => x.path);
    const other = sides[1]?.frames.find((x) => x.path);
    const what = m[1].replace(/^./, (c) => c.toUpperCase());
    const act = (s = "") => (/write/i.test(s) ? "writes" : "reads");
    const why =
      at && other
        ? `One thread ${act(sides[0].what)} at ${at.path}:${at.line} while another ${act(sides[1].what)} the same memory at ${other.path}:${other.line}.`
        : "";
    return {
      crash: { what, why, path: at?.path, line: at?.line, frames: sides[0]?.frames || [] },
      problems: at
        ? [
            {
              ...problem(f, at, `${what}. ${why}`.trim(), "tsan", undefined, "data-race"),
              ...(other
                ? {
                    notes: [
                      {
                        message: "The other thread is here",
                        path: other.path,
                        line: other.line,
                        column: other.column || 1,
                      },
                    ],
                  }
                : {}),
            },
          ]
        : [],
    };
  }
  const seen = new Set<string>();
  const ub = [...text.matchAll(/^(\S+?):(\d+):(\d+): runtime error: (.+)$/gm)].flatMap((x) => {
    const path = f.path(x[1]);
    const key = `${path}:${x[2]}:${x[3]}`;
    if (!path || seen.has(key)) return [];
    seen.add(key);
    return [
      {
        ...problem(
          f,
          { name: "", path, line: +x[2], column: f.column(path, +x[2], +x[3], "bytes") },
          x[4].replace(/^./, (c) => c.toUpperCase()),
          "ubsan",
          undefined,
          "undefined-behavior",
        ),
        column: f.column(path, +x[2], +x[3], "bytes"),
      },
    ];
  });
  return ub.length
    ? {
        crash: { what: "Undefined behavior", why: ub[0].message + ".", path: ub[0].path, line: ub[0].line, frames: [] },
        problems: ub.slice(0, 50),
      }
    : null;
}

// The words the server and the client share. Change these with care: every module speaks them.

/** Something open on the reading side of a workspace. */
export type SourceKind = "lesson" | "video" | "site" | "pdf" | "exercise" | "problem" | "topic" | "code" | "notes";
export type Source = {
  id: string;
  kind: SourceKind;
  title: string;
  /** The address, for anything from the web. */
  url?: string;
  /** What it points at inside ocsr: a lesson "computer-systems/linked-structures", a PDF id, an exercise, a problem. */
  ref?: string;
  /** Where the reader left it: scroll, page, seconds. Each kind keeps what it needs. */
  at?: Record<string, any>;
  /** Shown under the title where there is room: an author, a site, "Lesson 4.9". */
  by?: string;
};

export type View = "both" | "read" | "code";
export type Workspace = {
  id: string;
  /** The folder on disk. Sent by the server, never saved. */
  dir?: string;
  name: string;
  created: number;
  opened: number;
  /** Set when this workspace belongs to a topic of the roadmap. */
  topic?: string;
  /** The roadmap path that gives the workspace its color. */
  path?: string;
  sources: Source[];
  active: string | null;
  view: View;
  /** The IDE's own state. Opaque to everything else. */
  ide: { tabs: string[]; active: string | null; panel?: string | null; [k: string]: any };
  /** Pane sizes, as fractions of their container. */
  sizes: Record<string, number>;
};
export type WorkspaceCard = Pick<Workspace, "id" | "name" | "created" | "opened" | "topic" | "path"> & { sources: Pick<Source, "id" | "kind" | "title" | "url">[]; files: string[] };

export type Entry = { name: string; path: string; dir: boolean; size: number; at: number; children?: Entry[]; /** Stands for this many entries that are not listed. */ more?: number };
/** One kept state of a file. `why` says what was about to happen to it, `name` is what the owner called it. */
export type Version = { id: number; path: string; at: number; size: number; added: number; removed: number; why?: string; name?: string; gone?: boolean };

/** Find in files. `to` asks for what each match would become. */
export type Query = { text: string; to?: string; case?: boolean; word?: boolean; regex?: boolean; include?: string; exclude?: string };
/** `text` starts at column `from` of the line; spans count columns from the start of the line, from 0. */
export type FoundLine = { line: number; from: number; text: string; spans: { start: number; end: number; to?: string }[] };
export type Findings = { files: { path: string; lines: FoundLine[] }[]; count: number; /** There were more than are listed. */ cut: boolean };

export type Severity = "error" | "warning" | "info" | "hint";
export type Problem = { path: string; line: number; column: number; endLine?: number; endColumn?: number; severity: Severity; message: string; source: string; code?: string };

export type Lang = "c" | "cpp" | "python" | "rust" | "zig" | "go" | "javascript" | "typescript" | "java" | "bash" | "sql" | "markdown" | "asm" | "make" | "json" | "text";

/* ── The roadmap ─────────────────────────────────────────────────────────── */

export type Path = { id: string; name: string; short: string; code: string; family: string; tagline: string; destination: string; topics: string[] };
export type LessonRef = { ref: string; no: string; title: string };
export type Part = { course: string; courseTitle: string; no: number; title: string; lessons: LessonRef[] };
export type Step = { ref: string; title: string; final?: boolean };
export type Project = { ref: string; title: string; steps: Step[] };
export type ProblemSet = { ref: string; title: string; problems: { ref: string; title: string; level: string }[] };
export type Resource = { title: string; by?: string; use?: string; role: string; type: string; free: boolean; url: string };
export type Topic = {
  id: string; title: string; scope: string; level: string; paths: string[];
  /** Topics you need first, topics that help, and the ones this opens up. */
  needs: string[]; helps: string[]; opens: string[];
  parts: Part[]; projects: Project[]; practice: ProblemSet[]; resources: Resource[]; questions: number;
};
export type Atlas = { built: number; families: { id: string; title: string }[]; paths: Path[]; topics: Record<string, Topic> };

/* ── Lessons, exercises and problems, ready to show ──────────────────────── */

export type Cell = {
  id: string; no: number; lang: string;
  /** "run": runs as written. "part": runs after the cells it needs. "file": a file for later cells. "show": not runnable. */
  mode: "run" | "part" | "file" | "show";
  code: string; file?: string; output?: string; attrs: Record<string, string>;
  /** Ids of the cells that must be in place first, in order. */
  needs?: string[];
  /** Why it cannot run here, when it cannot. */
  why?: string;
};
export type TocItem = { id: string; title: string; depth: number };
export type Question = { id: string; q: string; a: string };
export type Doc = {
  ref: string; kind: "lesson" | "exercise" | "problem"; title: string; no?: string; by?: string;
  course?: string; courseTitle?: string; part?: string; partTitle?: string; summary?: string;
  html: string; toc: TocItem[]; cells: Cell[]; questions: Question[];
  needs: { ref: string; title: string; why?: string }[]; prev?: LessonRef; next?: LessonRef; topics: string[];
};

/* ── Running, recording ──────────────────────────────────────────────────── */

export type RunRequest = {
  /** The file to run, inside the workspace. */
  path: string;
  args?: string; stdin?: string;
  /** Language options: { std: "c17", opt: "-O0", sanitize: true, flags: "-lm" }. */
  options?: Record<string, any>;
};
export type RunState = { id: string; path: string; phase: "building" | "running" | "done"; ok?: boolean; code?: number | null; signal?: string | null; buildMs?: number; runMs?: number; peakKb?: number; message?: string };

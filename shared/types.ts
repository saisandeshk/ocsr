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

export type Entry = { name: string; path: string; dir: boolean; size: number; at: number; children?: Entry[] };

export type Severity = "error" | "warning" | "info" | "hint";
/** `notes` are the places a message refers to ("declared here"); `fixes` are changes that would settle it. */
export type Problem = { path: string; line: number; column: number; endLine?: number; endColumn?: number; severity: Severity; message: string; source: string; code?: string; notes?: { message: string; path?: string; line?: number; column?: number }[]; fixes?: Fix[] };
export type Fix = { title: string; edits: { path: string; line: number; column: number; endLine: number; endColumn: number; text: string }[] };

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
  args?: string;
  /** Standard input. Without it the program reads what is typed. */
  stdin?: string;
  options?: RunOptions;
};
/** `fixed`: the same addresses in every run. */
export type RunOptions = { std?: string; opt?: string; sanitize?: "" | "address" | "thread"; flags?: string; fixed?: boolean };
/** One call that was open when a program stopped. `path` is set for the reader's own files. */
export type Frame = { name: string; path?: string; line?: number; column?: number; values?: { name: string; text: string; null?: boolean }[] };
/** Why a program stopped: "Segmentation fault", "`n` is null.", and where, innermost call first. */
export type Crash = { what: string; why?: string; path?: string; line?: number; frames: Frame[] };
export type RunState = {
  id: string; path: string; lang: string; phase: "building" | "running" | "done";
  /** True when it ran to its end and said all went well (status 0). */
  ok?: boolean; code?: number | null; signal?: string | null;
  /** What happened, in words: "Finished", "Did not build", "Stopped by a segmentation fault". */
  message?: string;
  crash?: Crash; problems?: Problem[];
  /** When it began to run, how long it took, and the most memory it held. `cached`: nothing had to be built. */
  began?: number; buildMs?: number; cached?: boolean; runMs?: number; peakKb?: number;
  /** It stands still until something is typed. */
  waiting?: boolean;
  /** Set while it prints faster than anyone can read: how much so far. */
  flood?: { bytes: number; lines: number };
  /** The files it was built from. */
  files?: string[];
  /** SQL asked for tables that do not exist here, but do in this example database. */
  offer?: "bookshop";
};
export type TerminalInfo = { id: string; name: string; began: number };

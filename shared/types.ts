// The words the server and the client share. Change these with care: every module speaks them.
import type { CourseLink, LinkKind, What } from "./course.ts";
import type { Control, Output } from "./cells.ts";
import type { Place as Spot } from "./pdf.ts";

/** Something open on the reading side of a workspace. */
export type SourceKind =
  | "lesson"
  | "notebook"
  | "video"
  | "site"
  | "pdf"
  | "exercise"
  | "problem"
  | "lab"
  /** A program with one mistake (client/src/features/hunt). */
  | "hunt"
  | "topic"
  | "route"
  | "code"
  | "notes"
  /** Questions about something else that is open (features/quiz). `ref` is which. */
  | "quiz"
  /** An exercise that is being made (features/made). It becomes a problem when it is done. */
  | "making"
  /** A way through the code of the workspace (features/walk). `ref` is which. */
  | "walk"
  /** Never a tab: what goes into the workspace when it is opened (client/src/features/take). */
  | "files";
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
  /** A small picture for its tab, as a data address. Without one, the kind's own icon is shown. */
  icon?: string;
  /** Shown under the title where there is room: an author, a site, "Lesson 4.9". */
  by?: string;
  /** On a route of one's own: the step that this tab was opened for, and which of its links. */
  step?: { key: string; link: string };
  /** The documents this tab showed before, and where the reader was in each, for going back. */
  trail?: { ref: string; at?: Record<string, any> }[];
};

export type View = "both" | "read" | "code";
export type Workspace = {
  id: string;
  /** The folder on disk. Sent by the server, never saved. */
  dir?: string;
  name: string;
  created: number;
  opened: number;
  /** Set when this workspace belongs to a topic of the roadmap, or to a route through it. */
  topic?: string;
  route?: string;
  /** The roadmap path that gives the workspace its color. */
  path?: string;
  /** Set when this is where the labs of a course are worked on: the course. One workspace has all of them, since later ones build on
   *  what was written for earlier ones. */
  labs?: string;
  sources: Source[];
  active: string | null;
  /** Two of the sources that stand beside each other, the first one on the left. The active one is one of them. */
  pair?: [string, string] | null;
  /** Where things that shared a tab were left, by `ref`: turning back to a lesson finds its place. */
  left?: Record<string, Record<string, any>>;
  view: View;
  /** The half that had the keys last. They are there again when you come back. */
  side?: "read" | "code";
  /** The Python that the reader chose for its programs. Without one the desk chooses, by what a program imports. */
  python?: string;
  /** The IDE's own state. Opaque to everything else. */
  ide: { tabs: string[]; active: string | null; panel?: string | null; [k: string]: any };
  /** What the reader folded or unfolded in the rail. */
  folds?: Record<string, boolean>;
  /** Pane sizes, as fractions of their container. */
  sizes: Record<string, number>;
};
/** A workspace in a list: enough to show what is in it, what was being read and which file was open. */
export type WorkspaceCard = Pick<
  Workspace,
  "id" | "name" | "created" | "opened" | "topic" | "route" | "path" | "labs" | "active"
> & {
  sources: Source[];
  files: string[];
  file: string | null;
};

export type Entry = {
  name: string;
  path: string;
  dir: boolean;
  size: number;
  at: number;
  children?: Entry[];
  /** Stands for this many entries that are not listed. */ more?: number;
  /** Stands for this many whose names cannot be shown: a program made them out of whatever was in its memory. */ odd?: number;
  /** A folder whose content is not listed until somebody opens it. */ rest?: boolean;
};
/** One kept state of a file. `why` says what was about to happen to it, `name` is what the owner called it. */
export type Version = {
  id: number;
  path: string;
  at: number;
  size: number;
  added: number;
  removed: number;
  why?: string;
  name?: string;
  gone?: boolean;
};

/** Find in files. `to` asks for what each match would become. */
export type Query = {
  text: string;
  to?: string;
  case?: boolean;
  word?: boolean;
  regex?: boolean;
  include?: string;
  exclude?: string;
};
/** `text` starts at column `from` of the line; spans count columns from the start of the line, from 0. */
export type FoundLine = {
  line: number;
  from: number;
  text: string;
  spans: { start: number; end: number; to?: string }[];
};
export type Findings = {
  files: { path: string; lines: FoundLine[] }[];
  count: number;
  /** There were more than are listed. */ cut: boolean;
};

export type Severity = "error" | "warning" | "info" | "hint";
/** `notes` are the places a message refers to ("declared here"); `fixes` are changes that would settle it. */
export type Problem = {
  path: string;
  line: number;
  column: number;
  endLine?: number;
  endColumn?: number;
  severity: Severity;
  message: string;
  source: string;
  code?: string;
  notes?: { message: string; path?: string; line?: number; column?: number }[];
  fixes?: Fix[];
};
export type Fix = {
  title: string;
  edits: { path: string; line: number; column: number; endLine: number; endColumn: number; text: string }[];
};

export type Lang =
  | "c"
  | "cpp"
  | "python"
  | "rust"
  | "zig"
  | "go"
  | "javascript"
  | "typescript"
  | "java"
  | "bash"
  | "sql"
  | "markdown"
  | "asm"
  | "make"
  | "json"
  | "text";

/* ── The roadmap ─────────────────────────────────────────────────────────── */

export type Path = {
  id: string;
  name: string;
  short: string;
  code: string;
  family: string;
  tagline: string;
  destination: string;
  topics: string[];
};
export type LessonRef = { ref: string; no: string; title: string };
export type Part = { course: string; courseTitle: string; no: number; title: string; lessons: LessonRef[] };
export type Step = { ref: string; title: string; final?: boolean };
export type Project = { ref: string; title: string; steps: Step[] };
export type ProblemSet = { ref: string; title: string; problems: { ref: string; title: string; level: string }[] };
export type Resource = {
  title: string;
  by?: string;
  use?: string;
  role: string;
  type: string;
  free: boolean;
  url: string;
};
export type Topic = {
  id: string;
  title: string;
  scope: string;
  level: string;
  paths: string[];
  /** Topics you need first, topics that help, and the ones this opens up. */
  needs: string[];
  helps: string[];
  opens: string[];
  parts: Part[];
  projects: Project[];
  practice: ProblemSet[];
  resources: Resource[];
  questions: number;
};
/** One thing to do on a route. */
export type RouteStep = {
  kind: "lesson" | "exercise" | "problem" | "link";
  ref: string;
  /** What its progress is kept under: whoever has read a stretch of a lesson has not read the lesson. */ key: string;
  /** The headings between which the route takes the reader through it. Without them it is the whole. */ from?: string;
  until?: string;
  url?: string;
  title: string;
  no?: string;
  by?: string;
  topic: string;
  /** What to do with it, and what to look out for. */ do: string;
  /** On a route of one's own: what it is, and all there is for it, in the order in which one takes it. */ what?: What;
  links?: RouteLink[];
};
/** `url` for anything from the web, else `as` and `ref`: something that the desk has itself. In a book `at` and `to` say from where to
 *  where, since many steps are in one book. */
export type RouteLink = Omit<CourseLink, "url"> & {
  key: string;
  url?: string;
  as?: SourceKind;
  ref?: string;
  at?: Spot;
  to?: Spot;
};
export type RouteStage = {
  /** Of a course: the number of the part. */ no?: string;
  title: string;
  text: string;
  /** What one has made at its end. */ gives: string;
  /** The routes that go on from here, for those who liked this best. */ onto?: string[];
  steps: RouteStep[];
};
/** A way through the map that was put together by hand: a few things from its stations, and something finished after every stage. */
export type Route = {
  id: string;
  title: string;
  /** What someone says who should take it, where that is not its title. */ asked?: string;
  text: string;
  gives: string;
  /** The line whose color it has. */ path: string;
  stages: RouteStage[];
  /** Routes that go on from its end. */ then: string[];
  /** Set for a course of the material: its parts are the stages, and its lessons the steps. */ course?: {
    more: CourseInfo["more"];
  };
  /** Set for a route of one's own: the page it was made from, and when it was last changed. Such a route has no texts, and its
   *  steps have no station. */ own?: { url?: string; changed: number; without: LinkKind[] };
};
/** A route of one's own as the reader has put it together. `left`: what they have left out, which does not come back. `lists`: the
 *  playlists that its recordings come from. `term`: when the course was held. */
export type RouteDraft = {
  title: string;
  url?: string;
  path?: string;
  left?: string[];
  without?: LinkKind[];
  lists?: string[];
  term?: string;
  /** `as`: what the page calls it, where the reader may have named it anew. */
  stages: {
    title: string;
    as?: string;
    steps: { key?: string; title: string; as?: string; no?: string; what?: What; links: Omit<RouteLink, "key">[] }[];
  }[];
};
/** A course of the material from its first lesson to its last, as it was written. */
export type CourseInfo = {
  id: string;
  title: string;
  /** What it is about, in a sentence or two. */ text: string;
  parts: { no: number; title: string; text: string; lessons: LessonRef[] }[];
  /** What it has besides its lessons: about it, and its appendices. */ more: { ref: string; title: string }[];
  labs: LabInfo[];
};
/** A lab of a course: something to build, with a handout and tests, some of them hidden (server/modules/labs). */
export type LabInfo = {
  ref: string;
  /** What the course calls it, "06A", and its program too. */ id: string;
  title: string;
  course: string;
  part: number;
  /** The lesson that opens it. */ lesson?: string;
  /** Code to write, code to mend, a score to reach, or a report with a rubric. */
  kind: "build" | "fix" | "metric" | "open";
  /** It runs on the machine with a graphics card. */ gpu?: boolean;
};
export type Atlas = {
  built: number;
  families: { id: string; title: string }[];
  paths: Path[];
  topics: Record<string, Topic>;
  routes: Route[];
  courses: CourseInfo[];
  /** Which problems train what a lesson teaches, by the lesson. The ones to begin with come first. */
  practice: Record<string, ProblemSet["problems"]>;
};

/* ── Lessons, exercises and problems, ready to show ──────────────────────── */

export type Cell = {
  id: string;
  no: number;
  lang: string;
  /** "run": runs as written. "part": runs after the cells it needs. "file": a file for later cells. "show": not runnable. */
  mode: "run" | "part" | "file" | "show";
  code: string;
  file?: string;
  output?: string;
  attrs: Record<string, string>;
  /** Ids of the cells that must be in place first, in order. */
  needs?: string[];
  /** Why it cannot run here, when it cannot. */
  why?: string;
};
export type TocItem = { id: string; title: string; depth: number };
/** `id` is unique everywhere and opens the question: a document's ref, # and the anchor. `q` and `a` are HTML, like `Doc.html`. */
export type Question = { id: string; q: string; a: string };
/** One run of a program and what it must do: `files` before it (null: must not exist), `expect` after it. What is left out is not checked. */
export type Case = {
  name: string;
  args?: string;
  stdin?: string;
  files?: Record<string, string | null>;
  stdout?: string;
  /** These lines and no others, in any order. */ lines?: string[];
  stderr?: string;
  code?: number;
  expect?: Record<string, string>;
};
/** Self-test for a topic, from the owner's AI Atlas. All HTML, except the title. */
export type Unit = {
  id: string;
  title: string;
  why: string;
  questions: Question[];
  reproduce: string;
  traps: string[];
};
export type Doc = {
  ref: string;
  kind: "lesson" | "exercise" | "problem" | "lab";
  title: string;
  no?: string;
  by?: string;
  course?: string;
  courseTitle?: string;
  part?: string;
  partTitle?: string;
  summary?: string;
  html: string;
  toc: TocItem[];
  cells: Cell[];
  questions: Question[];
  needs: { ref: string; title: string; why?: string }[];
  prev?: LessonRef;
  next?: LessonRef;
  topics: string[];
  /** Whose work it is and under which licence, when it is not the owner's own. */
  credit?: { text: string; url: string };
  /** Problems: Beginner, Intermediate, Advanced or Mastery. */
  level?: string;
  /** What to start from and what checks it. The solution is only at /api/doc/<ref>/solution. */
  files?: { path: string; text: string; role: "starter" | "tests" }[];
  /** What its programs read, by name. POST /api/given/<workspace> puts these files beside them. */
  data?: string[];
  /** Exercises checked by what the program prints. */
  cases?: Case[];
  /** Labs: what kind it is, and whether the desk can run its open tests by itself. */
  lab?: Pick<LabInfo, "kind" | "gpu"> & { tests: boolean };
  /** One that was made for the reader: what it was made from, and what there is about the same already. */
  made?: import("./quiz.ts").About & { also?: { ref: string; title: string }[] };
  /** A notebook from the web. `html` and `toc` are made of its cells in the window, which knows how to clean what strangers wrote. */
  notebook?: {
    page: string;
    /** Where the file is, and what is beside it. */ raw: string;
    /** What the file is called. */ name: string;
    lang: string;
    cells: NotebookCell[];
    /** Programs inside its text, already in color: "python\0print(1)" → HTML. */ colors: Record<string, string>;
    /** What it keeps of its controls, by name, and what the Outputs among them hold. */
    controls?: Record<string, Control>;
    sheets?: Record<string, Output[]>;
  };
};
export type NotebookCell = {
  id: string;
  kind: "code" | "text" | "raw";
  source: string;
  /** Its code in color. */ html?: string;
  n?: number | null;
  outputs?: Output[];
  /** Pictures that came with it: name → what they are called in the store. */ files?: Record<string, string>;
  /** Its author folded the code away. */ hidden?: boolean;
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
/** `fixed`: the same addresses in every run. `db`: SQL runs in a database of its folder, begun from an example ("bookshop") or empty, instead of the workspace's own. */
export type RunOptions = {
  std?: string;
  opt?: string;
  sanitize?: "" | "address" | "thread";
  flags?: string;
  fixed?: boolean;
  db?: "bookshop" | "empty";
  /** SQL files of the same folder that go first, without a word. */ setup?: string[];
  /** A course: run it exactly as its lessons were recorded. The course's Python and environment, the same addresses, no terminal. */ lesson?: string;
  /** What the compiler said goes before what the program prints. */ warnings?: boolean;
  /** Count what each line costs, with this machine's cache or a small one from a textbook. */ count?: "real" | "book";
  /** Show every call it makes to the kernel, while it runs. */ watch?: boolean;
};
/** One call that was open when a program stopped. `path` is set for the reader's own files. */
export type Frame = {
  name: string;
  path?: string;
  line?: number;
  column?: number;
  values?: { name: string; text: string; null?: boolean }[];
};
/** What a line of a Python program made: names, with the shape of what they hold and its type where that is not the usual one.
 *  `given`: what a function was called with; `back`: what it returned. `text`: how the line read when it did. */
export type Shape = {
  line: number;
  text: string;
  kind: "set" | "given" | "back";
  of: [name: string, shape: string, type: string][];
};
/** By file. */
export type Shapes = Record<string, Shape[]>;
/** Why a program stopped: "Segmentation fault", "`n` is null.", and where, innermost call first. */
export type Crash = { what: string; why?: string; path?: string; line?: number; frames: Frame[] };
export type RunState = {
  id: string;
  path: string;
  lang: string;
  phase: "building" | "running" | "done";
  /** True when it ran to its end and said all went well (status 0). */
  ok?: boolean;
  code?: number | null;
  signal?: string | null;
  /** What happened, in words: "Finished", "Did not build", "Stopped by a segmentation fault". */
  message?: string;
  crash?: Crash;
  problems?: Problem[];
  /** When it began to run, how long it took, and the most memory it held. `cached`: nothing had to be built. */
  began?: number;
  buildMs?: number;
  cached?: boolean;
  runMs?: number;
  peakKb?: number;
  /** It stands still until something is typed. */
  waiting?: boolean;
  /** Set while it prints faster than anyone can read: how much so far. */
  flood?: { bytes: number; lines: number };
  /** The files it was built from. */
  files?: string[];
  /** SQL asked for tables that do not exist here, but do in this example database. */
  offer?: "bookshop";
  /** A package it could not find: a Python module, or a package for JavaScript, Rust or Go. `more`: others it lacks as well. */
  missing?: string;
  more?: string[];
  /** For one the desk does not know, and so does not install by itself: the command that does. */
  install?: string;
  /** What a C or C++ program wants and this machine lacks: a header, "-lname", or "-m32" for C for 32-bit machines. `libraryBy`:
   *  what an administrator would type, where the desk cannot get it alone. */
  library?: string;
  libraryBy?: string;
  /** The library that has it, by its name, where the desk knows it. */
  libraryName?: string;
  /** What each line cost, when that was asked for: under this name at /api/cost/. */
  cost?: string;
  /** Its calls to the kernel can be seen: this is the name of the watch. */
  kernel?: string;
  /** What it drew with matplotlib so far. */
  plots?: Plot[];
};
/** A figure: its name under /api/run/:workspace/plots/, and when it was drawn. */
export type Plot = { name: string; at: number };
export type TerminalInfo = { id: string; name: string; began: number };

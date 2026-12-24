// What the debugger says to the window, and the window to the debugger, over /ws/debug/:workspace.
import type { RunRequest } from "./types.ts";

/** A place or a reason to stop. Kept with the workspace, in `ide.debug`. */
export type Point = {
  id: string;
  kind: "line" | "function" | "data" | "exception" | "signal";
  /** For "line": a file of the workspace. */
  path?: string;
  line?: number;
  /** The function, the exception ("throw", "uncaught") or the signal ("SIGUSR1"). */
  name?: string;
  /** For "data": what to watch for changes. `lasting` when it exists for the whole run (a global). */
  expr?: string;
  lasting?: boolean;
  /** Stop only when this is true; from the nth time ("3", "% 10", "== 5"); print this instead of stopping. */
  if?: string;
  hits?: string;
  log?: string;
  off?: boolean;
};
export type PointState = { id: string; ok: boolean; line?: number; hits?: number; why?: string };

/** One row of values. `inside` is there when it is unfolded. */
export type Value = {
  id: string;
  name: string;
  text: string;
  type?: string;
  /** Beside the value: "3 items", "union", "1 owner". */
  note?: string;
  /** What a pointer points at, in short. */
  peek?: string;
  kids?: number;
  inside?: Value[];
  more?: boolean;
  /** The words that name it in the program, for watching and copying. */
  expr?: string;
  /** Where it lives and how large it is; for a pointer, where it points. */
  at?: string;
  size?: number;
  to?: string;
  /** The line that declares it. */
  line?: number;
  file?: string;
  /** `text` is about the value, not the value: "optimized out", "not set yet". */
  remark?: boolean;
  null?: boolean;
  bad?: boolean;
  why?: string;
  changed?: boolean;
  was?: string;
};
/** How someone wants to see a value: unfolded, how many of its parts, as an array of n, in another base. */
export type View = { open?: boolean; count?: number; as?: string; format?: "x" | "t" | "d" | "c" };

export type Frame = {
  level: number;
  name: string;
  mine: boolean;
  /** Inside the workspace. */ path?: string;
  /** Elsewhere on this machine. */ file?: string;
  library?: string;
  line?: number;
  /** The line its function starts on. */ from?: number;
  args?: [string, string][];
};
export type Wait = {
  kind: "lock" | "join" | "condition" | "semaphore" | "barrier" | "input";
  what?: string;
  by?: number;
};
export type Thread = {
  id: number;
  name: string;
  main?: boolean;
  top?: string;
  where?: string;
  path?: string;
  line?: number;
  waits?: Wait;
};
export type Code = {
  name: string | null;
  pc: string;
  rows: { at: string; by: number; text: string; line?: number }[];
  path?: string;
};

/** Everything a stop shows. */
export type Shot = {
  /** Counts stops, so that a late answer about an earlier one can be told apart. */
  n: number;
  /** "Segmentation fault", and a sentence about it. `bad` when something went wrong. */
  title: string;
  detail?: string;
  bad?: boolean;
  thread: number;
  threads: Thread[];
  knot?: number[] | null;
  frame: number;
  frames: Frame[];
  deeper?: boolean;
  language: string;
  locals: Value[];
  returned?: Value;
  watches: Value[];
  /** Only a count while they are folded away. */
  globals: Value[] | number;
  registers?: Value[];
  code?: Code;
};
/** `parts` names the bytes: field or element, where it begins inside the value, how many bytes. Between them lies padding. */
export type Memory = { base: string; size: number; start: string; bytes: string; parts?: [string, number, number][] };

export type Phase = "idle" | "building" | "starting" | "running" | "stopped" | "ended";
export type DebugState = {
  phase: Phase;
  path?: string;
  lang?: string;
  /** How it ended: "Ended normally", "Ended with code 3", "Did not build". */
  title?: string;
  detail?: string;
  bad?: boolean;
  /** While it runs: what it is waiting for. */
  waiting?: "input" | "threads";
  /** What this kind of program can do. */
  can?: {
    data: boolean;
    jump: boolean;
    memory: boolean;
    registers: boolean;
    exceptions: { name: string; label: string }[];
    signals: boolean;
    commands: boolean;
  };
  request?: RunRequest;
};
export type Go = "continue" | "over" | "into" | "out";

/** Window to server. `n` asks for an answer: { re: n, … } or { re: n, error }. */
export type Ask =
  | {
      do: "launch";
      request: RunRequest;
      points: Point[];
      /** Stop at the first line, whatever else there is to stop at; or never there. Left out: there when nothing else would stop it. */ first?: boolean;
      size?: [number, number];
    }
  | { do: "restart" }
  | { do: "stop" }
  | { do: "pause" }
  | { do: "go"; how: Go; thread?: number; instruction?: boolean }
  | { do: "to"; path: string; line: number }
  | { do: "jump"; path: string; line: number }
  | { do: "points"; list: Point[] }
  | { do: "show"; thread?: number; frame?: number; depth?: number }
  /** What the window has open, so that the next stop brings it along. */
  | {
      do: "want";
      views?: Record<string, Record<string, View>>;
      watches?: string[];
      globals?: boolean;
      registers?: boolean;
      code?: boolean;
      library?: boolean;
    }
  | { do: "hover"; expr: string; views?: Record<string, View> }
  | { do: "set"; id: string; value: string }
  | { do: "console"; text: string; views?: Record<string, View> }
  | { do: "memory"; at: string; offset: number; count: number }
  | { do: "source"; file: string }
  | { do: "input"; data: string }
  | { do: "size"; cols: number; rows: number };

/** Server to window. */
export type Tell =
  | { say: "state"; state: DebugState }
  | { say: "shot"; shot: Shot }
  | { say: "points"; list: PointState[] }
  | { say: "out"; data: string; /** Everything so far: clear the screen first. */ all?: boolean }
  | { say: "log"; id?: string; text: string; kind: "log" | "note" | "bad" };

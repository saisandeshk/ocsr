// What a window and the server say to each other while a program is recorded, over /ws/trace/:workspace.
import type { OwnCase } from "../practice.ts";
import type { RunRequest } from "../types.ts";
import type { Program } from "./program.ts";

/** `test`: not the program by itself but one of its tests, by the id its result had. `input`: or a problem's function on this input. */
export type Ask =
  | { do: "record"; request: RunRequest; test?: { id: string; cases?: OwnCase[]; input?: Record<string, unknown> } }
  | { do: "more" }
  | { do: "stop" };

/** Text messages. Binary ones are the recording of a compiled program, whole records at a time (shared/trace/native.ts). */
export type Tell =
  | { say: "building"; path: string }
  /** The recording begins. `sources`: the program's files as they were. */
  | { say: "native"; path: string; program: Program; sources: Record<string, string> }
  | { say: "python"; path: string; sources: Record<string, string> }
  /** Lines for ObjectTimeline.add. */
  | { say: "lines"; text: string }
  /** Nothing more will come. */
  /** `why`: it was ended from outside, in words. */
  | { say: "end"; code: number | null; signal: string | null; why?: string; problem?: string }
  /** There is nothing to show. `log`: what the compiler said. */
  | { say: "failed"; message: string; log?: string };

export const traced = new Set(["c", "cpp", "rust", "zig", "python"]);

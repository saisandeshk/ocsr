// What every debugger must be able to do for a session. gdb, debugpy and Node each have one.
import type { Go, Memory, Point, PointState, Shot, Value, View } from "../../../shared/debug.ts";
import type { Built } from "./build.ts";
import type { Screen } from "./screen.ts";

/** Why the program stopped, before it is put into words. */
export type Why = {
  kind: "start" | "point" | "step" | "pause" | "signal" | "data" | "exception" | "jump";
  thread?: number;
  points?: string[];
  signal?: string;
  address?: string;
  old?: string;
  new?: string;
  name?: string;
  message?: string;
  gone?: boolean;
  /** The function that was stepped out of. */ out?: string;
};
export type Ending = { code: number | null; signal?: string | null };
export type Hooks = {
  stopped(why: Why): void;
  ended(e: Ending): void;
  log(text: string, kind: "log" | "note" | "bad", id?: string): void;
  points(list: PointState[]): void;
};
export type Start = {
  built: Built;
  screen: Screen;
  first: boolean;
  /** A file to read standard input from, instead of the terminal. */ stdin?: string;
  dir: string;
  env: Record<string, string>;
  points: Point[];
  library: boolean;
};
/** Which thread and frame, and what is unfolded there. Views are by function name; "*" is for all of them. */
export type Spot = { thread?: number; frame?: number };
export type Look = Spot & {
  views: Record<string, Record<string, View>>;
  watches: string[];
  globals: boolean;
  registers: boolean;
  code: boolean;
  depth: number;
};
/** A shot as the debugger gives it: absolute paths, no words, nothing marked as changed. `key` names the chosen frame for as long as it lives. */
export type Seen = Omit<Shot, "n" | "title" | "detail" | "bad"> & { key: string; points?: PointState[] };

export interface Engine {
  /** The failure it stops at without being asked: one nobody handles. In C that is a signal, which stops it anyway. */
  always?: string;
  can: NonNullable<import("../../../shared/debug.ts").DebugState["can"]>;
  start(o: Start): Promise<void>;
  points(list: Point[], at: Spot): Promise<PointState[]>;
  go(how: Go, thread?: number, instruction?: boolean): Promise<void>;
  pause(): Promise<void>;
  look(q: Look): Promise<Seen>;
  hover(expr: string, at: Spot, views: Record<string, View>): Promise<Value>;
  set(id: string, value: string, at: Spot): Promise<void>;
  console(text: string, at: Spot, views: Record<string, View>): Promise<{ text?: string; value?: Value }>;
  jump(path: string, line: number, at: Spot): Promise<void>;
  memory(at: string, offset: number, count: number, spot: Spot): Promise<Memory>;
  library(on: boolean): Promise<void>;
  /** The program's process, once there is one. */
  pid(): number | undefined;
  end(): void;
}
export const cannot = (what: string) => () => Promise.reject(new Error(what));

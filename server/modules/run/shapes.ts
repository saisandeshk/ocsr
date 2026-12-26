// What the lines of a Python program made: native/along/ocsr_shapes.py writes it down while the program runs, one line of JSON for each
// thing. This reads what has come since the last time and tells it on, a few times a second at most.
import { closeSync, openSync, readSync, watch, type FSWatcher } from "node:fs";
import { join } from "node:path";
import type { Crash, Shape, Shapes as Told } from "../../../shared/types.ts";
import type { Files } from "./problems.ts";

export type Line = { f: string; l: number } & (
  { k: Shape["kind"]; v: Shape["of"] } | { k: "crash"; v: { name: string; text: string }[] }
);
/** The lines by file, each with what it made last. */
export function gather(lines: Line[], files: Files, to: Told = {}): Told {
  for (const { f, l: line, k: kind, v: of } of lines) {
    const path = kind !== "crash" && files.path(f);
    if (!path) continue;
    const rest = (to[path] ?? []).filter((s) => s.line !== line || s.kind !== kind);
    to[path] = [...rest, { line, text: files.line(path, line).trim(), kind, of } as Shape];
  }
  return to;
}
/** A program that makes new shapes for ever is not listened to for ever. */
const MOST = 4 << 20;

export class Shapes {
  /** All of them, for a window that comes later. */
  all: Told = {};
  private at = 0;
  private rest = "";
  private crash: (Line & { k: "crash" })[] = [];
  private timer?: NodeJS.Timeout;
  private file: string;
  private files: Files;
  private tell: (more: Told) => void;
  private watch: FSWatcher;
  /** `room`: a folder of this run alone. `own`: the workspace, whose files are looked at. */
  constructor(room: string, own: string, files: Files, tell: (more: Told) => void) {
    this.file = join(room, "shapes.jsonl");
    this.files = files;
    this.tell = tell;
    this.env = { OCSR_SHAPES: this.file, OCSR_SHAPES_OF: own };
    // What follows within a moment comes along.
    this.watch = watch(room, (_, f) => f === "shapes.jsonl" && (this.timer ??= setTimeout(() => this.look(), 120)));
    this.watch.on("error", () => {});
  }
  env: Record<string, string>;
  end() {
    this.watch.close();
    this.look();
  }
  look() {
    clearTimeout(this.timer);
    this.timer = undefined;
    const lines = this.lines();
    this.crash.push(...lines.filter((l) => l.k === "crash"));
    const more = gather(lines, this.files);
    if (!Object.keys(more).length) return;
    gather(lines, this.files, this.all);
    this.tell(more);
  }
  private lines(): Line[] {
    let text = this.rest;
    try {
      const f = openSync(this.file, "r");
      const b = Buffer.alloc(256 << 10);
      for (let n; this.at < MOST && (n = readSync(f, b, 0, b.length, this.at)); this.at += n)
        text += b.toString("latin1", 0, n);
      closeSync(f);
    } catch {
      return []; // nothing was written yet
    }
    const lines = text.split("\n");
    this.rest = lines.pop()!;
    return lines.flatMap((l) => {
      try {
        return [JSON.parse(Buffer.from(l, "latin1").toString()) as Line];
      } catch {
        return []; // two processes wrote at once
      }
    });
  }
  /** Beside each call that led to the end stand the names on its line, with the shapes that met there. */
  explain(crash: Crash) {
    for (const c of this.crash) {
      const path = this.files.path(c.f);
      const frame = crash.frames.find((f) => f.path === path && f.line === c.l);
      if (frame) frame.values = c.v;
    }
  }
}

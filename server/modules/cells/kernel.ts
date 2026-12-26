// The Python that runs the cells of one file: starting it, talking to it, and how it ended. What it says is explained in
// native/cells/ocsr_cells/wire.py.
import { spawn, type ChildProcess } from "node:child_process";
import { join } from "node:path";
import type { Readable, Writable } from "node:stream";
import { StringDecoder } from "node:string_decoder";
import { cache, root } from "../../config.ts";
import { CALM, launch, PATH, type Report } from "../run/guard.ts";
import { dirname } from "node:path";

export type Ears = {
  text(err: boolean, text: string): void;
  /** Everything else it says: `t` tells what it is. */
  say(m: any): void;
  end(r: Report | null, code: number): void;
};

const READS = 8; // ms; then the others get their turn

export class Kernel {
  pid = 0;
  exe = "";
  private p: ChildProcess;
  private ears: Ears;
  private stops = 0;
  private parts: Buffer[] = [];
  private reading = 0;
  private heard = 0;
  /** The pipe that waits, with what Node has read of it already. */ private held: Readable | null = null;
  private decoders = [new StringDecoder("utf8"), new StringDecoder("utf8")];

  static async start(python: string, o: { dir: string; workspace: string; at: string }, ears: Ears) {
    const how = await launch(python, [join(root, "native/cells/start.py")], {
      dir: o.dir,
      env: {
        PATH: `${dirname(python)}:${PATH}`,
        ...CALM,
        OCSR_WORKSPACE: o.workspace,
        OCSR_CELLS_CACHE: join(cache, "cells", "python"),
        // Bars and tables are drawn as wide as this: nobody can ask a window that is not there.
        COLUMNS: "88",
        LINES: "40",
        ...(/\/\.?venv\/bin\//.test(python) ? { VIRTUAL_ENV: dirname(dirname(python)) } : {}),
      },
    });
    return new Kernel(how, o.at, ears);
  }
  private constructor(how: Awaited<ReturnType<typeof launch>>, cwd: string, ears: Ears) {
    this.ears = ears;
    this.p = spawn(how.file, how.args, {
      cwd,
      env: how.env,
      detached: true,
      stdio: ["ignore", "pipe", "pipe", "pipe", "pipe"],
    });
    let over = false;
    const end = (code: number) => {
      if (over) return;
      over = true;
      ears.end(how.report(), code);
    };
    this.p.on("error", () => end(127));
    // A program it left behind may hold the pipes for a moment longer: what was printed is read, then it is over.
    this.p.on("exit", (code) => setTimeout(() => end(code ?? -1), 300));
    this.p.on("close", (code) => end(code ?? -1));
    this.in.on("error", () => {});
    this.listen(this.p.stdout!, (b) => this.text(false, b));
    this.listen(this.p.stderr!, (b) => this.text(true, b));
    this.listen(this.p.stdio[4] as Readable, (b) => this.lines(b));
  }
  private get in() {
    return this.p.stdio[3] as Writable;
  }
  private listen(s: Readable, f: (b: Buffer) => void) {
    s.on("error", () => {});
    s.on("data", (b: Buffer) => {
      // Python says nothing new before the last has been read: what another pipe holds back came before this.
      if (this.held !== s) while (this.held?.read());
      // A flood would take the whole event loop. After 8ms without a pause the program waits for 8ms.
      const now = performance.now();
      if (now - this.heard > 2) this.reading = now;
      f(b);
      this.heard = performance.now();
      if (this.heard - this.reading < READS || this.held) return;
      this.held = s.pause();
      setTimeout(() => {
        this.held = null;
        this.reading = performance.now();
        s.resume();
      }, READS);
    });
  }
  private text(err: boolean, b: Buffer) {
    const text = this.decoders[Number(err)].write(b);
    if (text) this.ears.text(err, text);
  }
  private lines(b: Buffer) {
    let from = 0;
    for (let to = b.indexOf(10); to >= 0; to = b.indexOf(10, from)) {
      const line = Buffer.concat([...this.parts, b.subarray(from, to)]).toString();
      this.parts = [];
      from = to + 1;
      this.ears.say(JSON.parse(line));
    }
    if (from < b.length) this.parts.push(b.subarray(from));
  }
  send(m: object) {
    this.in.write(JSON.stringify(m) + "\n");
  }
  /** Python counts the interrupts too: one that was meant for the cell before must not hit this one. */
  run(m: object) {
    this.send({ do: "run", ...m, stops: this.stops });
  }
  /** Somebody moved a control. */
  turn(m: object) {
    this.send({ do: "turn", ...m, stops: this.stops });
  }
  /** To the whole group: a program that a cell started stops as well. */
  interrupt() {
    if (!this.pid) return;
    this.stops++;
    try {
      process.kill(-this.pid, "SIGINT");
    } catch {}
  }
  /** Ends it with everything it started. The guard asks nicely first, and waits less than half a second. */
  end() {
    if (this.p.exitCode === null && this.p.signalCode === null) this.p.kill("SIGTERM");
  }
}

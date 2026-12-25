// Shows what a program asks of the kernel. It starts and ends like any run (server/modules/run); here is what stands between it and
// the kernel, and the socket on which the windows of a workspace hear about its calls while it runs.
import { randomUUID } from "node:crypto";
import { join } from "node:path";
import { gzipSync } from "node:zlib";
import type { WebSocket } from "ws";
import type { News, Watched } from "../../../shared/kernel.ts";
import type { App } from "../../app.ts";
import { Fail } from "../../http.ts";
import type { Libs } from "../../libs.ts";
import type { Tools } from "../../tools.ts";
import { manPage } from "../lsp/docs.ts";
import type { Report } from "../run/guard.ts";
import type { Workspaces } from "../workspaces.ts";
import { Reader } from "./reader.ts";
import { Stacks } from "./stacks.ts";
import { pipe, strace, watched, type Bar } from "./strace.ts";

type Program = {
  file: string;
  args: string[];
  /** What it is told it is called. */ name?: string;
  workspace: string;
  path: string;
  lang: string;
  cwd: string;
  dir: string;
  /** Which of 0, 1 and 2 are a terminal. */ terminal: boolean[];
  /** What it gets on top of the desk's own environment. */ env?: Record<string, string>;
};
export type Watching = {
  id: string;
  file: string;
  args: string[];
  env: Record<string, string>;
  /** Once it has ended, by whatever way: all of its calls have been read. */ done(): Promise<void>;
  /** The guard saw how strace ended. This is how the program did. */ report(r: Report | null): Report | null;
};
/** What the panel asks before anything has run: why nothing can be watched, or that strace is fetched first. */
export type Able = { say?: string; gets?: true };
const says: Record<Bar, string> = {
  missing: "Watching a program needs strace, which is not on this machine.",
  forbidden:
    "This machine does not let one program watch another, as is usual in containers: there it takes the capability SYS_PTRACE.",
};
const codes: Record<string, number> = { SI_KERNEL: 128, SI_USER: 0, SI_TKILL: -6, BUS_ADRALN: 1, BUS_ADRERR: 2 };

type Seat = { ws: WebSocket; behind?: boolean };
type Room = { seats: Set<Seat>; run?: Watched; reader?: Reader };
/** What a window may have waiting for it before it is told everything at once later. */
const MUCH = 8 << 20;

export class Kernel {
  private app: App;
  private rooms = new Map<string, Room>();
  constructor(app: App) {
    this.app = app;
  }
  private room(id: string) {
    let r = this.rooms.get(id);
    if (!r) this.rooms.set(id, (r = { seats: new Set() }));
    return r;
  }
  async able(): Promise<Able> {
    const s = await strace();
    if (typeof s !== "string") return {};
    return s === "missing" && this.app.use<Libs>("libs").able ? { gets: true } : { say: says[s] };
  }
  /** A program as it is to be started for watching. `say`: something has to be fetched first. */
  async wrap(p: Program, say: (text: string) => void): Promise<Watching> {
    let s = await strace();
    if (s === "missing") {
      const libs = this.app.use<Libs>("libs");
      if (!libs.able) throw new Fail(400, says.missing);
      say("Getting strace");
      await libs.add(":strace");
      s = await strace();
    }
    if (typeof s === "string") throw new Fail(400, says[s]);
    const id = randomUUID().slice(0, 12);
    const native = ["c", "cpp", "asm", "rust", "zig", "go"].includes(p.lang);
    const stacks = new Stacks(p.dir, p.cwd, native ? p.file : "");
    const reader = new Reader(stacks, {
      name: p.path
        .split("/")
        .pop()!
        .replace(native ? /\.\w+$/ : /^$/, ""),
      script: !native,
      given: [0, 1, 2].map((n) => (p.terminal[n] ? "/dev/tty" : "")),
      busy: ["go", "javascript", "typescript", "java"].includes(p.lang),
    });
    const room = this.room(p.workspace);
    const run: Watched = { id, path: p.path, lang: p.lang, dir: p.cwd, done: false };
    let timer: NodeJS.Timeout | undefined;
    const tell = () => {
      clearTimeout(timer);
      timer = undefined;
      const news = reader.flush();
      if (room.run?.id !== id || !news) return 0;
      this.send(room, news);
      return news.calls.length;
    };
    let wait = 40;
    const from = await pipe(id, (d) => {
      reader.feed(d);
      // The more there is, the longer it takes to draw. Nobody reads two thousand calls in a tenth of a second.
      timer ??= setTimeout(() => (wait = Math.min(700, 90 + tell() / 4)), wait);
    });
    room.run = run;
    room.reader = reader;
    this.send(room, { run, all: true, ...reader.whole() });
    const env = { ...(process.env as Record<string, string>), ...p.env };
    const how = watched(s, from.path, p.file, p.args, env, p.name);
    return {
      id,
      ...how,
      env: { ...p.env, ...how.env },
      done: async () => {
        await from.end();
        reader.end();
        tell();
        run.done = true;
        if (room.run === run) this.send(room, { run, ...EMPTY, sum: reader.whole().sum });
      },
      report: (r) => {
        if (!r) return r;
        const { fault } = reader;
        const own = fault?.place ?? [];
        // A stack that strace did not follow to its end was too deep.
        const deep = own.length > 120;
        const at = parseInt(fault?.addr ?? "0", 16) || 0;
        return {
          ...r,
          peakKb: r.why === "memory" ? r.peakKb : 0, // otherwise it is mostly what strace needed
          sicode: codes[fault?.code ?? ""] ?? (/MAPERR|INTDIV/.test(fault?.code ?? "") ? 1 : 2),
          addr: at.toString(16),
          ...(own.length
            ? {
                where: {
                  frames: own.map(([path, line, name], depth) => ({
                    name: name || "?",
                    file: join(p.dir, path),
                    line,
                    depth,
                    values: [],
                  })),
                  depth: own.length,
                  more: deep,
                  sp: deep ? at : 0,
                  stackEnd: null,
                },
              }
            : {}),
        };
      },
    };
  }

  /* ── The windows ───────────────────────────────────────────────────────── */

  private send(room: Room, news: News) {
    let body: string | Buffer | undefined;
    for (const seat of room.seats) {
      if (seat.behind || seat.ws.bufferedAmount > MUCH) {
        seat.behind = seat.ws.bufferedAmount > MUCH / 8;
        if (seat.behind) continue;
        this.greet(room, seat);
      } else seat.ws.send((body ??= packed(news)));
    }
  }
  private greet(room: Room, seat: Seat) {
    seat.ws.send(packed({ run: room.run, all: true, ...room.reader!.whole() }));
  }
  join(workspace: string, ws: WebSocket) {
    const room = this.room(workspace);
    const seat: Seat = { ws };
    room.seats.add(seat);
    ws.on("close", () => room.seats.delete(seat));
    if (room.reader) this.greet(room, seat);
    else ws.send("{}");
  }
}
const EMPTY = { calls: [], gone: [], procs: [], folds: [], places: [0, []] as [number, []], lines: [] };
/** Large pieces take less time on the way than packing them does. */
const packed = (news: News) => {
  const s = JSON.stringify(news);
  return s.length > 20_000 ? gzipSync(s, { level: 1 }) : s;
};

export default function (app: App) {
  const kernel = new Kernel(app);
  const tools = app.use<Tools>("tools");
  app.offer("kernel", kernel);
  app.route("GET", "/api/kernel", () => kernel.able());
  app.route("GET", "/api/kernel/manual/:name", (c) => manPage({ tools }, c.params.name));
  app.socket("/ws/kernel/:workspace", (ws, c) => {
    try {
      app.use<Workspaces>("workspaces").dir(c.params.workspace);
    } catch {
      return ws.close();
    }
    kernel.join(c.params.workspace, ws);
  });
}

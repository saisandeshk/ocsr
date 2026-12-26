// The server's end of the one line that a window has (shared/voices.ts). For every voice on it the module that is meant gets something
// that behaves like the WebSocket it would have got.
import { EventEmitter } from "node:events";
import type { WebSocket } from "ws";
import { type Control, Voices } from "../shared/voices.ts";
import type { Http } from "./http.ts";

const ALL = "/ws/all";
class Voice extends EventEmitter {
  readyState = 1;
  private id: number;
  private all: Voices;
  private real: WebSocket;
  private left: () => void;
  constructor(id: number, all: Voices, real: WebSocket, left: () => void) {
    super();
    this.id = id;
    this.all = all;
    this.real = real;
    this.left = left;
  }
  get bufferedAmount() {
    return this.all.behind(this.id) + this.real.bufferedAmount;
  }
  send(data: string | Uint8Array) {
    if (this.readyState === 1) this.all.say(this.id, data);
  }
  close(code = 1000, reason = "") {
    if (this.readyState !== 1) return;
    this.all.end(this.id, code, reason);
    this.end();
  }
  terminate() {
    this.close(1006);
  }
  /** Whether anybody is there is asked once for all of them, below. */
  ping() {
    setImmediate(() => this.readyState === 1 && this.emit("pong"));
  }
  end() {
    if (this.readyState !== 1) return;
    this.readyState = 3;
    this.left();
    setImmediate(() => this.emit("close"));
  }
}

export function voices(http: Http) {
  const lines = new Map<WebSocket, boolean>();
  http.socket(ALL, (real, { req }) => {
    lines.set(real, true);
    const here = new Map<number, Voice>();
    const wire = {
      send: (b: Uint8Array) => real.send(b, () => all.go()),
      get bufferedAmount() {
        return real.bufferedAmount;
      },
      get readyState() {
        return real.readyState;
      },
    };
    const all: Voices = new Voices(wire, (id, data, end) => {
      if (id && end) {
        here.get(id)?.end();
        return all.forget(id);
      }
      if (id) return void here.get(id)?.emit("message", typeof data === "string" ? data : Buffer.from(data.buffer));
      const m: Control = JSON.parse(String(data));
      if ("ask" in m) all.tell({ here: 1 });
      else if ("open" in m && m.open > 0 && !here.has(m.open)) {
        const v = new Voice(m.open, all, real, () => here.delete(m.open));
        here.set(m.open, v);
        const path = String(m.path);
        if (path.startsWith(ALL) || !http.speak(v as unknown as WebSocket, req, path)) v.close(1006);
      }
    });
    real.on("message", (b: Buffer) => {
      try {
        all.take(new Uint8Array(b));
      } catch (e) {
        console.error(e);
      }
    });
    real.on("pong", () => lines.set(real, true));
    real.on("close", () => {
      lines.delete(real);
      here.forEach((v) => v.end());
    });
  });
  // A laptop that was closed says nothing any more, and nobody says so either.
  setInterval(() => {
    for (const [ws, alive] of lines) {
      if (!alive) ws.terminate();
      lines.set(ws, false);
      if (alive) ws.ping();
    }
  }, 20_000).unref();
}

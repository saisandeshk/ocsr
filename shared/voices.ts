// Many conversations over one connection: the terminal, the run, the language servers and the rest of a window. A browser opens its
// WebSockets to one machine strictly one after another, each two or three ways there and back, and after a break it would have to do so
// again. The two ends are client/src/core/line.ts and server/voices.ts; to those who speak each voice looks like a WebSocket.
//
// A message is cut into pieces that take turns, so that a key that is pressed does not wait behind a megabyte. Every piece begins with
// the number of its voice (four bytes) and what it is (one byte). Voice 0 belongs to the line itself.
export type Control =
  | { open: number; path: string }
  /** Is anybody there? */
  | { ask: 1 }
  | { here: 1 };

const PIECE = 16 << 10;
/** So much may wait in the socket. The rest waits here, where it still can let others go first. */
const ENOUGH = 128 << 10;
const TEXT = 1;
const LAST = 2;
/** The voice has nothing more to say. In the piece stands why. */
const END = 4;
export type End = { code: number; reason: string };
const utf8 = new TextEncoder();
const text = new TextDecoder("utf-8", { ignoreBOM: true });

type Wire = { send: (b: Uint8Array<ArrayBuffer>) => unknown; bufferedAmount: number; readyState: number };
export class Voices {
  private wire: Wire;
  private hear: (id: number, data: string | Uint8Array<ArrayBuffer>, end: boolean) => void;
  private waiting = new Map<number, Uint8Array<ArrayBuffer>[]>();
  private half = new Map<number, Uint8Array[]>();
  private timer?: ReturnType<typeof setTimeout>;
  constructor(wire: Wire, hear: Voices["hear"]) {
    this.wire = wire;
    this.hear = hear;
  }
  say(id: number, data: string | ArrayBuffer | Uint8Array, end = false) {
    const b = typeof data === "string" ? utf8.encode(data) : data instanceof ArrayBuffer ? new Uint8Array(data) : data;
    const queue = this.waiting.get(id) ?? [];
    this.waiting.set(id, queue);
    for (let i = 0; i < b.length || !i; i += PIECE) {
      const part = b.subarray(i, i + PIECE);
      const out = new Uint8Array(5 + part.length);
      new DataView(out.buffer).setUint32(0, id);
      out[4] = (typeof data === "string" ? TEXT : 0) | (i + PIECE >= b.length ? LAST : 0) | (end ? END : 0);
      out.set(part, 5);
      queue.push(out);
    }
    this.go();
  }
  tell(m: Control) {
    this.say(0, JSON.stringify(m));
  }
  /** After all that this voice has said. */
  end(id: number, code = 1000, reason = "") {
    this.say(id, JSON.stringify({ code, reason } satisfies End), true);
  }
  /** What still waits here of this voice. */
  behind(id: number) {
    return (this.waiting.get(id)?.length ?? 0) * PIECE;
  }
  forget(id: number) {
    this.waiting.delete(id);
    this.half.delete(id);
  }
  /** Sends what there is room for, a piece of everyone in turn. */
  go = () => {
    clearTimeout(this.timer);
    while (this.waiting.size && this.wire.readyState === 1) {
      if (this.wire.bufferedAmount > ENOUGH) return void (this.timer = setTimeout(this.go, 8));
      const [id, queue] = this.waiting.entries().next().value!;
      this.waiting.delete(id);
      this.wire.send(queue.shift()!);
      if (queue.length) this.waiting.set(id, queue);
    }
  };
  /** A piece has come. */
  take(b: Uint8Array<ArrayBuffer>) {
    if (b.length < 5) return;
    const id = new DataView(b.buffer, b.byteOffset).getUint32(0);
    const parts = [...(this.half.get(id) ?? []), b.subarray(5)];
    if (!(b[4] & LAST)) return void this.half.set(id, parts);
    this.half.delete(id);
    const all = new Uint8Array(parts.reduce((n, p) => n + p.length, 0));
    let at = 0;
    for (const p of parts) {
      all.set(p, at);
      at += p.length;
    }
    this.hear(id, b[4] & TEXT ? text.decode(all) : all, !!(b[4] & END));
  }
}

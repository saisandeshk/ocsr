// The way between a window and a desk that is far away, as the app's tunnel is (app/door.js): whoever knocks is let in at once, but
// it takes a way there and back until the desk has opened too, and all share one line of a certain width. It can stand still, and
// it can be gone.
import { connect, createServer, type Socket } from "node:net";

/** `away`: milliseconds there and back. `wide`: Mbit in a second. `rests`, `gone`: [how often, for how long], in milliseconds. */
export type Kind = { away: number; wide: number; rests?: [number, number]; gone?: [number, number] };
export const kinds = {
  here: { away: 0, wide: 10_000 },
  campus: { away: 5, wide: 100 },
  home: { away: 60, wide: 20 },
  train: { away: 200, wide: 2, rests: [9000, 1200] },
  broken: { away: 60, wide: 20, gone: [40_000, 20_000] },
} satisfies Record<string, Kind>;

const PIECE = 16 << 10;
/** So much may lie on the way for one connection. Then its sender waits, as with a channel of SSH. */
const ROOM = 1 << 20;
/** The app hears nothing for so long, and gives a connection up. */
const NOTICED = 12_000;
/** Whoever knocks while there is no way waits at the door for so long. */
const PATIENT = 10_000;

/** One direction. Whoever has something to send gets their turn, piece by piece. */
class Way {
  kind: Kind;
  still = false;
  bytes = 0;
  private queues = new Map<object, { data: Buffer; done: () => void }[]>();
  private coming: { at: number; done: () => void }[] = [];
  private free = 0;
  private busy = false;
  constructor(kind: Kind) {
    this.kind = kind;
  }
  /** `done` is called when it has arrived. */
  send(who: object, data: Buffer, done: () => void) {
    const queue = this.queues.get(who) ?? [];
    this.queues.set(who, queue);
    for (let i = 0; i < data.length || !i; i += PIECE) {
      const last = i + PIECE >= data.length;
      queue.push({ data: data.subarray(i, i + PIECE), done: last ? done : () => {} });
    }
    this.next();
  }
  forget(who: object) {
    this.queues.delete(who);
  }
  go() {
    this.still = false;
    this.arrive();
    this.next();
  }
  private next() {
    while (!this.busy && !this.still) {
      const [who, queue] = this.queues.entries().next().value ?? [];
      if (!who || !queue) return;
      this.queues.delete(who);
      const { data, done } = queue.shift()!;
      if (queue.length) this.queues.set(who, queue);
      const now = performance.now();
      this.bytes += data.length;
      this.free = Math.max(this.free, now) + (data.length * 8) / (this.kind.wide * 1000);
      const at = this.free + this.kind.away / 2;
      this.coming.push({ at, done });
      if (this.coming.length === 1) this.expect();
      if (this.free - now < 1) continue;
      this.busy = true;
      setTimeout(() => {
        this.busy = false;
        this.next();
      }, this.free - now);
    }
  }
  /** In the order in which it was sent, whatever the clock does. */
  private arrive() {
    while (!this.still && this.coming.length && this.coming[0].at <= performance.now()) this.coming.shift()!.done();
    if (!this.still) this.expect();
  }
  private timer?: NodeJS.Timeout;
  private expect() {
    clearTimeout(this.timer);
    if (this.coming.length)
      this.timer = setTimeout(() => this.arrive(), Math.ceil(this.coming[0].at - performance.now()));
  }
}

export async function line(to: number, name: keyof typeof kinds | Kind) {
  let kind: Kind = typeof name === "string" ? kinds[name] : name;
  const up = new Way(kind);
  const down = new Way(kind);
  const all = new Set<Socket>();
  const waiting = new Set<() => void>();
  let gone = false;
  let dropped = false;
  let opened = 0;

  function pipe(from: Socket, into: Socket, way: Way) {
    let lies = 0;
    from.on("data", (d: Buffer) => {
      lies += d.length;
      if (lies > ROOM) from.pause();
      way.send(from, d, () => {
        lies -= d.length;
        if (lies <= ROOM) from.resume();
        if (!into.destroyed) into.write(d);
      });
    });
    from.on("end", () => way.send(from, Buffer.alloc(0), () => into.end()));
    from.on("close", () => {
      if (!from.readableEnded) way.forget(from);
      way.send(from, Buffer.alloc(0), () => (from.readableEnded ? into.destroySoon() : into.destroy()));
    });
  }
  const server = createServer({ allowHalfOpen: true, noDelay: true }, (a) => {
    all.add(a);
    a.on("error", () => {});
    a.on("close", () => all.delete(a));
    a.pause();
    const come = () => {
      waiting.delete(come);
      if (a.destroyed) return;
      opened++;
      up.send({}, Buffer.alloc(100), () => {
        const b = connect({ port: to, host: "127.0.0.1", allowHalfOpen: true, noDelay: true });
        all.add(b);
        b.on("error", () => a.destroy());
        b.on("close", () => all.delete(b));
        b.once("connect", () =>
          down.send({}, Buffer.alloc(100), () => {
            pipe(a, b, up);
            pipe(b, a, down);
            a.resume();
          }),
        );
      });
    };
    if (dropped) return void a.resetAndDestroy();
    if (!gone) return come();
    waiting.add(come);
    setTimeout(() => waiting.has(come) && (waiting.delete(come), a.resetAndDestroy()), PATIENT).unref();
  });
  await new Promise<void>((done) => server.listen(0, "127.0.0.1", done));

  const timers = new Set<NodeJS.Timeout>();
  const later = (f: () => void, ms: number) => {
    const t = setTimeout(() => (timers.delete(t), f()), ms);
    timers.add(t);
  };
  /** Nothing gets through for a while, and then all of it. */
  function rest(ms: number) {
    up.still = down.still = true;
    later(() => !gone && (up.go(), down.go()), ms);
  }
  /** The network is away. When that takes long, the connection is given up, and made anew when it is back. */
  function away(ms: number) {
    up.still = down.still = true;
    if (ms <= NOTICED) return rest(ms);
    later(() => {
      gone = true;
      all.forEach((s) => s.resetAndDestroy());
    }, NOTICED);
    // Making it anew: TCP, the keys of SSH, signing in, and the question whether it is the right desk.
    later(
      () => {
        gone = false;
        up.go();
        down.go();
        waiting.forEach((f) => f());
      },
      ms + 8 * kind.away,
    );
  }
  let rhythm: NodeJS.Timeout[] = [];
  function set(to: keyof typeof kinds | Kind) {
    kind = up.kind = down.kind = typeof to === "string" ? kinds[to] : to;
    rhythm.forEach(clearInterval);
    rhythm = [];
    if (kind.rests) rhythm.push(setInterval(rest, kind.rests[0], kind.rests[1]));
    if (kind.gone) rhythm.push(setInterval(away, kind.gone[0], kind.gone[1]));
  }
  set(kind);
  return {
    base: `http://127.0.0.1:${(server.address() as { port: number }).port}`,
    set,
    rest,
    away,
    /** Until it is mended there is nobody at all, and that is known at once. */
    drop() {
      dropped = true;
      all.forEach((s) => s.resetAndDestroy());
    },
    mend() {
      dropped = false;
    },
    /** What has gone over it so far. */
    get sent() {
      return { up: up.bytes, down: down.bytes, opened };
    },
    close() {
      rhythm.forEach(clearInterval);
      timers.forEach(clearTimeout);
      all.forEach((s) => s.destroy());
      server.close();
    },
  };
}
export type Line = Awaited<ReturnType<typeof line>>;

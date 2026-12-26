// The laptop's end of the tunnel: a port on 127.0.0.1 that stays the same for years, because a browser keeps what it remembers by
// address. It outlives the connection behind it. While that is being made anew, who knocks waits a moment instead of being sent away.
import { createServer } from "node:net";

/** @typedef {{ open: (port: number, socket?: string) => Promise<import("node:stream").Duplex>, full?: boolean, sock?: import("node:net").Socket }} Through */

/** So that whoever is on the other end knows at once. A socket that has said goodbye cannot be reset, and would stay for good. */
const cut = (/** @type {import("node:net").Socket} */ s) => (s.writableEnded ? s.destroy() : s.resetAndDestroy());

const SPARE = 4;
/** `spare`: connections to the desk that nobody has asked for yet, and what is done when one of them ends; `opening`: how many come.
 *  @typedef {{ way: Through, port: number, socket: string, spare: { c: import("node:stream").Duplex, gone: () => void }[], opening: number }} To */

export class Door {
  port = 0;
  /** @type {import("node:net").Server | null} */
  #server = null;
  /** @type {To | null} */
  #to = null;
  /** The same, before the desk there has shown that it is ours. @type {To | null} */
  #next = null;
  #patient = false;
  /** Someone came for nothing: the desk is not where it was. */
  missed = () => {};
  /** Everyone who has come in, and those of them who still wait. @type {Set<import("node:net").Socket>} */
  #in = new Set();
  /** @type {Set<import("node:net").Socket>} */
  #waiting = new Set();

  /** Listens there, unless somebody else does. @returns {Promise<boolean>} */
  async at(/** @type {number} */ port) {
    if (this.#server && this.port === port) return true;
    await this.close();
    const server = createServer({ allowHalfOpen: true, noDelay: true }, (s) => this.#come(s));
    return new Promise((done) => {
      server.once("error", () => done(false));
      server.listen({ port, host: "127.0.0.1", exclusive: true }, () => {
        this.#server = server.on("error", () => {});
        this.port = port;
        done(true);
      });
    });
  }
  #there(/** @type {Through} */ way, /** @type {number} */ port, /** @type {string} */ socket) {
    const had = [this.#to, this.#next].find((t) => t && t.way === way && t.port === port && t.socket === socket);
    return had ?? { way, port, socket, spare: [], opening: 0 };
  }
  /** It will most likely lead there in a moment. Nobody gets through before `lead`. */
  ahead(/** @type {Through} */ way, /** @type {number} */ port, socket = "") {
    this.#fill((this.#next = this.#there(way, port, socket)));
  }
  lead(/** @type {Through} */ way, /** @type {number} */ port, socket = "") {
    this.#to = this.#there(way, port, socket);
    this.#next = null;
    this.#fill(this.#to);
    for (const s of this.#waiting) void this.#pass(s);
    this.#waiting.clear();
  }
  /** To open a connection takes a way there and back before the first word can go out on it. So there are always a few that are open
   *  already. */
  #fill(/** @type {To} */ to) {
    if (to.spare.length || to.opening) return;
    to.opening = SPARE;
    for (let n = 0; n < SPARE; n++)
      to.way
        .open(to.port, to.socket)
        .then(
          (c) => {
            if (to !== this.#to && to !== this.#next) return void c.destroy();
            const gone = () => {
              to.spare = to.spare.filter((x) => x.c !== c);
              c.destroy();
            };
            to.spare.push({ c, gone });
            // The desk says nothing before it is asked. What comes is a goodbye, and that is only heard by whoever listens.
            c.on("error", () => {});
            c.once("end", gone).once("close", gone).resume();
          },
          () => {},
        )
        .finally(() => to.opening--);
  }
  /** The way has ended. `patient`: there will soon be another. */
  shut(/** @type {boolean} */ patient) {
    for (const to of [this.#to, this.#next]) to?.spare.forEach(({ c }) => c.destroy());
    this.#to = this.#next = null;
    this.#patient = patient;
    for (const s of this.#in) if (!patient || !this.#waiting.has(s)) cut(s);
  }
  async close() {
    this.shut(false);
    const server = this.#server;
    this.#server = null;
    this.port = 0;
    if (server) await new Promise((done) => server.close(done));
  }

  #come(/** @type {import("node:net").Socket} */ s) {
    this.#in.add(s);
    s.on("error", () => {});
    s.once("close", () => {
      this.#in.delete(s);
      this.#waiting.delete(s);
    });
    if (this.#to) void this.#pass(s);
    else if (this.#patient) {
      this.#waiting.add(s);
      setTimeout(() => this.#waiting.has(s) && cut(s), 10_000).unref();
    } else cut(s);
  }
  async #pass(/** @type {import("node:net").Socket} */ s) {
    const to = /** @type {To} */ (this.#to),
      { way } = to,
      one = to.spare.shift();
    if (one) one.c.off("end", one.gone).off("close", one.gone);
    const there = one?.c ?? (await way.open(to.port, to.socket).catch(() => null));
    this.#fill(to);
    if (!there) return (cut(s), this.missed());
    if (s.destroyed) return void there.destroy();
    there.on("error", () => {});
    there.pipe(s);
    // What is sent waits here while the connection is full, not in it, so that everyone gets their turn.
    s.on("data", (d) => {
      const ok = there.write(d);
      if (ok && !way.full) return;
      s.pause();
      if (!ok) there.once("drain", () => s.resume());
      else way.sock?.once("drain", () => s.resume());
    });
    s.on("end", () => there.end());
    s.once("close", () => there.destroy());
    there.once("close", () => s.writableEnded || s.destroy());
  }
}

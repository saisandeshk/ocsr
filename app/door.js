// The laptop's end of the tunnel: a port on 127.0.0.1 that stays the same for years, because a browser keeps what it remembers by
// address. It outlives the connection behind it. While that is being made anew, who knocks waits a moment instead of being sent away.
import { createServer } from "node:net";

/** @typedef {{ open: (port: number, socket?: string) => Promise<import("node:stream").Duplex>, full?: boolean, sock?: import("node:net").Socket }} Through */

/** So that whoever is on the other end knows at once. A socket that has said goodbye cannot be reset, and would stay for good. */
const cut = (/** @type {import("node:net").Socket} */ s) => (s.writableEnded ? s.destroy() : s.resetAndDestroy());

export class Door {
  port = 0;
  /** @type {import("node:net").Server | null} */
  #server = null;
  /** @type {{ way: Through, port: number, socket: string } | null} */
  #to = null;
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
  lead(/** @type {Through} */ way, /** @type {number} */ port, socket = "") {
    this.#to = { way, port, socket };
    for (const s of this.#waiting) void this.#pass(s);
    this.#waiting.clear();
  }
  /** The way has ended. `patient`: there will soon be another. */
  shut(/** @type {boolean} */ patient) {
    this.#to = null;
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
    const { way, port, socket } = /** @type {{ way: Through, port: number, socket: string }} */ (this.#to),
      there = await way.open(port, socket).catch(() => null);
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

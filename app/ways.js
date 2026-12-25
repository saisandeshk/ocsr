// The other ways to a machine, for those who need them: this computer itself, a Linux inside Windows (WSL), and the system's own ssh
// where ~/.ssh/config asks for something that only it can do. Each does what Ssh in ssh.js does: open, run, doubt, end, and "gone".
import { spawn } from "node:child_process";
import { EventEmitter } from "node:events";
import { existsSync } from "node:fs";
import { connect, createServer } from "node:net";
import { join } from "node:path";
import { own, Trouble } from "./hosts.js";
import { why } from "./ssh.js";

/** @import { Place, Address } from "./hosts.js" */
/** @import { How } from "./ssh.js" */

// An AppImage tells its children to use its own libraries, which are not theirs.
const { LD_LIBRARY_PATH: _, ...env } = process.env;
const start = (/** @type {string} */ program, /** @type {string[]} */ args) =>
  spawn(program, args, { env, windowsHide: true, stdio: ["ignore", "pipe", "pipe"] });
const windows = (/** @type {string[]} */ ...path) => join(process.env.SystemRoot || "C:\\Windows", "System32", ...path);

class Way extends EventEmitter {
  /** @type {Set<import("node:child_process").ChildProcess>} */
  children = new Set();
  over = false;
  full = false;
  constructor(/** @type {string} */ h) {
    super();
    this.h = h;
  }
  /** How to run a line of shell there. @returns {[string, string[]]} */
  shell(/** @type {string} */ line) {
    return ["bash", ["-c", line]];
  }
  doubt() {}
  /** @returns {Promise<import("node:stream").Duplex>} */
  open(/** @type {number} */ port) {
    return new Promise((done, fail) => {
      const s = connect({ host: "127.0.0.1", port, noDelay: true }, () => done(s)).on("error", fail);
    });
  }
  /** @param {string} line @param {{ hear?: (said: string, where: "out" | "err") => void, ms?: number }} [o] @returns {Promise<{ code: number, out: string, err: string }>} */
  run(line, { hear, ms = 30_000 } = {}) {
    return new Promise((done) => {
      const p = this.keep(...this.shell(line)),
        said = { code: -1, out: "", err: "" },
        late = setTimeout(() => p.kill(), ms);
      for (const [k, s] of /** @type {const} */ ([
        ["out", p.stdout],
        ["err", p.stderr],
      ]))
        s.setEncoding("utf8").on("data", (d) => {
          said[k] += d.replaceAll("\0", ""); // wsl.exe itself speaks in 16 bits
          hear?.(d, k);
        });
      p.on("error", (e) => (said.err += e.message));
      p.on("close", (code) => {
        clearTimeout(late);
        done({ ...said, code: code ?? -1 });
      });
    });
  }
  /** Starts a program that ends with the way. */
  keep(/** @type {string} */ program, /** @type {string[]} */ args) {
    const p = start(program, args);
    this.children.add(p);
    p.once("close", () => this.children.delete(p));
    return p;
  }
  lose(/** @type {Trouble} */ e) {
    if (this.over) return;
    this.end();
    this.emit("gone", e);
  }
  end() {
    this.over = true;
    this.children.forEach((p) => p.kill());
  }
}

/** Windows shares the ports of its Linux, and ends that Linux when nothing in it is held. */
class Wsl extends Way {
  constructor(/** @type {string} */ name) {
    super(name);
    this.keep(...this.shell("~/.local/bin/ocsr _hold")).once("close", () =>
      setTimeout(() => this.lose(why(name, "")), 1000),
    );
  }
  /** @returns {[string, string[]]} */
  shell(line) {
    return [windows("wsl.exe"), ["-d", this.h, "--exec", "bash", "-lc", line]];
  }
}
export const near = (/** @type {Address} */ a) => (a.kind === "wsl" ? new Wsl(a.name) : new Way(a.called));

/* ── The system's ssh ────────────────────────────────────────────────────── */

const programs =
  process.platform === "win32"
    ? [windows("OpenSSH", "ssh.exe"), "C:\\Program Files\\Git\\usr\\bin\\ssh.exe"]
    : ["/usr/bin/ssh"];

class System extends Way {
  /** @type {Map<number, Promise<number>>} */
  #through = new Map();
  constructor(/** @type {Place} */ place, /** @type {How} */ o) {
    super(place.called);
    const set = (/** @type {Record<string, string | number>} */ all) =>
      Object.entries(all).flatMap(([k, v]) => ["-o", `${k}=${v}`]);
    this.args = [
      ...["-i", join(o.dir, "key"), ...(place.to.endsWith(":" + place.port) ? ["-p", String(place.port)] : [])],
      // Nothing in the reader's own settings may turn this into something else (a shared connection, a command of its own).
      ...set({ ControlMaster: "no", ControlPath: "none", RemoteCommand: "none", RequestTTY: "no", LogLevel: "ERROR" }),
      ...set({ BatchMode: "yes", ConnectTimeout: 8, ServerAliveInterval: 4, ServerAliveCountMax: 2 }),
      ...set({ GlobalKnownHostsFile: `"${own(o.dir)}" /etc/ssh/ssh_known_hosts`, ExitOnForwardFailure: "yes" }),
      ...(o.ask ? [] : set({ IdentitiesOnly: "yes" })),
    ];
    this.to = ["--", /@/.test(place.to) ? `${place.user}@${place.name}` : place.name];
  }
  /** @returns {[string, string[]]} */
  shell(line) {
    return [programs.find(existsSync) ?? "ssh", [...this.args, ...this.to, line]];
  }
  /** It listens on a port of its own; that port is this laptop's, and leads there. */
  async open(/** @type {number} */ port) {
    if (!this.#through.has(port)) this.#through.set(port, this.#lead(port));
    return super.open(await this.#through.get(port));
  }
  async #lead(/** @type {number} */ port) {
    const at = await free(),
      [program] = this.shell(""),
      p = this.keep(program, [...this.args, "-N", "-L", `127.0.0.1:${at}:127.0.0.1:${port}`, ...this.to]);
    let said = "";
    p.stderr.on("data", (d) => (said += d));
    p.once("close", () => this.lose(why(this.h, said)));
    while (!this.over) {
      const s = await super.open(at).catch(() => null);
      if (s) return (s.destroy(), at);
      await new Promise((r) => setTimeout(r, 60));
    }
    throw why(this.h, said);
  }
}
const free = () =>
  /** @type {Promise<number>} */ (
    new Promise((done) => {
      const s = createServer().listen(0, "127.0.0.1", () => {
        const { port } = /** @type {import("node:net").AddressInfo} */ (s.address());
        s.close(() => done(port));
      });
    })
  );
/** It cannot ask anything in our window, so the reader's own keys have to do. */
export async function system(/** @type {Place} */ place, /** @type {How} */ o) {
  const way = new System(place, o),
    { code, err } = await way.run("true");
  if (!code) return (o.found?.(), way);
  const e = why(place.called, err),
    by = `ssh ${way.to[1]}`;
  if (o.ask && /^(key|host)$/.test(e.code))
    throw new Trouble(
      e.code,
      `Your settings in ~/.ssh/config lead to ${place.called} another way, where ocsr cannot ask for a password. Set up a key for it, so that “${by}” gets in without one.`,
    );
  throw e;
}

// The way to the machine: opens it, notices when it is gone, and opens it again, for as long as the app runs. Nobody has to do
// anything for that. A person is asked only once, when a machine is new: for the password there.
//
// What it knows lies in the one folder of ocsr on this laptop (folder.js), as the scripts wrote it: a laptop that one of them has
// set up works here at once.
import { createHmac, randomBytes } from "node:crypto";
import { EventEmitter } from "node:events";
import { existsSync, mkdirSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import http from "node:http";
import { connect } from "node:net";
import { hostname, networkInterfaces } from "node:os";
import { join } from "node:path";
import ssh2 from "ssh2";
import { Door } from "./door.js";
import { get, put, read, save } from "./folder.js";
import { address, Known, resolve, Trouble } from "./hosts.js";
import { clean, enter, Ssh } from "./ssh.js";
import { near, system } from "./ways.js";

/** @import { Address } from "./hosts.js" */
/** @import { Adding, Ask, Machine, Status, Step } from "../shared/link.ts" */
/** @typedef {Ssh | ReturnType<typeof near>} Way */
/** The way that is open, or about to be. @typedef {{ name: string, way?: Way, since: number, stop: AbortController }} Now */
/** @typedef {Adding & { ask?: Ask, reply?: (words: string[] | null) => void, stop: AbortController }} New */

const OCSR = "~/.local/bin/ocsr";
// As the README says it. Whoever has the code there already keeps it.
const SETUP =
  "bash -c 'command -v git >/dev/null || { echo git is missing on this machine. Install it, then try again.; exit 3; }; " +
  "[ -x ~/ocsr-code/ocsr ] || git clone --quiet https://github.com/saisandeshk/ocsr ~/ocsr-code && exec ~/ocsr-code/ocsr'";
const wait = (/** @type {number} */ ms) => new Promise((r) => setTimeout(r, ms));
const gaveUp = () => new Trouble("given up", "");
const lines = (/** @type {string} */ said) =>
  clean(said, 1e5)
    .split("\n")
    .map((l) => l.trim())
    .filter(Boolean);
/** The last thing it said, which with `ocsr` is what went wrong and what to do about it. */
const last = (/** @type {string} */ said) =>
  lines(
    clean(said, 1e5)
      .split(/\n\s*\n/)
      .pop() ?? "",
  )
    .join(" ")
    .slice(0, 300);

/** What the machine says about its desk. */
function learn(/** @type {string} */ said) {
  const of = (/** @type {string} */ k) =>
    new RegExp(`^${k} (\\S+)\\r?$`, "m").exec(/^ocsr-laptop 1\r?$[^]*/m.exec(said)?.[0] ?? "")?.[1] ?? "";
  const port = Number(of("port")),
    key = of("key"),
    name = of("name")
      .replace(/[^\w.-]/g, "")
      .replace(/^\.+/, "");
  // Where nobody else on that machine can listen. A desk from before has only its port.
  const socket = /^\/[^\0-\x1f]{1,102}$/.exec(of("socket"))?.[0] ?? "";
  return port > 0 && port < 65536 && /^[\w.~+/=-]{8,200}$/.test(key) && name
    ? { port: String(port), key, name, socket }
    : null;
}
/** Is it our desk that answers? While it is away, anyone on a shared machine could listen in its place. So it is not told the key,
 *  but has to show that it knows it. `port`: the desk's own, on its machine. 200: yes; 401: a desk with another key; 426: one from
 *  before this question; 0: somebody else; -1: whoever it is says nothing. Fails when nobody is there.
 *  @param {() => Promise<import("node:stream").Duplex>} open @param {number} port @param {string} key @returns {Promise<number>} */
async function meet(open, port, key) {
  const word = randomBytes(16).toString("hex"),
    s = await open();
  return new Promise((done, fail) => {
    setTimeout(() => (done(-1), s.destroy()), 5000).unref();
    const to = { path: "/health?prove=" + word, headers: { host: `127.0.0.1:${port}`, connection: "close" } };
    http
      .get({ ...to, createConnection: () => s }, (r) => {
        let said = "";
        r.setEncoding("utf8").on("data", (d) => (said += d).length > 1000 && r.destroy());
        r.once("close", () => {
          const proof = createHmac("sha256", key).update(`desk ${port} ${word}`).digest("hex");
          const is = /"app":"ocsr"/.test(said) && (/"proof":"(\w+)"/.exec(said)?.[1] ?? "none");
          done(!is ? 0 : is === "none" ? 426 : is === proof ? 200 : 401);
        });
      })
      .on("error", fail);
  });
}
const knock = (
  /** @type {Pick<Way, "open">} */ way,
  /** @type {number} */ port,
  /** @type {string} */ key,
  socket = "",
) =>
  Promise.race([
    meet(() => way.open(port, socket), port, key).catch(() => 0),
    /** @type {Promise<number>} */ (new Promise((done) => setTimeout(done, 5000, -1).unref())),
  ]);
/** The same on a port of this laptop. */
const here = (/** @type {number} */ local, /** @type {number} */ port, /** @type {string} */ key) =>
  meet(async () => connect(local, "127.0.0.1"), port, key);
/** Is it our own desk that answers there, through somebody else's tunnel? */
const ours = (/** @type {number} */ local, /** @type {number} */ port, /** @type {string} */ key) =>
  here(local, port, key).then(
    (is) => is === 200,
    () => false,
  );
const older = (/** @type {string} */ h) =>
  `The desk on ${h} is older than this app. It takes about a minute to bring it up to date, and what runs there is stopped.`;
/** An address as it is written down. */
function written(/** @type {string} */ to) {
  try {
    return address(to).to;
  } catch {
    return "";
  }
}
const networks = () => JSON.stringify(Object.values(networkInterfaces()).map((all) => all?.map((a) => a.address)));

export class Link extends EventEmitter {
  /** @type {{ origin: string, key: string } | null} */
  config = null;
  /** The desk's port on its machine. */
  #port = 0;
  /** A person has said that an old desk may be brought up to date. */
  #agreed = false;
  /** @type {Status} */
  #is = { state: "none" };
  /** @type {New | null} */
  #adding = null;
  #door = new Door();
  /** Goes up when what is going on is no longer wanted. */
  #turn = 0;
  /** @type {Now | null} */
  #now = null;
  /** Someone has just opened the app, or asked: then a desk that is not running is started. */
  #wanted = false;
  /** Which start of the machine the desk was last seen in. */
  #boot = "";
  #wake = (/** @type {boolean} */ _asked) => {};
  #networks = networks();
  /** @type {NodeJS.Timeout | undefined} */
  #watch;

  constructor(/** @type {string} */ dir) {
    super();
    this.dir = dir;
  }
  get status() {
    const a = this.#adding;
    if (!a) return this.#is;
    const { ask, reply: _, stop: __, ...add } = a;
    if (a.failed || a.waits) return { ...this.#is, add };
    return /** @type {Status} */ ({ state: ask ? "asking" : "connecting", name: a.called, ask, add });
  }

  /* ── What the window and main.js may ask ───────────────────────────────── */

  /** Opens the way to the machine in use. Called again, it follows when that is another one by now. */
  start() {
    this.#wanted = true;
    // A cable, another Wi-Fi, the VPN: whatever was open before may be dead, and whatever failed may work now.
    this.#watch ??= setInterval(() => {
      const now = networks();
      if (now === this.#networks) return;
      this.#networks = now;
      this.retry();
    }, 2000).unref();
    if (this.#now && this.#now.name === get(this.#settings, "use")) this.retry(true);
    else void this.#keep();
  }
  /** Who answers at the desk's address, for the page of the window: 200, 401 when the key is another one, else 0. */
  async knock() {
    if (!this.config) return 0;
    const asked = here(Number(new URL(this.config.origin).port), this.#port, this.config.key);
    asked.catch(() => {});
    const is = await Promise.race([asked, this.#shown()]);
    if (is < 0) throw new Error("Nobody answers");
    return is === 426 ? 0 : is;
  }
  /** The way that is open began with this very question. Whoever asks right after that, or already before, gets its answer, and does
   *  not wait for another way there and back. @returns {Promise<number>} */
  #shown() {
    if (this.#is.state === "up" && Date.now() - this.#proven < 4000) return Promise.resolve(200);
    return new Promise((done) => {
      const look = () => {
        if (this.#is.state === "connecting") return;
        this.off("status", look);
        if (this.#is.state === "up") done(200);
      };
      this.on("status", look);
      setTimeout(() => this.off("status", look), 20_000).unref();
      if (this.#is.state === "down") look();
    });
  }
  /** When the desk has last shown that it knows the key. */
  #proven = 0;
  /** `asked`: by a person, and not only because the window came to the front. */
  retry(asked = false) {
    // Unless they are at it already, and typing.
    if (asked && this.#is.offer === "again") return void (this.#adding || this.add(this.#is.to ?? ""));
    if (asked) {
      this.#wanted = true;
      if (this.#is.offer === "renew") this.#agreed = true;
      if (this.#is.state === "down") this.#tell({ state: "connecting" });
    }
    const n = this.#now;
    if (n?.way) n.way.doubt();
    // An attempt from before the VPN was there would go on trying the old network.
    else if (n && Date.now() - n.since > 1500) n.stop.abort();
    this.#wake(asked);
  }
  /** `outside`: the address came from a link. When there is a machine already, somebody has to say yes to a new one first. */
  add(/** @type {string} */ to, outside = false) {
    // The line that installs ocsr is pasted again for a newer version: then the machine is known.
    const m = outside && this.machines().find((m) => m.to === written(to));
    if (m && !m.used) return this.use(m.name);
    if (m && this.#is.offer !== "again") return this.retry(true);
    this.#drop();
    const a = (this.#adding = {
      ...{ to: to.trim(), called: "", near: false, done: [], sets: false, said: [] },
      ...{ waits: outside && !m && this.#is.state !== "none", stop: new AbortController() },
    });
    this.#say();
    if (!a.waits) void this.#add(a);
  }
  /** The machine there was set up anew: what we know about the old one is forgotten, and it is a new one. */
  anew(/** @type {string} */ to) {
    if (written(to)) new Known(this.dir, resolve(address(to))).forget();
    this.add(to);
  }
  answer(/** @type {string[] | null} */ words) {
    if (!words) this.#drop();
    else this.#adding?.reply?.(words);
    this.#say();
  }
  /** @returns {Machine[]} */
  machines() {
    const all = join(this.dir, "machines");
    if (!existsSync(all)) return [];
    return readdirSync(all)
      .filter((name) => /^[\w-][\w.-]*$/.test(name) && get(join(all, name), "to"))
      .map((name) => ({ name, to: get(join(all, name), "to"), used: name === get(this.#settings, "use") }));
  }
  use(/** @type {string} */ name) {
    if (!this.machines().some((m) => m.name === name)) return;
    this.#drop();
    put(this.#settings, "use", name);
    this.#wanted = true;
    void this.#keep();
  }
  /** The machine forgets this laptop's key too, when it can be reached. */
  async forget(/** @type {string} */ name) {
    const m = this.machines().find((m) => m.name === name);
    if (!m) return;
    const now = this.#now?.name === name ? this.#now : null,
      at = now?.way,
      a = address(m.to);
    if (now) now.way = undefined; // it has one more thing to do
    rmSync(this.#file(name), { force: true });
    if (m.used) {
      put(this.#settings, "use", "");
      void this.#keep();
    } else this.#say();
    const bye = async () => {
      if (a.kind !== "ssh") return at?.end();
      const way = at ?? (await this.#reach(a, AbortSignal.timeout(6000))),
        [, pub] = read(join(this.dir, "key.pub")).split(" ");
      if (/^[\w+/=]+$/.test(pub)) await way.run(`${OCSR} _forget '${pub}'`, { ms: 5000 }).catch(() => {});
      way.end();
    };
    await bye().catch(() => {});
    if (a.kind === "ssh") new Known(this.dir, resolve(a)).forget();
  }
  /** Closes everything. */
  async stop() {
    clearInterval(this.#watch);
    this.#watch = undefined;
    this.#drop();
    this.#leave();
    await this.#door.close();
    if (this.#is.state !== "none") this.#tell({ state: "off" });
  }

  /* ── Telling ───────────────────────────────────────────────────────────── */

  get #settings() {
    return join(this.dir, "settings");
  }
  #file = (/** @type {string} */ name) => join(this.dir, "machines", name);
  #say() {
    this.emit("status", this.status);
  }
  #tell(/** @type {Partial<Status> & Pick<Status, "state">} */ s) {
    const name = this.#now?.name,
      is = /** @type {Status} */ ({ ...(name ? { name, to: get(this.#file(name), "to") } : {}), ...s });
    if (JSON.stringify(is) === JSON.stringify(this.#is)) return;
    if (is.state !== this.#is.state || is.text) this.#log(`${name ?? ""} ${is.state} ${is.text ?? ""}`);
    this.#is = is;
    if (is.state !== "none") save(join(this.dir, "state"), `${is.state} ${is.text ?? ""}\n`);
    if (is.state === "down") this.#door.shut(false);
    this.#say();
  }
  #set(/** @type {number} */ local, /** @type {number} */ port, /** @type {string} */ key) {
    const origin = `http://127.0.0.1:${local}`;
    this.#port = port;
    if (this.config?.origin === origin && this.config.key === key) return;
    this.config = local ? { origin, key } : null;
    this.emit("config", this.config);
  }
  /** For whoever has to find out what went wrong. Never what a person has typed. */
  #log = (/** @type {string} */ line) => {
    const file = join(this.dir, "link.log");
    try {
      mkdirSync(this.dir, { recursive: true });
      const long = (statSync(file, { throwIfNoEntry: false })?.size ?? 0) > 200_000;
      writeFileSync(file, `${new Date().toISOString()} ${clean(line)}\n`, { flag: long ? "w" : "a", mode: 0o600 });
    } catch {} // a full disk is no reason not to open the desk
  };

  /* ── Keeping it open ───────────────────────────────────────────────────── */

  #leave() {
    this.#turn++;
    this.#now?.stop.abort();
    this.#now?.way?.end();
    this.#now = null;
    this.#wake(true);
  }
  /** Waits, unless something happens. `long`: only a person cuts it short. */
  #rest(/** @type {number} */ ms, long = false) {
    return new Promise((done) => {
      const t = setTimeout(done, ms);
      this.#wake = (asked) => {
        if (long && !asked) return;
        clearTimeout(t);
        done(0);
      };
    });
  }
  async #keep(/** @type {Way | undefined} */ way = undefined) {
    this.#leave();
    const turn = this.#turn,
      name = get(this.#settings, "use");
    if (!this.machines().some((m) => m.used)) {
      way?.end();
      await this.#door.close();
      this.#set(0, 0, "");
      return this.#tell({ state: "none" });
    }
    let pause = 1;
    for (; turn === this.#turn; way = undefined) {
      const now = (this.#now = { name, way, since: Date.now(), stop: new AbortController() });
      if (this.#is.state !== "down" || this.#is.name !== name) this.#tell({ state: "connecting" });
      const was = Date.now();
      /** @type {Trouble} */
      const e = await this.#hold(name, now, turn).then(gaveUp, (e) =>
        e instanceof Trouble ? e : new Trouble("lost", `The connection to ${name} ended.`),
      );
      now.stop.abort();
      now.way?.end();
      now.way = undefined;
      if (turn !== this.#turn) return;
      this.#log(`${name}: ${e.code} ${e.message}`);
      // It was open until now, or someone wants it to begin again: no need to alarm anybody yet.
      if (this.#is.state === "up" || e.code === "given up") {
        this.#door.shut(true);
        if (this.#is.state === "up") this.#tell({ state: "connecting" });
        pause = 1;
        await wait(Math.max(0, 300 - (Date.now() - was)));
        continue;
      }
      // Asking over and over with a key that is refused could get this laptop locked out.
      const long = /^(key|host|changed)/.test(e.code);
      this.#tell({ state: "down", text: e.message, ...(long || e.code === "missing" ? { offer: "again" } : {}) });
      await this.#rest(long ? 60_000 : pause * 1000, long);
      pause = Math.min(4, pause + 1);
    }
  }
  /** One connection, from its beginning to its end. Always ends with a Trouble. @returns {Promise<never>} */
  async #hold(/** @type {string} */ name, /** @type {Now} */ now, /** @type {number} */ turn) {
    const file = this.#file(name),
      a = address(get(file, "to")),
      direct = a.kind !== "ssh"; // then there is no tunnel: the desk's port is this laptop's
    let port = Number(get(file, "port")),
      key = get(file, "key"),
      socket = get(file, "socket"),
      learned = direct || !!socket;
    const local = () => (direct ? port : Number(get(file, "local")) || port),
      door = this.#door,
      still = () => {
        if (turn !== this.#turn) throw gaveUp();
      };
    if (direct) await door.close();
    else if (!(await this.#open(file, port, key))) return this.#borrow(local(), port, key, still);
    still();
    // The window may knock at once: whoever is early waits behind the door.
    this.#set(local(), port, key);
    door.shut(this.#is.state !== "down");

    const way = (now.way ??= await this.#reach(a, now.stop.signal));
    /** @type {Promise<never>} */
    const lost = new Promise((_, fail) => {
      way.once("gone", fail);
      now.stop.signal.addEventListener("abort", () => fail(gaveUp()));
    });
    lost.catch(() => {});
    const within = /** @template T @param {Promise<T>} p @returns {Promise<T>} */ (p) => Promise.race([p, lost]);

    const ask = async (/** @type {boolean} */ start) => {
      const said = await within(this.#hello(way, start ? "" : "--still", a.called));
      learned = true;
      if (said.socket !== socket) put(file, "socket", (socket = said.socket));
      if (said.port === String(port) && said.key === key) return false;
      put(file, "port", said.port);
      put(file, "key", said.key);
      if (direct) put(file, "local", said.port);
      [port, key] = [Number(said.port), said.key];
      this.#set(local(), port, key);
      return true;
    };
    let missing = 0,
      silent = 0,
      sorry = "";
    door.missed = () => missing || this.#wake(false);
    if (!direct) door.ahead(way, port, socket);
    for (;;) {
      const is = await within(knock(way, port, key, socket));
      still();
      if (is === 200) {
        this.#proven = Date.now();
        door.lead(way, port, socket);
        this.#set(local(), port, key);
        if (this.#is.state !== "up") {
          this.#tell({ state: "up" });
          void this.#boots(way).then((id) => (this.#boot = id));
        }
        this.#wanted = false;
        missing = silent = 0;
        // A laptop that was set up before there was a socket hears of it once. The next connections go there.
        if (!learned) {
          await within(ask(false).catch(() => (learned = true)));
          if (socket) continue;
        }
        await within(this.#rest(3000));
        continue;
      }
      if (is < 0) {
        // The machine is there and the desk has the line, but no time for it.
        if (++silent === 3) this.#tell({ state: "down", text: `The desk on ${name} is busy and does not answer yet.` });
        continue;
      }
      if (is === 426) {
        if (this.#agreed) {
          this.#agreed = false;
          this.#tell({ state: "connecting", text: `Bringing the desk on ${name} up to date.` });
          const sad = await within(
            this.#renew(way, name).then(
              () => null,
              (/** @type {Error} */ e) => e.message,
            ),
          );
          if (sad === null) {
            await ask(true);
            continue;
          }
          sorry = sad;
        }
        this.#tell({ state: "down", text: sorry || older(name), offer: "renew" });
        await within(this.#rest(3000));
        continue;
      }
      missing++;
      // A desk that stops while we are here was stopped on purpose, or is being updated: it is left alone. But a machine that
      // has been started again since has only lost it.
      if (this.#boot && !this.#wanted && missing === 1) {
        const id = await within(this.#boots(way));
        if (id && id !== this.#boot) this.#wanted = true;
      }
      if (this.#wanted) {
        this.#wanted = false;
        this.#tell({ state: "connecting", text: `Starting your desk on ${name}.` });
        await ask(true);
        missing = 0;
        continue;
      }
      // It may have moved to another port, or have another key.
      if (missing <= 3 || missing % 10 === 0) if (await ask(false)) continue;
      if (missing === 3) this.#tell({ state: "down", text: `Your desk is not running on ${name}.`, offer: "start" });
      await within(this.#rest(1500));
    }
  }
  #reach(/** @type {Address} */ a, /** @type {AbortSignal} */ signal, more = {}) {
    if (a.kind !== "ssh") return Promise.resolve(near(a));
    const place = resolve(a),
      o = { dir: this.dir, key: read(join(this.dir, "key")), signal, log: this.#log, ...more };
    return place.more || get(this.#settings, "ssh") === "system" ? system(place, o) : enter(place, o);
  }
  /** Which start of the machine this is. */
  async #boots(/** @type {Way} */ way) {
    return (await way.run("cat /proc/sys/kernel/random/boot_id").catch(() => null))?.out.trim() ?? "";
  }
  /** Our desk is already here, through the tunnel of a browser's window. When that one closes, it is our turn. @returns {Promise<never>} */
  async #borrow(
    /** @type {number} */ local,
    /** @type {number} */ port,
    /** @type {string} */ key,
    /** @type {() => void} */ still,
  ) {
    for (;;) {
      still();
      this.#set(local, port, key);
      this.#tell({ state: "up" });
      this.#wanted = false;
      await this.#rest(3000);
      still();
      if (!(await ours(local, port, key))) throw gaveUp();
    }
  }
  /** Makes sure that there is a port on this laptop. False: the one it always had is ours already, by way of somebody else. */
  async #open(/** @type {string} */ file, /** @type {number} */ port, /** @type {string} */ key) {
    // Not one of another machine: what the desk keeps in the window would be mixed up.
    const others = this.machines().map((m) => this.#file(m.name) !== file && Number(get(this.#file(m.name), "local"))),
      own = Number(get(file, "local")) || port;
    for (const p of [own, port, ...Array.from({ length: 100 }, (_, i) => 4748 + i)]) {
      if (others.includes(p)) continue;
      if (await this.#door.at(p)) {
        if (get(file, "local") !== String(p)) put(file, "local", String(p));
        return true;
      }
      if (p === own && (await ours(own, port, key))) return false;
    }
    throw new Trouble(
      "port",
      "Other programs hold all the ports that ocsr could use on this laptop. Restart the laptop.",
    );
  }
  /** Brings the desk there up to date. What runs in it is stopped for that, so somebody has to have said yes. */
  async #renew(/** @type {Way} */ way, /** @type {string} */ h, hear = undefined) {
    const { code, out, err } = await way.run(`${OCSR} update`, { ms: 15 * 60_000, hear });
    if (code)
      throw new Trouble("desk", `The desk on ${h} could not be brought up to date. ${last(err) || last(out)}`.trim());
  }
  /** Asks the machine about its desk. */
  async #hello(/** @type {Way} */ way, /** @type {string} */ words, /** @type {string} */ h, hear = undefined) {
    // To start a desk may mean to build it first.
    const { code, out, err } = await way.run(`${OCSR} _hello ${words}`.trim(), {
        ms: words.startsWith("--still") ? 30_000 : 15 * 60_000,
        // Its answer has the key of the desk in it, and is for nobody to see.
        hear: hear && ((d, where) => where === "err" && hear(d)),
      }),
      said = learn(out);
    if (said) return said;
    this.#log(`_hello ${code}: ${err.slice(-300)}`);
    if (code === 127 || code === 126 || /No such file|not found/.test(err))
      throw new Trouble("missing", `ocsr is not set up on ${h} yet.`);
    throw new Trouble(
      "desk",
      `The desk on ${h} does not start. ${last(err) || "On that machine, ocsr logs says why."}`,
    );
  }

  /* ── A new machine ─────────────────────────────────────────────────────── */

  /** Whatever was being added is not wanted any more. */
  #drop() {
    const a = this.#adding;
    this.#adding = null;
    a?.stop.abort();
    a?.reply?.(null);
  }
  async #add(/** @type {New} */ a) {
    const on = () => this.#adding === a;
    try {
      const { name, way } = await this.#meet(a);
      if (!on()) return way.end();
      this.#adding = null;
      put(this.#settings, "use", name);
      await this.#keep(way);
    } catch (e) {
      if (!on()) return;
      const t = e instanceof Trouble ? e : new Trouble("lost", `The connection to ${a.called || a.to} ended.`);
      this.#log(`add ${a.to}: ${t.code} ${t.message} ${e instanceof Trouble ? "" : /** @type {Error} */ (e).stack}`);
      a.failed = { code: t.code, text: t.message };
      a.ask = a.reply = undefined;
      this.#say();
    }
  }
  async #meet(/** @type {New} */ a) {
    const { signal } = a.stop,
      to = address(a.to),
      step = (/** @type {Step} */ s) => {
        if (a.done.includes(s) || signal.aborted) return;
        a.done.push(s);
        this.#say();
      },
      ask = (/** @type {Ask} */ q) =>
        /** @type {Promise<string[]>} */ (
          new Promise((done, fail) => {
            if (signal.aborted) return fail(gaveUp());
            a.ask = q;
            a.reply = (words) => {
              a.ask = a.reply = undefined;
              if (words) done(words);
              else fail(gaveUp());
            };
            this.#say();
          })
        ),
      hear = (/** @type {string} */ said) => {
        a.said = [...a.said, ...lines(said)].slice(-6);
        this.#say();
      };
    a.to = to.to;
    a.called = to.called;
    a.near = to.kind !== "ssh";
    if (!a.near && !resolve(to).named)
      throw new Trouble("address", `Put your name on that machine in front of it: you@${to.to}`);
    this.#say();

    let way = await this.#reach(to, signal, a.near ? {} : { key: this.#key().text, ask, found: () => step("found") });
    const end = () => way.end();
    signal.addEventListener("abort", end);
    try {
      step("found");
      if (!a.near) step("in");
      const pub = a.near ? "" : ` '${this.#key().pub}'`,
        hello = (/** @type {string} */ words) => this.#hello(way, words, to.called, hear);
      await hello("--still" + pub).catch(async (e) => {
        if (e.code === "desk") return; // it has never run: that comes below
        if (e.code !== "missing") throw e;
        await ask({
          kind: "setup",
          title: `Set up ocsr on ${to.called}?`,
          text: "It is not there yet. This takes a few minutes, needs no administrator, and puts everything in your own folder.",
          fields: [],
        });
        a.sets = true;
        this.#say();
        const { code, out, err } = await way.run(SETUP, { ms: 45 * 60_000, hear });
        if (code)
          throw new Trouble("setup", `ocsr could not be set up on ${to.called}. ${last(err) || last(out)}`.trim());
        a.said = [];
        step("set");
        await hello("--still" + pub);
      });
      if (!a.near) {
        // The password has done its work. From here on only the new key counts, as on every day after this one.
        const own = await this.#reach(to, signal).catch((e) => {
          if (e.code !== "key") throw e;
          throw new Trouble(
            "key",
            `${to.called} let you in, but not this laptop's own key. Its SSH server may not allow keys.`,
          );
        });
        way.end();
        way = own;
        step("key");
      }
      let said = await hello(""),
        is = await knock(way, Number(said.port), said.key, said.socket);
      if (is === 426) {
        // Somebody is setting it up just now, so an old one is brought up to date without another question.
        a.sets = true;
        this.#say();
        await this.#renew(way, to.called, hear);
        a.said = [];
        step("set");
        said = await hello("");
        is = await knock(way, Number(said.port), said.key, said.socket);
      }
      if (is !== 200)
        throw new Trouble("desk", `The desk on ${to.called} was started, but does not answer. Try once more.`);
      step("up");
      return { name: this.#note(to, said), way };
    } catch (e) {
      way.end();
      throw e;
    } finally {
      signal.removeEventListener("abort", end);
    }
  }
  /** Writes a machine down. The same desk under a new address keeps its name; another machine of that name gets a number. */
  #note(/** @type {Address} */ to, /** @type {{ port: string, key: string, name: string, socket: string }} */ said) {
    const other = (/** @type {string} */ f) => existsSync(f) && get(f, "key") !== said.key && get(f, "to") !== to.to;
    let name = said.name;
    for (let n = 2; other(this.#file(name)); n++) name = `${said.name}-${n}`;
    const file = this.#file(name);
    put(file, "to", to.to);
    put(file, "port", said.port);
    put(file, "key", said.key);
    if (said.socket) put(file, "socket", said.socket);
    if (to.kind !== "ssh") put(file, "local", said.port);
    return name;
  }
  /** This laptop's own key, which opens nothing but the machines of ocsr. */
  #key() {
    const file = join(this.dir, "key");
    if (!existsSync(file) || !existsSync(file + ".pub")) {
      const me =
          hostname()
            .split(".")[0]
            .replace(/[^\w.-]/g, "") || "laptop",
        k = ssh2.utils.generateKeyPairSync("ed25519", { comment: "ocsr@" + me });
      save(file, k.private.trimEnd() + "\n");
      save(file + ".pub", k.public.trimEnd() + "\n");
    }
    return { text: read(file), pub: read(file + ".pub").trim() };
  }
}

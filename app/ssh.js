// A connection over SSH, spoken here in JavaScript: it needs nothing on the laptop, asks its questions in our window, and carries
// commands and the tunnel at once. For the little that only OpenSSH can do there is ways.js.
import { EventEmitter } from "node:events";
import { createConnection } from "node:net";
import { homedir } from "node:os";
import { join } from "node:path";
import ssh2 from "ssh2";
import { read } from "./folder.js";
import { fingerprint, Known, Trouble } from "./hosts.js";

/** @import { AnyAuthMethod, ParsedKey, BaseAgent as Agent, Client as Connection } from "ssh2" */
/** @import { Socket } from "node:net" */
/** @import { Place } from "./hosts.js" */
/** @import { Ask } from "../shared/link.ts" */
/** @typedef {{ dir: string, key: string, ask?: (a: Ask) => Promise<string[]>, found?: () => void, log?: (line: string) => void, signal?: AbortSignal }} How */

const { Client, BaseAgent, createAgent } = ssh2;
/** A machine that is there says something every three seconds. After this long without a word it is not. */
const QUIET = 12_000;

/* ── What went wrong, as a sentence ──────────────────────────────────────── */

/** `said`: the code of an error, or what a program wrote. */
export function why(/** @type {string} */ h, /** @type {string} */ said) {
  /** @type {[RegExp, string, string][]} */
  const reasons = [
    [/IDENTIFICATION HAS CHANGED/, "changed", `${h} is not the machine that this laptop knows.`],
    [/Host key verification failed/, "host", `This laptop has not met ${h} yet.`],
    [/Permission denied/, "key", `${h} no longer lets this laptop in.`],
    [
      /Could not resolve|ENOTFOUND|EAI_|ENODATA/,
      "name",
      `This laptop cannot find ${h}. Is the VPN connected, and the name right?`,
    ],
    [/refused/i, "refused", `${h} is there, but lets nobody log in from outside. Its SSH server has to run.`],
    [
      /timed out|No route|unreachable|not responding|ETIMEDOUT|E(HOST|NET)(UNREACH|DOWN)/,
      "silent",
      `${h} does not answer. Is the VPN connected, and the machine on?`,
    ],
    [/no matching|Unsupported algorithm/i, "old", `The SSH server on ${h} is too old for ocsr. Update it there.`],
  ];
  const [, code, text] = reasons.find(([r]) => r.test(said)) ?? [, "lost", `The connection to ${h} ended.`];
  return new Trouble(code, text);
}
/** What a machine says, fit to be shown. */
export const clean = (/** @type {unknown} */ said, max = 400) =>
  String(said ?? "")
    .replace(/\x1b\[[0-?]*[ -/]*[@-~]/g, "")
    .replace(/[^\P{C}\n]/gu, "")
    .trim()
    .slice(0, max);

/* ── Keys ────────────────────────────────────────────────────────────────── */

/** @returns {ParsedKey | Error} */
function parse(/** @type {string} */ text, phrase = undefined) {
  const k = ssh2.utils.parseKey(text, phrase);
  return Array.isArray(k) ? k[0] : k;
}
/** Offers one key, and signs with it when the machine would take it. */
class Offer extends BaseAgent {
  /** @param {ParsedKey} key @param {(data: Buffer, o: any, done: (e?: Error | null, signed?: Buffer) => void) => void} sign */
  constructor(key, sign) {
    super();
    this.key = key;
    this.by = sign;
  }
  getIdentities(/** @type {any} */ done) {
    done(null, [this.key]);
  }
  /** @param {[any, Buffer, any, any?]} a */
  sign(...a) {
    this.by(a[1], a[2], a[3]);
  }
}
/** The keys that an agent of ssh holds, one by one: ten at once would use up all the tries that a machine allows. */
async function carried() {
  const at = process.platform === "win32" ? "\\\\.\\pipe\\openssh-ssh-agent" : process.env.SSH_AUTH_SOCK;
  if (!at) return [];
  const agent = /** @type {Agent} */ (createAgent(at));
  /** @type {ParsedKey[]} */
  const keys = await new Promise((done) => {
    setTimeout(done, 1500, []).unref();
    agent.getIdentities((e, keys) => done(e || !keys ? [] : /** @type {ParsedKey[]} */ (keys)));
  });
  return keys
    .filter((k) => !(k instanceof Error))
    .map((key) => ({ key, offer: new Offer(key, (data, o, done) => agent.sign(key, data, o, done)) }));
}

/* ── Getting in ──────────────────────────────────────────────────────────── */

/** What a login remembers when it takes more than one connection: machines close those that ask too often, or too long. */
class Login {
  /** What the machine still accepts, and whether the last thing was right, but not enough. @type {string[] | null} */
  left = null;
  partial = false;
  /** Has the machine said what it thinks of the last try? When the connection ended before that, nobody was wrong. */
  verdict = true;
  /** The next try. It may wait for a person. @type {Promise<AnyAuthMethod> | null} */
  next = null;
  /** What a person is being asked. @type {Promise<string[]> | null} */
  question = null;
  /** The connection has ended. What a person still answers is for the next one. */
  cut = false;
  /** @type {{ to: string, words: string[] } | null} */
  saved = null;
  constructor(/** @type {Place} */ place, /** @type {How} */ o) {
    this.place = place;
    this.o = o;
    this.plan = o.ask ? this.#everything() : this.#own();
  }
  ask(/** @type {Ask} */ a) {
    const q = (this.question = /** @type {(a: Ask) => Promise<string[]>} */ (this.o.ask)(a)),
      done = () => {
        if (this.question === q) this.question = null;
      };
    q.then(done, done);
    return q;
  }
  #takes = (/** @type {string} */ method) => !this.left || this.left.includes(method);

  /** Every day: the laptop's own key, and nothing else. @returns {AsyncGenerator<AnyAuthMethod>} */
  async *#own() {
    const h = this.place.called;
    yield { type: "publickey", username: this.place.user, key: this.o.key };
    if (this.partial) throw new Trouble("key", `${h} wants more than a key each time, so ocsr cannot open by itself.`);
    throw why(h, "Permission denied");
  }
  /** The first time: whatever the laptop has, then a password, or what else the machine wants. @returns {AsyncGenerator<AnyAuthMethod>} */
  async *#everything() {
    const { user: username, files, called: h } = this.place,
      seen = new Set(),
      fresh = (/** @type {ParsedKey} */ k) => {
        const id = k.getPublicSSH().toString("base64");
        return this.#takes("publickey") && !seen.has(id) && !!seen.add(id);
      };
    const mine = parse(this.o.key);
    if (!(mine instanceof Error) && fresh(mine)) yield { type: "publickey", username, key: this.o.key };
    for (const { key, offer } of await carried()) if (fresh(key)) yield { type: "agent", username, agent: offer };
    const locked = [];
    for (const file of [...files, ...["ed25519", "ecdsa", "rsa"].map((t) => join(homedir(), ".ssh", "id_" + t))]) {
      const text = read(file),
        key = text ? parse(text) : null;
      if (key instanceof Error) locked.push({ file, text });
      else if (key?.isPrivateKey() && fresh(key)) yield { type: "publickey", username, key: text };
    }
    if (!this.left) yield { type: "none", username };

    // Three passwords, and never one more: machines lock people out who try too often.
    let wrong = 0,
      silent = false;
    while (wrong < 3) {
      if (this.#takes("keyboard-interactive") && !silent) {
        let asked = false,
          before = this.partial ? 0 : wrong; // what was right last time needs no word
        yield {
          type: "keyboard-interactive",
          username,
          prompt: (name, text, _, prompts, finish) => {
            asked = true;
            const q = this.#theirs(name, text, prompts, before);
            before = 0;
            q.then(
              (words) => {
                if (this.cut) return;
                this.saved = null;
                finish(words);
              },
              () => {}, // whoever watches the connection hears of it
            );
          },
        };
        if (!asked) silent = true;
        else if (this.verdict ? !this.partial : !this.saved) wrong++;
      } else if (this.#takes("password")) {
        const [password = ""] = await this.ask(this.#password(this.partial ? 0 : wrong));
        yield { type: "password", username, password };
        if (!this.verdict || !this.partial) wrong++;
        else silent = false; // now it may have a question
      } else break;
    }
    if (wrong)
      throw new Trouble("password", `${h} did not accept the password. Is ${username} your name on that machine?`);

    // Where only a key will do, a locked one is worth a question. The machine has said by then that it would take it.
    for (const { file, text } of locked) {
      const pub = parse(read(file + ".pub"));
      if (pub instanceof Error || !fresh(pub)) continue;
      let passphrase = "";
      const offer = new Offer(pub, async (data, o, done) => {
        const key = await this.#unlock(file, text).catch(() => null);
        passphrase = key?.phrase ?? "";
        const signed = key ? key.key.sign(data, o?.hash) : new Error("It stays locked");
        if (signed instanceof Error) done(signed);
        else done(null, signed);
      });
      yield { type: "agent", username, agent: offer };
      if (!this.verdict && passphrase) yield { type: "publickey", username, key: text, passphrase };
    }
    throw new Trouble(
      "key",
      `${h} takes no passwords, and none of the keys on this laptop. Ask whoever looks after that machine to let you in.`,
    );
  }
  /** @returns {Ask} */
  #password(/** @type {number} */ wrong) {
    return {
      kind: "password",
      title: `Your password on ${this.place.called}`,
      text: "You need it only this once.",
      wrong: !wrong
        ? ""
        : !this.verdict
          ? "The connection ended before there was an answer. Type it again."
          : wrong === 1
            ? "That password was not accepted."
            : "That was not accepted either. One try is left.",
      fields: [{ label: "Password", secret: true }],
    };
  }
  /** What the machine itself wants to know, in its own words. */
  async #theirs(
    /** @type {string} */ name,
    /** @type {string} */ text,
    /** @type {{ prompt: string, echo?: boolean }[]} */ prompts,
    /** @type {number} */ wrong,
  ) {
    const to = JSON.stringify(prompts);
    if (this.saved?.to === to) return this.saved.words;
    const words = await this.ask(
      prompts.length === 1 && !prompts[0].echo && /passwor[dt]/i.test(prompts[0].prompt)
        ? this.#password(wrong)
        : {
            kind: "code",
            title: `${this.place.called} wants to know more`,
            text: clean([name, text].filter(Boolean).join("\n")),
            wrong: wrong ? "That was not accepted." : "",
            fields: prompts.map((p) => ({
              label: clean(p.prompt, 120).replace(/\s*:$/, "") || "Answer",
              secret: !p.echo,
            })),
          },
    );
    this.saved = { to, words };
    return words;
  }
  async #unlock(/** @type {string} */ file, /** @type {string} */ text) {
    for (let wrong = 0; wrong < 3; wrong++) {
      const [phrase = ""] = await this.ask({
        kind: "phrase",
        title: "The passphrase of your key",
        text: `${this.place.called} takes no passwords, but it would take the key in ${file.replace(homedir(), "~")}, which is locked.`,
        wrong: wrong ? "That does not open the key." : "",
        fields: [{ label: "Passphrase", secret: true }],
      });
      const key = parse(text, phrase);
      if (!(key instanceof Error)) return { key, phrase };
    }
    return null;
  }
}

/** Opens the way. With `ask` it does what it takes, else only what needs nobody. @returns {Promise<Ssh>} */
export async function enter(/** @type {Place} */ place, /** @type {How} */ o) {
  const login = new Login(place, o),
    known = new Known(o.dir, place);
  for (let n = 0; n < 16; n++) {
    const way = await once(place, o, login, known);
    if (way) return way;
  }
  throw why(place.called, "");
}

/** One connection: the way, or nothing when the login has to go on with another one. @returns {Promise<Ssh | null>} */
function once(
  /** @type {Place} */ place,
  /** @type {How} */ o,
  /** @type {Login} */ login,
  /** @type {Known} */ known,
) {
  const h = place.called;
  return new Promise((done, fail) => {
    if (o.signal?.aborted) return fail(new Trouble("given up", ""));
    const sock = createConnection({ host: place.host, port: place.port, noDelay: true }),
      client = new Client();
    /** @type {Trouble | undefined} */
    let cause;
    let over = false,
      moved = false, // has this connection brought the login any further?
      since = Date.now(),
      bytes = 0;
    login.cut = false;
    const leave = () => {
      over = true;
      clearInterval(watch);
      o.signal?.removeEventListener("abort", stop);
    };
    const end = (/** @type {unknown=} */ e) => {
      if (over) return;
      leave();
      login.cut = true;
      sock.destroy();
      if (e) return fail(e instanceof Trouble ? e : new Trouble("lost", String(e)));
      // Somebody is still typing. The answer goes to the next connection.
      const wait = login.question ?? login.next;
      if (wait) return void wait.then(() => done(null), fail);
      if (moved && o.ask) done(null);
      else fail(cause ?? why(h, ""));
    };
    const stop = () => end(new Trouble("given up", ""));
    o.signal?.addEventListener("abort", stop);
    // The time that a person takes does not count.
    const watch = setInterval(() => {
      if (login.question || login.next || sock.bytesRead !== bytes) [since, bytes] = [Date.now(), sock.bytesRead];
      const patience = sock.connecting ? 8000 : moved && o.ask ? 75_000 : 20_000; // a phone may have to be found first
      if (Date.now() - since > patience) end(why(h, "timed out"));
    }, 250);

    /** Goes on when this is the machine that it says it is. */
    const judge = async (/** @type {Buffer} */ key) => {
      const is = known.judge(key);
      if (is === "known") return;
      if (is === "changed")
        throw new Trouble(
          known.remedy ? "changed there" : "changed", // in the list of ssh, which is not ours to change
          `${h} is not the machine that this laptop knows. ${known.remedy ? `If it was set up anew, ${known.remedy}, then try again.` : "Was it set up anew?"} If not, stop here: another machine may be posing as it.`,
        );
      if (!o.ask) throw new Trouble("host", `This laptop has not met ${h} yet.`);
      await login.ask({
        kind: "host",
        title: `Is ${h} your machine?`,
        text: "This laptop has not met it before.",
        code: fingerprint(key),
        fields: [],
      });
      known.add(key);
      moved = true;
    };

    sock.on("connect", () => (since = Date.now()));
    sock.on("error", (/** @type {any} */ e) => (cause ??= why(h, `${e.code} ${e.message}`)));
    sock.on("close", () => end());
    client.on("error", (/** @type {any} */ e) => {
      o.log?.(`${h}: ${e.level ?? ""} ${e.message}`);
      // One key that could not be used is no reason to end: the plan goes on.
      if (e.level === "agent" || e.level === "client-authentication") return;
      if (e.code === 14 || /too many authentication failures/i.test(e.message)) login.verdict = true;
      cause ??= why(h, `${e.code} ${e.message}`);
      end();
    });
    client.on("ready", () => {
      if (over) return;
      leave();
      done(new Ssh(client, sock, h));
    });
    client.connect({
      sock,
      username: place.user,
      strictVendor: false, // who else knows sockets may say so
      readyTimeout: 0, // see `watch`
      // Keeps the way open through routers, and makes the machine say something. What silence means is decided in Ssh.
      keepaliveInterval: 3000,
      keepaliveCountMax: Infinity,
      algorithms: { serverHostKey: /** @type {any} */ (known.kinds) },
      hostVerifier: (/** @type {Buffer} */ key, /** @type {(ok: boolean) => void} */ verdict) => {
        o.found?.();
        judge(key).then(() => over || verdict(true), end);
      },
      authHandler: /** @type {any} */ (
        (/** @type {string[] | null} */ left, /** @type {boolean} */ partial, /** @type {(m: any) => void} */ go) => {
          if (left) Object.assign(login, { left, partial: !!partial, verdict: true });
          login.next ??= login.plan.next().then((r) => r.value);
          login.next.then((method) => {
            if (over) return; // it waits for the next connection
            Object.assign(login, { next: null, verdict: false });
            moved = true;
            go(method);
          }, end);
        }
      ),
    });
  });
}

/* ── The way itself ──────────────────────────────────────────────────────── */

/** Says "gone" with the reason, once, when it has ended by itself. */
export class Ssh extends EventEmitter {
  /** Where the desk was reached the last time. @type {[number, string]} */
  #at = [22, ""];
  /** This machine lets nobody go to a socket. */
  #plain = false;
  #over = false;
  #heard = Date.now();
  /** How much silence is no reason to worry. */
  #quiet = QUIET;
  constructor(/** @type {Connection} */ client, /** @type {Socket} */ sock, /** @type {string} */ h) {
    super();
    this.client = client;
    this.sock = sock;
    this.h = h;
    sock.setMaxListeners(0); // everyone who sends waits for it to drain
    let bytes = sock.bytesRead,
      tick = Date.now();
    this.beat = setInterval(() => {
      const now = Date.now(),
        slept = now - tick > 5000;
      tick = now;
      if (sock.bytesRead !== bytes) [bytes, this.#heard, this.#quiet] = [sock.bytesRead, now, QUIET];
      else if (slept) this.doubt();
      else if (now - this.#heard > this.#quiet) this.#lose("timed out");
    }, 500);
    sock.once("close", () => this.#lose(""));
  }
  #lose(/** @type {string} */ said) {
    if (this.#over) return;
    this.#over = true;
    clearInterval(this.beat);
    this.sock.destroy();
    this.emit("gone", why(this.h, said));
  }
  /** Is anybody still there? For when the laptop has slept, or its network is another one: then a moment of silence is enough. */
  doubt() {
    if (Date.now() - this.#heard < 3500 || this.#quiet !== QUIET) return;
    [this.#heard, this.#quiet] = [Date.now(), 2500];
    this.open(...this.#at).then(
      (c) => c.destroy(),
      () => {},
    );
  }
  /** A connection to the desk: by the socket in its owner's folder, which nobody else on that machine can open or put something in
   *  the place of. Where the machine does not allow that, or the desk has none, by its port.
   * @param {number} port @param {string} [socket] @returns {Promise<import("node:stream").Duplex>} */
  async open(port, socket = "") {
    this.#at = [port, socket];
    const channel = (/** @type {(done: (e: any, c: any) => void) => void} */ ask) =>
      /** @type {Promise<import("node:stream").Duplex>} */ (
        new Promise((done, fail) => {
          if (this.#over) return fail(why(this.h, ""));
          ask((e, c) => {
            if (e) return fail(e);
            c.on("error", () => {});
            done(c);
          });
        })
      );
    if (socket && !this.#plain)
      try {
        return await channel((done) => this.client.openssh_forwardOutStreamLocal(socket, done));
      } catch (/** @type {any} */ e) {
        if (this.#over || e.reason === 2) throw e; // allowed, but nobody is there
        this.#plain = true;
      }
    return channel((done) => this.client.forwardOut("127.0.0.1", 0, "127.0.0.1", port, done));
  }
  /** Is more on its way to the machine than it can take in? Then a key that is pressed would wait behind it. */
  get full() {
    return this.sock.writableNeedDrain;
  }
  /** Runs a command there. `hear` gets what it says as it comes: `out` for its answer, `err` for what it says to a person.
   * @param {string} line @param {{ hear?: (said: string, where: "out" | "err") => void, ms?: number }} [o] */
  run(line, { hear, ms = 30_000 } = {}) {
    /** @type {{ code: number, out: string, err: string }} */
    const said = { code: -1, out: "", err: "" };
    return /** @type {Promise<typeof said>} */ (
      new Promise((done, fail) => {
        if (this.#over) return fail(why(this.h, ""));
        const gone = (/** @type {Trouble} */ e) => end(e),
          late = setTimeout(() => end(why(this.h, "timed out")), ms),
          end = (/** @type {Trouble | undefined} */ e = undefined) => {
            clearTimeout(late);
            this.off("gone", gone);
            if (e) fail(e);
            else done(said);
          };
        this.once("gone", gone);
        this.client.exec(line, (e, channel) => {
          if (e) return end(why(this.h, ""));
          const take = (/** @type {"out" | "err"} */ k) => (/** @type {string} */ d) => {
            if (said[k].length < 1e6) said[k] += d;
            hear?.(d, k);
          };
          channel.setEncoding("utf8").on("data", take("out"));
          channel.stderr.setEncoding("utf8").on("data", take("err"));
          channel.on("error", () => {});
          channel.on("exit", (/** @type {number | null} */ code) => (said.code = code ?? -1));
          channel.on("close", () => end());
          channel.end();
        });
      })
    );
  }
  end() {
    if (this.#over) return;
    this.#over = true;
    clearInterval(this.beat);
    this.client.end();
    setTimeout(() => this.sock.destroy(), 300).unref();
  }
}

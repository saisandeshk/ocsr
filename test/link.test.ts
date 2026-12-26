// The way to the machine, as the app opens it: the one time that a person is asked, and every day after that. The machine is one
// that does as it is told (lib/machine.ts), and at the end a real sshd with a real desk.
import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { appendFileSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import http from "node:http";
import { connect, createServer, type Socket } from "node:net";
import { userInfo } from "node:os";
import { join } from "node:path";
import { after, describe, test } from "node:test";
import { gzipSync } from "node:zlib";
import { patience, root } from "./lib/desk.ts";
import { line } from "./lib/line.ts";
import { type Machine, machine, type Rules, smallDesk, ssh2 } from "./lib/machine.ts";
import { scratch } from "./lib/scratch.ts";
import { free, until, wait } from "./lib/setup.ts";
import type { Status } from "../shared/link.ts";

// The laptop of these tests has no keys, and has met nobody. Read before anything of the app is loaded.
const home = scratch("ocsr-laptop");
process.env.HOME = home;
delete process.env.SSH_AUTH_SOCK;
mkdirSync(join(home, ".ssh"));

const read = (...f: string[]) => {
  try {
    return readFileSync(join(...f), "utf8");
  } catch {
    return "";
  }
};
const get = (url: string, key = "") =>
  fetch(url, { headers: key ? { authorization: "Bearer " + key } : {} }).then(
    (r) => r.status,
    () => 0,
  );

const { Link } = ssh2 ? await import("../app/link.js") : ({} as typeof import("../app/link.js"));
const skip = !ssh2 && "ssh2 is not here: npm install in app/";
const open: { stop: () => Promise<unknown> }[] = [];
const mine: Machine[] = [];
const there = async (rules: Rules = { password: "right" }) => {
  const m = await machine(rules);
  mine.push(m);
  return m;
};
/** A laptop, and what its window would have shown. */
const laptop = (dir = join(scratch("ocsr-link"), "ocsr")) => {
  const link = new Link(dir);
  open.push(link);
  const seen: Status[] = [];
  link.on("status", (s: Status) => seen.push(structuredClone(s)));
  const see = <T>(what: string, ask: () => T, ms?: number) =>
    until(what, ask, ms).catch((e) => {
      throw new Error(`${e.message}\n${JSON.stringify(link.status)}\n${read(dir, "link.log")}`);
    });
  const is = (state: Status["state"], ms?: number) => see(state, () => link.status.state === state && link.status, ms);
  return {
    link,
    see,
    dir,
    seen,
    is,
    asked: (kind: string, again = "") =>
      see(
        `to be asked for ${kind}: ${again}`,
        () => link.status.ask?.kind === kind && (link.status.ask.wrong ?? "").includes(again) && link.status.ask,
      ),
    failed: () => see("it to fail", () => link.status.add?.failed),
    file: (name: string) => read(dir, "machines", name),
    desk: () => get(link.config?.origin + "/api/about", link.config?.key),
    /** Through all of it, to an open desk. */
    async in(m: Machine, password = "right") {
      link.add(`me@127.0.0.1:${m.port}`);
      await this.asked("host");
      link.answer([]);
      await this.asked("password");
      link.answer([password]);
      await is("up");
    },
  };
};

const own = ["ed25519", "ecdsa", "rsa"].map((t) => `/etc/ssh/ssh_host_${t}_key.pub`).find((f) => existsSync(f));
const connects = (port: number) =>
  new Promise<boolean>((done) => {
    const s = connect(port, "127.0.0.1", () => (s.destroy(), done(true)));
    s.on("error", () => done(false));
  });

describe("the way to the machine", { skip, timeout: 120_000 * patience }, () => {
  after(async () => {
    await Promise.all(open.map((l) => l.stop()));
    await Promise.all(mine.map((m) => m.close()));
  });
  // Most of the time here is spent waiting, so they wait together.
  describe("what it does", { concurrency: 6 }, () => {
    test("far away: whoever knocks goes through a connection that is open already, also after the desk was started again", async () => {
      const m = await there();
      const way = await line(m.port, "here");
      open.push({ stop: async () => way.close() });
      const l = laptop();
      await l.in({ ...m, port: Number(new URL(way.base).port) } as Machine);
      /** One request, on a connection of its own. */
      const ask = () =>
        new Promise<number>((done, fail) => {
          const from = performance.now();
          const headers = { authorization: "Bearer " + l.link.config!.key };
          http
            .get(l.link.config!.origin + "/api/about", { agent: false, headers }, (r) => {
              r.resume().on("end", () => done(r.statusCode === 200 ? performance.now() - from : 1e9));
            })
            .on("error", fail);
        });
      await wait(300);
      way.set({ away: 400, wide: 100 });
      assert.ok((await ask()) < 700, "one way there and back, not two");
      await wait(1000);
      await Promise.all(Array.from({ length: 12 }, ask)); // more than lie ready
      await m.up(); // the desk is started again, and all that lay ready ended with the old one
      await until("the new desk", () =>
        ask().then(
          (ms) => ms < 5000,
          () => false,
        ),
      );
      // What the link has asked a moment ago the window need not ask again.
      way.set("here");
      await wait(3500);
      way.set({ away: 2000, wide: 100 });
      const from = performance.now();
      assert.equal(await l.link.knock(), 200);
      assert.ok(performance.now() - from < 1000);
    });

    /* ── The first time ──────────────────────────────────────────────────── */

    test("an address and a password: that is all, and the laptop has a key of its own", async () => {
      const m = await there();
      const l = laptop();
      l.link.start();
      assert.equal(l.link.status.state, "none");
      l.link.add(` ssh me@127.0.0.1 -p ${m.port} `);
      const who = await l.asked("host");
      assert.equal(who.code, m.fingerprint(), "the fingerprint, as ssh writes it");
      l.link.answer([]);
      const ask = await l.asked("password");
      assert.deepEqual(ask.fields, [{ label: "Password", secret: true }]);
      assert.equal(ask.wrong, "");
      l.link.answer(["right"]);
      await l.is("up");
      assert.equal(await l.desk(), 200);
      assert.equal(l.link.status.name, "atlas");
      // Nothing is said before it is true: each step comes once, in this order.
      const steps = l.seen.flatMap((s) => (s.add ? [s.add.done.join()] : []));
      assert.deepEqual([...new Set(steps)], ["", "found", "found,in", "found,in,key", "found,in,key,up"]);
      assert.doesNotMatch(JSON.stringify(l.seen), new RegExp(m.is.key), "the key of the desk is on no screen");
      // The files are those of the scripts, so `ocsr status` in a terminal knows this machine too.
      assert.equal(
        l.file("atlas"),
        `to=me@127.0.0.1:${m.port}\nport=${m.is.port}\nkey=${m.is.key}\nlocal=${new URL(l.link.config!.origin).port}\n`,
      );
      assert.match(read(l.dir, "settings"), /^use=atlas$/m);
      assert.match(read(l.dir, "state"), /^up /);
      assert.equal(m.keys().length, 1);
      assert.match(m.keys()[0], /^restrict,port-forwarding ssh-ed25519 \S+ ocsr@[\w.-]+$/);
      // OpenSSH can read the key that was made here.
      assert.match(execFileSync("ssh-keygen", ["-y", "-f", join(l.dir, "key")], { encoding: "utf8" }), /^ssh-ed25519 /);
      assert.equal(m.tried.filter((t) => t.startsWith("password")).length, 1);
      for (const f of ["link.log", "settings", "state", "machines/atlas", "known_hosts"])
        assert.doesNotMatch(read(l.dir, f), /right/, "a password is written nowhere: " + f);
    });

    test("the next day it opens without a word, and at the same address", async () => {
      const m = await there();
      const l = laptop();
      await l.in(m);
      const { origin } = l.link.config!;
      await l.link.stop();
      assert.match(read(l.dir, "state"), /^off/);
      assert.equal(await get(origin + "/health"), 0, "nothing is left open");
      m.tried.length = 0;
      const again = laptop(l.dir);
      const t = Date.now();
      again.link.start();
      assert.equal(again.link.status.state, "connecting");
      // Who knocks before the way is open waits for it, and is let in.
      await until("the address", () => again.link.config);
      assert.equal(await again.desk(), 200);
      await again.is("up");
      assert.ok(Date.now() - t < 1500 * patience, `it took ${Date.now() - t} ms`);
      assert.equal(again.link.config!.origin, origin);
      assert.deepEqual(m.tried, ["key"]);
      assert.ok(again.seen.every((s) => !s.ask && !s.add));
    });

    test("a desk that is older than the app is brought up to date, with a word from the reader", async () => {
      const m = await there();
      const l = laptop();
      await l.in(m);
      await l.link.stop();
      m.old = true;
      await m.up();
      writeFileSync(join(m.home, "broken"), "");
      m.ran.length = 0;
      const again = laptop(l.dir);
      again.link.start();
      let s = await again.is("down");
      assert.equal(s.offer, "renew");
      assert.match(s.text!, /older than this app/);
      assert.ok(!m.ran.some((r) => /update/.test(r)), "what runs there is not stopped without being asked");
      assert.ok(
        !m.desk!.asked.some((u) => u !== "/health" && !/^\/health\?prove=\w+$/.test(u)),
        "it has not seen the key",
      );
      again.link.retry(true);
      await until("the reason", () =>
        /could not be brought up to date\. The new version cannot/.test(again.link.status.text ?? ""),
      );
      s = again.link.status;
      assert.deepEqual([s.state, s.offer], ["down", "renew"]);
      rmSync(join(m.home, "broken"));
      again.link.retry(true);
      await again.is("up");
      assert.equal(await again.desk(), 200);
      assert.ok(
        again.seen.some((x) => x.state === "connecting" && /up to date/.test(x.text ?? "")),
        "it says what it does",
      );
    });

    test("an old desk on a machine that is added is brought up to date on the way", async () => {
      const m = await there();
      m.old = true;
      await m.up();
      const l = laptop();
      l.link.add(`me@127.0.0.1:${m.port}`);
      await l.asked("host");
      l.link.answer([]);
      await l.asked("password");
      l.link.answer(["right"]);
      await l.is("up");
      assert.equal(await l.desk(), 200);
      assert.equal(m.ran.filter((r) => /ocsr update$/.test(r)).length, 1);
      const steps = l.seen.flatMap((s) => (s.add ? [s.add.done.join()] : []));
      assert.equal(steps.at(-1), "found,in,key,set,up");
    });

    test("the desk is reached by its socket, which nobody else there can open; its port is never tried", async () => {
      const m = await there();
      m.socket = join(m.home, "desk.sock");
      await m.up();
      const l = laptop();
      await l.in(m);
      assert.equal(await l.desk(), 200);
      assert.match(l.file("atlas"), new RegExp(`^socket=${m.socket}$`, "m"));
      assert.equal(m.desk!.came.port, 0);
      // The desk stops, and somebody else is quick to take its port. They are not asked for anything.
      const { origin, key } = l.link.config!;
      await m.down();
      const thief = await smallDesk("another key");
      m.desk = { ...thief, close: async () => {} };
      for (let i = 0; i < 8; i++) {
        await get(origin + "/api/about", key);
        await new Promise((r) => setTimeout(r, 60));
      }
      assert.deepEqual([thief.asked, thief.came], [[], { port: 0, socket: 0 }]);
      await thief.close();
      await m.up();
      await l.see("the desk again", () => l.link.status.state === "up");
      await l.see("and an answer", async () => (await l.desk()) === 200);
      assert.equal(m.desk!.came.port, 0);
    });

    test("where a machine lets nobody go to a socket, or the desk has none yet, it is the port, and that is learned", async () => {
      const m = await there();
      m.sockets = false;
      m.socket = join(m.home, "desk.sock");
      await m.up();
      const l = laptop();
      await l.in(m);
      assert.equal(await l.desk(), 200);
      assert.equal(m.desk!.came.socket, 0);

      // A laptop from before: it knows nothing of a socket, and hears of it once the desk has one.
      const n = await there();
      const old = laptop();
      await old.in(n);
      assert.doesNotMatch(old.file("atlas"), /socket/);
      await old.link.stop();
      n.socket = join(n.home, "desk.sock");
      await n.up();
      const again = laptop(old.dir);
      again.link.start();
      await again.is("up");
      await again.see("the socket", () => /^socket=/m.test(again.file("atlas")) && n.desk!.came.socket > 0);
      const visit = () =>
        new Promise<void>((done, fail) => {
          const q = http.get(again.link.config!.origin + "/health", { agent: false }, (r) =>
            r.resume().once("end", done),
          );
          q.once("error", fail);
        });
      // The answer from there has to reach the laptop first. Then whoever comes goes that way.
      await again.see("a visitor by the socket", async () => {
        const { port } = n.desk!.came;
        await visit();
        return n.desk!.came.port === port;
      });
      const { port } = n.desk!.came;
      for (let i = 0; i < 3; i++) await visit();
      assert.equal(n.desk!.came.port, port, "from then on");
      assert.equal(await again.desk(), 200);
    });

    test("a wrong password is said, three are the end of it, and the next one starts from the front", async () => {
      const m = await there({ password: "right", tries: 3 }); // it hangs up in between, too
      const l = laptop();
      l.link.add(`me@127.0.0.1:${m.port}`);
      await l.asked("host");
      l.link.answer([]);
      await l.asked("password");
      l.link.answer(["one"]);
      await l.asked("password", "was not accepted");
      l.link.answer(["two"]);
      await l.asked("password", "One try is left");
      l.link.answer(["three"]);
      const why = await l.failed();
      assert.match(why.text, /did not accept the password.*Is me your name/);
      assert.equal(l.link.status.state, "none");
      assert.deepEqual(
        m.tried.filter((t) => t !== "key"),
        ["password one", "password two", "password three"],
      );
      l.link.add(`me@127.0.0.1:${m.port}`);
      await l.asked("password"); // the machine is known by now
      l.link.answer(["right"]);
      await l.is("up");
    });

    test("whoever thinks for a while over a password does not lose it when the machine hangs up", async () => {
      const m = await there({ password: "right", grace: 700 });
      const l = laptop();
      l.link.add(`me@127.0.0.1:${m.port}`);
      await l.asked("host");
      await wait(1000);
      l.link.answer([]);
      await l.asked("password");
      await until("the machine to hang up", () => !m.live.size);
      await wait(100);
      l.link.answer(["right"]);
      await l.is("up");
      assert.deepEqual(
        m.tried.filter((t) => t !== "key"),
        ["password right"],
      );
    });

    test("a machine that takes ten seconds over a password is waited for", async () => {
      const m = await there({ password: "right", slow: 10_000 });
      const l = laptop();
      l.link.add(`me@127.0.0.1:${m.port}`);
      await l.asked("host");
      l.link.answer([]);
      await l.asked("password");
      l.link.answer(["right"]);
      await l.is("up", 16_000);
    });

    test("a machine with questions of its own asks them in its own words", async () => {
      const m = await there({
        password: "right",
        both: true,
        questions: [{ prompt: "Verification code: ", echo: false, answer: "123456" }],
      });
      const l = laptop();
      l.link.add(`me@127.0.0.1:${m.port}`);
      await l.asked("host");
      l.link.answer([]);
      await l.asked("password");
      l.link.answer(["right"]);
      const ask = await l.asked("code");
      assert.deepEqual(ask.fields, [{ label: "Verification code", secret: true }]);
      l.link.answer(["000000"]);
      await l.asked("code", "was not accepted");
      l.link.answer(["123456"]);
      await l.is("up");
    });

    test("where the machine asks for the password itself, that is the same question", async () => {
      const m = await there({ questions: [{ prompt: "Password: ", echo: false, answer: "right" }], grace: 900 });
      const l = laptop();
      l.link.add(`me@127.0.0.1:${m.port}`);
      await l.asked("host");
      l.link.answer([]);
      await l.asked("password");
      await wait(1100); // it has hung up meanwhile
      l.link.answer(["right"]);
      await l.is("up");
      assert.deepEqual(
        m.tried.filter((t) => t !== "key"),
        ["answers right"],
      );
    });

    test("Esc ends it at every question, and leaves nothing behind", async () => {
      const m = await there();
      const l = laptop();
      for (const at of ["host", "password"]) {
        l.link.add(`me@127.0.0.1:${m.port}`);
        if (at === "password") {
          await l.asked("host");
          l.link.answer([]);
        }
        await l.asked(at);
        l.link.answer(null);
        assert.deepEqual([l.link.status.state, l.link.status.add], ["none", undefined]);
        await until("the connection to end", () => !m.live.size);
      }
      assert.deepEqual(l.link.machines(), []);
    });

    test("what was typed is not an address, or lacks the name", async () => {
      const l = laptop();
      for (const [typed, text] of [
        ["", /Type the address/],
        ["what is this", /is not an address/],
        ["me@-oProxyCommand=x", /is not an address/],
        ["me@atlas:99999", /is not an address/],
        ["atlas", /Put your name on that machine in front of it: you@atlas/],
      ] as const) {
        l.link.add(typed);
        const why = await l.failed();
        assert.equal(why.code, "address");
        assert.match(why.text, text);
      }
    });

    test("the machine says how it is recognized, where it says what to paste", { skip: !own && "no sshd" }, () => {
      const env = { ...process.env, HOME: scratch("ocsr-paste"), NO_COLOR: "1" };
      const said = execFileSync("bash", [join(root, "ocsr"), "laptop"], { env, encoding: "utf8" });
      const print = execFileSync("ssh-keygen", ["-lf", own!], { encoding: "utf8" }).split(" ")[1];
      assert.match(print, /^SHA256:/);
      assert.ok(said.includes(`whether this is your machine, and shows its fingerprint:\n  ${print}\n`), said);
    });

    test("the lines that people have at hand are understood", async () => {
      const { address } = await import("../app/hosts.js");
      for (const [typed, to] of [
        ["ssh me@atlas", "me@atlas"],
        ["ssh -p 2222 me@atlas", "me@atlas:2222"],
        ["ssh me@atlas -p2222", "me@atlas:2222"],
        ["ssh://me@atlas:2222/", "me@atlas:2222"],
        ["me@[fe80::1]:22", "me@[fe80::1]:22"],
        ["$ocsr='me@atlas'; irm https://example.org/ocsr.ps1 | iex", "me@atlas"],
        ["curl -fsSL https://example.org/ocsr.sh | bash -s add me@atlas:22", "me@atlas:22"],
      ])
        assert.equal(address(typed).to, to, typed);
    });

    test("what is wrong is said in plain words", async (t) => {
      const l = laptop();
      l.link.add("me@nowhere.invalid");
      assert.match((await l.failed()).text, /cannot find nowhere\. Is the VPN connected/);
      l.link.add(`me@127.0.0.1:${await free()}`);
      assert.match((await l.failed()).text, /127\.0\.0\.1 is there, but lets nobody log in/);
      // One that takes the call and never says a word.
      const mute = createServer((s) => s.resume()).listen(0, "127.0.0.1");
      t.after(() => mute.close());
      await until("it", () => mute.listening);
      l.link.add(`me@127.0.0.1:${(mute.address() as any).port}`);
      const from = Date.now();
      await until("an end", () => l.link.status.add?.failed, 25_000);
      assert.match(l.link.status.add!.failed!.text, /does not answer/);
      assert.ok(Date.now() - from > 15_000, "it was given time");
    });

    test("ocsr is not there yet: it is set up after a yes, and one sees how", async () => {
      const m = await there();
      m.uninstall();
      // The machine's git brings what is on GitHub: here a script that does what ./ocsr does.
      const code = join(m.home, "src");
      mkdirSync(code);
      writeFileSync(
        join(code, "ocsr"),
        `#!/bin/bash\necho '  Packages   installed 12 s'; sleep .3; mkdir -p ~/.local/bin; cp ~/real ~/.local/bin/ocsr; echo '  Desk       started'\n`,
        { mode: 0o755 },
      );
      m.install();
      writeFileSync(join(m.home, "real"), read(m.home, ".local/bin/ocsr"), { mode: 0o755 });
      m.uninstall();
      const git = (...a: string[]) =>
        execFileSync("git", ["-C", code, "-c", "user.name=t", "-c", "user.email=t@example.com", ...a]);
      git("init", "-q");
      git("add", "-A");
      git("commit", "-qm", "ocsr");
      writeFileSync(
        join(m.home, ".gitconfig"),
        `[url "${code}"]\n  insteadOf = https://github.com/saisandeshk/ocsr\n[safe]\n  directory = *\n`,
      );
      const l = laptop();
      l.link.add(`me@127.0.0.1:${m.port}`);
      await l.asked("host");
      l.link.answer([]);
      await l.asked("password");
      l.link.answer(["right"]);
      await l.asked("setup");
      assert.ok(!existsSync(join(m.home, "ocsr-code")), "nothing happens before the yes");
      l.link.answer([]);
      await l.is("up");
      assert.ok(l.seen.some((s) => s.add?.said.includes("Packages   installed 12 s")));
      assert.deepEqual(l.seen.filter((s) => s.add).at(-1)!.add!.done, ["found", "in", "set", "key", "up"]);
    });

    test("a desk that does not start says why, in its own words", async () => {
      const m = await there();
      await m.down();
      m.starts = false;
      writeFileSync(join(m.home, "broken"), "");
      const l = laptop();
      l.link.add(`me@127.0.0.1:${m.port}`);
      await l.asked("host");
      l.link.answer([]);
      await l.asked("password");
      l.link.answer(["right"]);
      assert.equal(
        (await l.failed()).text,
        "The desk on 127.0.0.1 does not start. ocsr does not start. Its disk is full.",
      );
    });

    /* ── Whose machine it is ─────────────────────────────────────────────── */

    test("a machine that ssh knows is not asked about, also when its list hides the names", async () => {
      const m = await there();
      const file = join(home, ".ssh/known_hosts");
      writeFileSync(file, `[127.0.0.1]:${m.port} ${m.host.public.trim()}\n`);
      execFileSync("ssh-keygen", ["-H", "-f", file], { stdio: "ignore" });
      assert.match(read(file), /^\|1\|/, "it hides the names");
      const l = laptop();
      l.link.add(`me@127.0.0.1:${m.port}`);
      await l.asked("password");
      l.link.answer(["right"]);
      await l.is("up");
      assert.equal(read(l.dir, "known_hosts"), "");
    });

    test("another key is refused, and only forgetting the machine lets it in again", async () => {
      const m = await there();
      const l = laptop();
      await l.in(m);
      await m.off();
      const before = m.host;
      m.host = ssh2.utils.generateKeyPairSync("ed25519");
      m.tried.length = 0;
      await m.on();
      const s = await l.is("down");
      assert.match(s.text!, /is not the machine that this laptop knows. Was it set up anew/);
      l.link.add(`me@127.0.0.1:${m.port}`);
      assert.equal((await l.failed()).code, "changed");
      assert.deepEqual(m.tried, [], "it has not been offered a key or a password");
      l.link.anew(`me@127.0.0.1:${m.port}`);
      assert.equal((await l.asked("host")).code, m.fingerprint());
      l.link.answer([]);
      await l.is("up"); // it still has the key of this laptop
      assert.notEqual(before, m.host);
      // Without saying so, it takes forgetting the machine.
      await m.off();
      m.host = before;
      await m.on();
      l.link.add(`me@127.0.0.1:${m.port}`);
      assert.equal((await l.failed()).code, "changed");
      await l.link.forget("atlas");
      assert.deepEqual(l.link.machines(), []);
      l.link.add(`me@127.0.0.1:${m.port}`);
      await l.asked("host");
      l.link.answer(null);
    });

    /* ── Every day ───────────────────────────────────────────────────────── */

    test("the network goes and comes: it finds its way back alone", async () => {
      const m = await there();
      const l = laptop();
      await l.in(m);
      const { origin } = l.link.config!;
      l.seen.length = 0;
      await m.off();
      await l.is("down");
      assert.match(l.link.status.text!, /lets nobody log in/);
      assert.equal(await l.desk(), 0, "no one is kept waiting");
      await m.on();
      await l.is("up", 6000);
      assert.equal(l.link.config!.origin, origin);
      assert.equal(await l.desk(), 200);
      // A moment without it alarms nobody.
      l.seen.length = 0;
      m.live.forEach((s) => s.destroy());
      await until("another connection", () => l.seen.some((s) => s.state === "up"));
      assert.ok(l.seen.every((s) => s.state !== "down"));
    });

    test("a machine that falls silent is noticed, and at once when someone looks", async (t) => {
      const m = await there();
      // The line in between can be stopped, as a laptop that sleeps or a VPN that ends stops it: nobody hears of it.
      let still = false;
      const pairs = new Set<Socket>();
      const stop = (on: boolean) => {
        still = on;
        pairs.forEach((s) => (on ? s.pause() : s.resume()));
      };
      const line = createServer((a) => {
        const b = connect(m.port, "127.0.0.1");
        for (const [x, y] of [
          [a, b],
          [b, a],
        ]) {
          x.on("data", (d) => y.write(d)).on("error", () => {});
          x.on("close", () => (pairs.delete(x), y.destroy()));
          pairs.add(x);
          if (still) x.pause();
        }
      }).listen(0, "127.0.0.1");
      t.after(() => (pairs.forEach((s) => s.destroy()), line.close()));
      await until("the line", () => line.listening);
      const port = (line.address() as any).port;
      const l = laptop();
      l.link.add(`me@127.0.0.1:${port}`);
      await l.asked("host");
      l.link.answer([]);
      await l.asked("password");
      l.link.answer(["right"]);
      await l.is("up");
      stop(true);
      const from = Date.now();
      await until("someone to notice", () => l.link.status.state !== "up", 17_000);
      assert.ok(Date.now() - from < 15_500, `it took ${Date.now() - from} ms`);
      stop(false);
      l.link.retry();
      await l.is("up", 12_000);
      await wait(200);
      stop(true);
      await wait(4000);
      const at = Date.now();
      l.link.retry(); // the laptop has woken
      await until("someone to notice", () => l.link.status.state !== "up", 4000);
      assert.ok(Date.now() - at < 3500, `it took ${Date.now() - at} ms`);
    });

    test("a desk that moved, or has a new key, is followed", async () => {
      const m = await there();
      const l = laptop();
      await l.in(m);
      const { origin } = l.link.config!;
      await m.up(await free());
      await until("the new port", () => l.file("atlas").includes(`port=${m.is.port}\n`));
      await until("the desk", async () => (await l.desk()) === 200);
      await m.up(m.is.port, "another-key-of-this-desk");
      await until("the new key", () => l.link.config!.key === "another-key-of-this-desk");
      assert.equal(await l.desk(), 200);
      assert.equal(l.link.config!.origin, origin, "drafts are kept by address");
    });

    test("a desk that was stopped stays so until someone asks", async () => {
      const m = await there();
      const l = laptop();
      await l.in(m);
      m.ran.length = 0;
      await m.down();
      const s = await l.is("down");
      assert.deepEqual([s.text, s.offer], ["Your desk is not running on atlas.", "start"]);
      l.link.retry(); // the window came to the front
      await wait(1800);
      assert.equal(m.desk, null);
      assert.ok(m.ran.every((r) => !/_hello$/.test(r)));
      l.link.retry(true);
      await l.is("up");
      assert.equal(await l.desk(), 200);
      // Opening the app is asking for it.
      await l.link.stop();
      await m.down();
      const next = laptop(l.dir);
      next.link.start();
      await next.is("up");
    });

    test("a key that is refused is not tried over and over", async () => {
      const m = await there();
      const l = laptop();
      await l.in(m);
      writeFileSync(join(m.home, ".ssh/authorized_keys"), "");
      m.tried.length = 0;
      m.live.forEach((s) => s.destroy());
      const s = await l.is("down");
      assert.deepEqual([s.text, s.offer], ["127.0.0.1 no longer lets this laptop in.", "again"]);
      for (let i = 0; i < 6; i++) {
        l.link.retry();
        await wait(300);
      }
      assert.deepEqual(m.tried, ["key"]);
      // Signing in once more is the whole remedy. The icon may be clicked again while one is typing.
      l.link.retry(true);
      await l.asked("password");
      const { connections } = m;
      l.link.start();
      await wait(200);
      assert.equal(m.connections, connections);
      l.link.answer(["right"]);
      await l.is("up");
      assert.equal(l.link.machines().length, 1);
    });

    test("a port that somebody else has is left to them, unless it is this desk", async (t) => {
      const m = await there();
      const l = laptop();
      await l.in(m);
      await l.link.stop();
      const port = Number(/local=(\d+)/.exec(l.file("atlas"))![1]);
      // Our own desk, through the tunnel of a browser's window.
      const other = await smallDesk(m.is.key, port, m.is.port);
      m.connections = 0;
      const b = laptop(l.dir);
      b.link.start();
      await b.is("up");
      assert.equal(b.link.config!.origin, `http://127.0.0.1:${port}`);
      assert.equal(m.connections, 0);
      await other.close(); // that window is closed: now it is our turn, at the same address
      await until("a connection of its own", () => m.connections > 0);
      await until("the desk", async () => (await b.desk()) === 200);
      assert.equal(b.link.config!.origin, `http://127.0.0.1:${port}`);
      await b.link.stop();
      // A stranger, who must not see the key.
      const heard: any[] = [];
      const stranger = http.createServer((q, r) => (heard.push(q.headers), r.end("{}"))).listen(port, "127.0.0.1");
      t.after(() => (stranger.close(), stranger.closeAllConnections()));
      await until("the stranger", () => stranger.listening);
      const c = laptop(l.dir);
      c.link.start();
      await c.is("up");
      assert.notEqual(c.link.config!.origin, `http://127.0.0.1:${port}`);
      assert.equal(await c.desk(), 200);
      assert.ok(heard.every((h) => !h.authorization));
    });

    test("two machines: one is added while the other is open, and one can go back", async () => {
      const [a, b] = [await there(), await there()];
      const l = laptop();
      await l.in(a);
      l.link.add(`ssh me@127.0.0.1 -p ${a.port}`, true); // the same line, pasted once more
      assert.deepEqual([l.link.status.state, l.link.status.add], ["up", undefined]);
      l.link.add(`me@127.0.0.1:${b.port}`, true); // from a link: that alone starts nothing
      assert.equal(l.link.status.state, "up");
      assert.equal(l.link.status.add?.waits, true);
      await wait(200);
      assert.equal(b.connections, 0);
      l.link.add(`me@127.0.0.1:${b.port}`);
      await l.asked("host");
      assert.equal(await l.desk(), 200, "the first one stays open meanwhile");
      l.link.answer([]);
      await l.asked("password");
      l.link.answer(["right"]);
      await until("the second", () => l.link.status.state === "up" && l.link.status.name === "atlas-2");
      assert.equal(await l.desk(), 200);
      assert.deepEqual(
        l.link.machines().map((m) => [m.name, m.used]),
        [
          ["atlas", false],
          ["atlas-2", true],
        ],
      );
      l.link.add(`me@127.0.0.1:${a.port}`, true);
      await until("the first again", () => l.link.status.state === "up" && l.link.status.name === "atlas");
      l.link.use("../../settings");
      assert.equal(l.link.status.name, "atlas");
      await l.link.forget("atlas");
      assert.equal(l.link.status.state, "none");
      assert.deepEqual(a.keys(), [], "the machine has forgotten the laptop too");
      // Someone writes in a terminal which one to use, and starts the app again.
      writeFileSync(join(l.dir, "settings"), "use=atlas-2\n");
      l.link.start();
      await l.is("up");
      assert.equal(l.link.status.name, "atlas-2");
    });

    test("someone impatient clicks everything many times", async () => {
      const m = await there();
      const l = laptop();
      const often = (f: () => void) => Array.from({ length: 12 }, f);
      often(() => l.link.add(`me@127.0.0.1:${m.port}`));
      await l.asked("host");
      often(() => l.link.answer([]));
      await l.asked("password");
      often(() => l.link.answer(["right"]));
      often(() => l.link.retry(true));
      await l.is("up");
      assert.deepEqual(
        m.tried.filter((x) => x !== "key"),
        ["password right"],
      );
      often(() => l.link.use("atlas"));
      often(() => l.link.retry(true));
      often(() => l.link.start());
      await l.is("up");
      await until("the desk", async () => (await l.desk()) === 200);
      await wait(500);
      assert.equal(m.live.size, 1, "one connection is left of all of them");
      assert.equal(m.keys().length, 1);
    });

    /* ── What the machine sends ──────────────────────────────────────────── */

    /** A tar as strangers might make it. */
    const tar = (files: Record<string, string>, kind = "0") => {
      const parts: Buffer[] = [];
      for (const [name, text] of Object.entries(files)) {
        const h = Buffer.alloc(512);
        h.write(name, 0);
        h.write("0000644\0", 100);
        h.write(Buffer.byteLength(text).toString(8).padStart(11, "0") + "\0", 124);
        h.write("        " + kind, 148);
        h.write("ustar  \0", 257);
        h.write(
          h
            .reduce((n, b) => n + b, 0)
            .toString(8)
            .padStart(6, "0") + "\0 ",
          148,
        );
        parts.push(h, Buffer.from(text), Buffer.alloc((512 - (Buffer.byteLength(text) % 512)) % 512));
      }
      return Buffer.concat([...parts, Buffer.alloc(1024)]);
    };
    test("the helper comes from the machine, and takes its place when no window is open on it", async (t) => {
      const { bring, settle, untar } = await import("../app/bring.js");
      for (const name of ["../x", "/x", "a/../../x", "a\\x", "C:x", "a/.", "x\n", ".ssh/x", "a//x"])
        assert.throws(() => untar(tar({ [name]: "x" })), /not ours/, name);
      assert.equal(untar(tar({ "helper/x": "/etc/passwd" }, "2")).size, 0, "links are left out");
      assert.throws(() => untar(Buffer.alloc(1024, "x")), /damaged/);
      // What `ocsr _bundle` really makes.
      const env = { ...process.env, HOME: home };
      const real = execFileSync("bash", [join(root, "ocsr"), "_bundle"], { env, maxBuffer: 1 << 26 });
      let send: Buffer = real;
      const asked: string[] = [];
      const s = http
        .createServer((q, r) => {
          asked.push(q.url!);
          if (q.headers.authorization !== "Bearer k") return void r.writeHead(401).end();
          r.end(send);
        })
        .listen(0, "127.0.0.1");
      t.after(() => (s.close(), s.closeAllConnections()));
      await until("the server", () => s.listening);
      const origin = `http://127.0.0.1:${(s.address() as any).port}`;
      const dir = join(scratch("ocsr-bring"), "ocsr");
      assert.equal(await bring(dir, origin, "k"), true);
      assert.equal(read(dir, "next/helper/desk.html"), readFileSync(join(root, "helper/desk.html"), "utf8"));
      assert.ok(!existsSync(join(dir, "helper")), "nothing changes under an open window");
      assert.equal(settle(dir), true);
      assert.equal(read(dir, "helper/desk.js"), readFileSync(join(root, "helper/desk.js"), "utf8"));
      assert.deepEqual(readdirSync(dir).sort(), ["helper", "version"], "and nothing that this laptop does not need");
      const version = read(dir, "version").trim();
      assert.match(version, /^[\da-f]{12}$/);
      assert.ok(!existsSync(join(dir, "next")));
      assert.ok(!(await bring(dir, origin, "k")), "the same again is nothing new");
      assert.equal(asked.at(-1), "/api/system/laptop?have=" + version);
      // Half of it, or something else entirely: what there was stays.
      send = gzipSync(tar({ "../../evil": "x", version: "1\n" }));
      await assert.rejects(bring(dir, origin, "k"));
      send = real.subarray(0, real.length >> 1);
      await assert.rejects(bring(dir, origin, "k"));
      assert.equal(settle(dir), false);
      assert.equal(read(dir, "version").trim(), version);
    });

    /* ── ~/.ssh/config, and the system's own ssh ─────────────────────────── */

    test("an alias of ~/.ssh/config leads where it says", async () => {
      const m = await there();
      const { config } = await import("../app/hosts.js");
      const file = join(home, ".ssh/config");
      mkdirSync(join(home, ".ssh/more"));
      writeFileSync(join(home, ".ssh/more/a.conf"), "Host lab-*\n  ProxyJump gate\n");
      appendFileSync(
        file,
        `Host lab\n  HostName 127.0.0.1\n  Port=${m.port}\n  User "me"\n  IdentityFile ~/.ssh/lab key\nHost *\n  ServerAliveInterval 60\n  ForwardAgent yes\nInclude more/*.conf\nMatch host gate\n  ProxyCommand x\n`,
      );
      assert.deepEqual(config("lab"), {
        host: "127.0.0.1",
        user: "me",
        port: m.port,
        files: [join(home, ".ssh/lab")],
        more: "",
      });
      assert.equal(config("lab-7").more, "ProxyJump");
      assert.equal(config("gate").more, "Match");
      const l = laptop();
      l.link.add("lab");
      await l.asked("host");
      l.link.answer([]);
      await l.asked("password");
      l.link.answer(["right"]);
      await l.is("up");
      assert.match(l.file("atlas"), /^to=lab$/m);
    });

    test("a real sshd, and OpenSSH's own client: keys that the laptop has already, and connections that are cut", async () => {
      const m = await there();
      const dir = scratch("ocsr-sshd");
      const port = await free();
      const keygen = (f: string, ...a: string[]) =>
        execFileSync("ssh-keygen", ["-q", "-t", "ed25519", "-N", "", "-f", f, ...a]);
      keygen(join(dir, "host"));
      keygen(join(dir, "mine"));
      const me = userInfo().username;
      appendFileSync(
        join(home, ".ssh/config"),
        `Host real\n  HostName 127.0.0.1\n  User ${me}\n  Port ${port}\n  IdentityFile ${dir}/mine\n`,
      );
      mkdirSync(join(m.home, ".ssh"), { recursive: true });
      writeFileSync(join(m.home, ".ssh/authorized_keys"), read(dir, "mine.pub"));
      writeFileSync(
        join(dir, "sshd"),
        `Port ${port}\nListenAddress 127.0.0.1\nHostKey ${dir}/host\nPidFile none\nAuthorizedKeysFile ${m.home}/.ssh/authorized_keys\nStrictModes no\nUsePAM no\nPasswordAuthentication no\nKbdInteractiveAuthentication no\nSetEnv "HOME=${m.home}"\n`,
      );

      const sshd = spawn("/usr/sbin/sshd", ["-D", "-e", "-f", join(dir, "sshd")], { stdio: "ignore" });
      process.once("exit", () => sshd.kill());
      try {
        await until("sshd", () => connects(port));
        // The laptop and the machine are one here, so the desk's own port is taken.
        await m.down();
        m.is.port = await free();
        m.socket = join(m.home, "desk.sock");
        m.desk = await smallDesk(m.is.key, m.is.port, m.is.port, false, m.socket);
        m.note();
        const l = laptop();
        mkdirSync(join(l.dir, "machines"), { recursive: true });
        writeFileSync(join(l.dir, "machines/atlas"), `key=${m.is.key}\nlocal=${await free()}\n`);
        // The laptop has a key that this machine takes: then not even a password is needed.
        l.link.add("real");
        const who = await l.asked("host");
        const shown = execFileSync("ssh-keygen", ["-lf", join(dir, "host.pub")], { encoding: "utf8" });
        assert.ok(shown.includes(who.code!), "what ./ocsr laptop prints is what the window shows");
        l.link.answer([]);
        await l.is("up");
        assert.equal(await l.desk(), 200);
        assert.ok(l.seen.every((s) => s.ask?.kind !== "password"));
        assert.equal(m.keys().length, 2);
        assert.deepEqual([m.desk.came.port, m.desk.came.socket > 0], [0, true], "a real sshd leads to the socket too");
        // The processes that hold this connection there are killed.
        const cut = () => {
          const all = execFileSync("ps", ["-eo", "pid=,ppid="], { encoding: "utf8" })
              .trim()
              .split("\n")
              .map((x) => x.trim().split(/\s+/).map(Number)),
            under = (p: number): number[] => all.filter((x) => x[1] === p).flatMap(([c]) => [c, ...under(c)]);
          for (const p of under(sshd.pid!)) process.kill(p, "SIGKILL");
        };
        l.seen.length = 0;
        cut();
        await l.see("the way back", () => l.seen.some((s) => s.state === "up"));
        assert.equal(await l.desk(), 200);
        await l.link.stop();

        // The same through the system's ssh, for those whose settings need it.
        writeFileSync(join(l.dir, "settings"), "use=atlas\nssh=system\n");
        writeFileSync(join(l.dir, "machines/atlas"), l.file("atlas").replace("to=real", `to=${me}@127.0.0.1:${port}`));
        const s = laptop(l.dir);
        s.link.start();
        await s.is("up");
        assert.equal(await s.desk(), 200);
        s.seen.length = 0;
        cut();
        await s.see("the way back", () => s.seen.some((x) => x.state === "up"));
        assert.equal(await s.desk(), 200);
      } finally {
        sshd.kill();
      }
    });
  });

  test("keys and small requests do not wait behind a large download", async () => {
    const m = await there();
    const l = laptop();
    await l.in(m);
    const { origin, key } = l.link.config!;
    const port = Number(new URL(origin).port);
    const ws = connect({ port, host: "127.0.0.1", noDelay: true });
    ws.write("GET /ws HTTP/1.1\r\nhost: x\r\nconnection: upgrade\r\nupgrade: echo\r\n\r\n");
    await new Promise((done) => ws.once("data", done));
    const took: number[] = [];
    let at = 0;
    ws.on("data", () => took.push(performance.now() - at));
    const type = setInterval(() => ws.write("k", () => (at = performance.now())), 30);
    const from = performance.now();
    const load = await fetch(origin + "/big/300000000", { headers: { authorization: "Bearer " + key } });
    const all = load.arrayBuffer();
    const small: number[] = [];
    for (let i = 0; i < 20; i++) {
      const t = performance.now();
      await Promise.all(Array.from({ length: 8 }, () => l.desk()));
      small.push(performance.now() - t);
    }
    assert.equal((await all).byteLength, 300_000_000, "every byte arrives");
    // On a busy computer everything takes longer. What waits behind the download would take about as long as that.
    const slow = (performance.now() - from) / 10;
    clearInterval(type);
    ws.destroy();
    const worst = (a: number[]) => a.sort((x, y) => x - y)[Math.floor(a.length * 0.9)];
    assert.ok(worst(took) < Math.max(150 * patience, slow), `a key took ${worst(took)} ms`);
    assert.ok(worst(small) < Math.max(500 * patience, slow), `eight small requests took ${worst(small)} ms`);
  });
});

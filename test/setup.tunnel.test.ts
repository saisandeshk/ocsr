// What the laptop does when the desk behind the tunnel moves, stops, or finds its port taken. No browser: an open window is a lock.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { mkdirSync, readFileSync, symlinkSync, unlinkSync, writeFileSync } from "node:fs";
import { createServer } from "node:net";
import { hostname } from "node:os";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { free, patience, script, until, wait, world } from "./lib/setup.ts";

const read = (f: string) => readFileSync(f, "utf8");
const answers = (port: number) =>
  fetch(`http://127.0.0.1:${port}/health`).then(
    (r) => r.ok,
    () => false,
  );

describe("the tunnel", { concurrency: false, timeout: 60_000 * patience }, () => {
  let w: Awaited<ReturnType<typeof world>>;
  const known = () =>
    read(join(w.laptop.share, "machines", read(join(w.laptop.share, "settings")).match(/use=(.*)/)![1]));
  const up = () => until(`the tunnel to be up, it is: ${w.laptop.state()}`, () => w.laptop.state().startsWith("up"));
  before(async () => {
    w = await world();
    script(join(w.laptop.bin, "brave-browser"), "exit 0");
    await w.machine.ocsr();
    await w.net.up();
    const r = await w.laptop.first("add", w.laptop.address);
    assert.equal(r.code, 0, r.all);
    await up();
    mkdirSync(join(w.laptop.share, "profile"), { recursive: true });
    symlinkSync(`${hostname()}-${process.pid}`, join(w.laptop.share, "profile/SingletonLock")); // what a running browser leaves there
  });
  after(() => w.close());

  test("follows the desk to another port", async () => {
    const file = join(w.machine.home, "ocsr/config.json");
    writeFileSync(file, JSON.stringify({ ...JSON.parse(read(file)), port: (w.machine.port = await free()) }, null, 2));
    assert.equal((await w.machine.ocsr("restart")).code, 0);
    assert.ok(await answers(w.machine.port));
    await until("the new port", () => known().includes(`port=${w.machine.port}\n`));
    await until("the desk on the laptop", () => answers(Number(known().match(/local=(\d+)/)![1])));
    await up();
  });
  test("does not start a desk that was stopped on purpose, until someone opens it", async () => {
    await w.machine.ocsr("down");
    await until("the reason", () => /^down ocsr is not running/.test(w.laptop.state()));
    await wait(2500);
    assert.ok(!(await answers(w.machine.port)), "an open window does not start it again");
    await w.laptop.ocsr("open");
    await up();
    assert.ok(await answers(w.machine.port));
    await w.laptop.ocsr("stop");
    await w.machine.ocsr("down");
    await w.laptop.ocsr("open");
    await up();
    assert.ok(await answers(w.machine.port), "nor does the tunnel have to be there");
  });
  test("goes around a port that is taken on the laptop", async () => {
    await w.laptop.ocsr("stop");
    const port = Number(known().match(/local=(\d+)/)![1]);
    const s = createServer().listen(port, "127.0.0.1").unref();
    await until("the port", () => s.listening);
    await w.laptop.ocsr("open");
    await up();
    assert.doesNotMatch(known(), new RegExp(`local=${port}\\n`));
    s.close();
  });
  test("ends when the last window has closed", async () => {
    unlinkSync(join(w.laptop.share, "profile/SingletonLock"));
    await until("the end", () => w.laptop.state().startsWith("off"), 25_000);
    assert.ok(!(await answers(Number(known().match(/local=(\d+)/)![1]))), "the tunnel is gone too");
  });
});

test(
  "a browser on a laptop with nothing of ocsr on it: one line of ssh, and the address",
  { timeout: 60_000 * patience },
  async (t) => {
    const w = await world();
    t.after(() => w.close());
    await w.machine.ocsr();
    await w.net.up();
    // As the machine prints it to somebody who has come to it with ssh.
    const at = w.laptop.address.split(":").pop()!;
    w.machine.env.SSH_CONNECTION = `127.0.0.1 5 192.0.2.7 ${at}`;
    const said = await w.machine.ocsr("laptop");
    const line = /^ *(ssh -t -L .*)$/m.exec(said.out)?.[1];
    const me = w.laptop.address.split("@")[0];
    const p = w.machine.port;
    assert.equal(line, `ssh -t -L ${p}:127.0.0.1:${p} -p ${at} ${me}@192.0.2.7 "~/.local/bin/ocsr tab"`);
    // Here both computers are one, so the laptop's end of the way needs another port, and nobody sits at a terminal.
    const here = await free();
    const words = ["-tt", "-L", `${here}:127.0.0.1:${p}`, "-p", at, `${me}@127.0.0.1`, "~/.local/bin/ocsr tab"];
    const ssh = spawn(join(w.laptop.bin, "ssh"), words, { env: w.laptop.env, stdio: ["pipe", "pipe", "pipe"] });
    t.after(() => ssh.kill());
    let out = "";
    ssh.stdout.on("data", (d) => (out += d));
    ssh.stderr.on("data", (d) => (out += d));
    const url = await until(
      "the address: " + out,
      () => new RegExp(`http://127\\.0\\.0\\.1:${p}/\\?key=\\S+`).exec(out)?.[0],
    );
    const r = await fetch(url.replace(`:${p}`, `:${here}`), { redirect: "manual" });
    assert.equal(r.status, 303);
    const cookie = r.headers.get("set-cookie")!;
    assert.match(cookie, /Max-Age=31536000/, "the browser remembers it");
    const get = (path: string) =>
      fetch(`http://127.0.0.1:${here}${path}`, { headers: { cookie: cookie.split(";")[0] } });
    assert.match(await (await get("/")).text(), /<div id="app">/);
    // The browser can make a window of it.
    const m = await (await get("/manifest.webmanifest")).json();
    for (const i of m.icons) assert.equal((await get(i.src)).headers.get("content-type"), i.type);
    ssh.kill();
    await until("the end of the way", async () => !(await answers(here)));
    assert.ok(await answers(p), "the desk goes on");
  },
);

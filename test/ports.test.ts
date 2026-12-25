import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import http, { type IncomingHttpHeaders, type RequestListener } from "node:http";
import https from "node:https";
import type { AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { WebSocket, WebSocketServer } from "ws";
import { enter, named, plain, portOf, through } from "../shared/ports.ts";
import { called } from "../server/modules/ports.ts";
import { startDesk, type Desk } from "./lib/desk.ts";

// Programs of the reader's, reached through the desk under a name of their own.
let d: Desk;
const servers: http.Server[] = [];
before(async () => {
  d = await startDesk();
});
after(async () => {
  for (const s of servers) s.close();
  await d.stop();
});
const serve = async (f: RequestListener, host = "127.0.0.1", port = 0) => {
  const s = http.createServer(f);
  servers.push(s);
  await new Promise<void>((done) => s.listen(port, host, done));
  return (s.address() as AddressInfo).port;
};
type Answer = { status: number; headers: IncomingHttpHeaders; text: string };
/** What a browser does at the other end of the tunnel: it asks the desk's port for a name. */
const get = (name: string, path = "/", o: { method?: string; headers?: Record<string, string>; body?: string } = {}) =>
  new Promise<Answer>((done, fail) => {
    const r = http.request(
      { port: d.port, host: "127.0.0.1", path, method: o.method, headers: { host: `${name}:${d.port}`, ...o.headers } },
      (r) => {
        let text = "";
        r.setEncoding("utf8");
        r.on("data", (x) => (text += x));
        r.on("end", () => done({ status: r.statusCode!, headers: r.headers, text }));
      },
    );
    r.on("error", fail);
    r.end(o.body);
  });
/** Goes in the way the app does, and gives the cookie that keeps the door open. */
async function comeIn(address: string) {
  const go = await fetch(`${d.base}/api/ports/go?to=${encodeURIComponent(address)}`, {
    redirect: "manual",
    headers: { Authorization: "Bearer " + d.key },
  });
  const way = new URL(go.headers.get("location")!);
  const r = await get(way.hostname, way.pathname + way.search);
  assert.equal(r.status, 303);
  return { name: way.hostname, to: r.headers.location!, cookie: r.headers["set-cookie"]![0].split(";")[0] };
}

test("an address on the machine has a name on the laptop, and people see the first one", () => {
  const desk = "http://127.0.0.1:4747";
  for (const [here, there] of [
    ["http://localhost:8080/a?b=1#c", "http://p8080.localhost:4747/a?b=1#c"],
    ["http://127.0.0.1:3000/", "http://p3000.localhost:4747/"],
    ["https://localhost:8443/x", "http://s8443.localhost:4747/x"],
    ["http://localhost/", "http://p80.localhost:4747/"],
  ]) {
    assert.equal(through(here, desk), there);
    assert.equal(plain(there), here.replace("127.0.0.1", "localhost"));
    assert.equal(plain(enter(here, desk)), here.replace("127.0.0.1", "localhost"));
  }
  for (const other of [
    "https://example.com/localhost:80",
    "http://localhost.evil.com/",
    "http://10.0.0.1:80/",
    "ftp://localhost/",
  ]) {
    assert.equal(portOf(other), null, other);
    assert.equal(enter(other, desk), other);
    assert.equal(plain(other), other);
  }
  for (const no of [
    "p0.localhost:1",
    "p70000.localhost",
    "p80.localhost.evil.com",
    "xp80.localhost",
    "localhost:4747",
    "",
    undefined,
  ])
    assert.equal(named(no), null, String(no));
});

test("a program is reached with the desk's word and not without, and sees a visitor who came straight to it", async () => {
  let seen: IncomingHttpHeaders = {};
  const port = await serve((req, res) => {
    seen = req.headers;
    res.setHeader("X-Said", "hello").end(`${req.method} ${req.url}`);
  });
  const locked = await get(`p${port}.localhost`);
  assert.deepEqual([locked.status, /locked/.test(locked.text)], [401, true]);
  assert.equal((await get(`p${port}.localhost`, "/.ocsr/in?pass=wrong&to=/")).status, 401);
  assert.equal(
    (await fetch(`${d.base}/api/ports/go?to=http://localhost:${port}/`, { redirect: "manual" })).status,
    401,
  );

  const { name, to, cookie } = await comeIn(`http://localhost:${port}/deep/page?q=a%20b`);
  assert.deepEqual([name, to], [`p${port}.localhost`, "/deep/page?q=a%20b"]);
  const own = `http://p${port}.localhost:${d.port}`;
  const r = await get(name, to, {
    method: "POST",
    headers: { cookie: `a=1; ${cookie}; b=2`, origin: own, referer: own + "/from?x=1", "content-length": "0" },
  });
  assert.deepEqual([r.status, r.text, r.headers["x-said"]], [200, "POST /deep/page?q=a%20b", "hello"]);
  assert.equal(r.headers["x-content-type-options"], undefined, "nothing is added to its answers");
  assert.deepEqual(
    [seen.host, seen.cookie, seen.origin, seen.referer],
    [`localhost:${port}`, "a=1; b=2", `http://localhost:${port}`, `http://localhost:${port}/from?x=1`],
  );
  const asks = { "access-control-request-method": "POST", origin: "null", "sec-fetch-site": "cross-site" };
  assert.equal(
    (await get(name, "/", { method: "OPTIONS", headers: asks })).text,
    "OPTIONS /",
    "the browser's own question",
  );
  assert.equal((await get(name, "/", { method: "OPTIONS" })).status, 401);
  const orders = { cookie, "sec-fetch-site": "cross-site", "content-length": "0" };
  assert.equal((await get(name, "/", { method: "POST", headers: orders })).status, 403, "another site gives no orders");
});

test("what it answers leads back through the desk: redirects, cookies, and who may frame it", async () => {
  const port = await serve((req, res) =>
    req.url === "/away"
      ? res.writeHead(302, { Location: "https://example.com/" }).end()
      : res
          .writeHead(302, {
            Location: `http://localhost:${port}/next?a=1`,
            "Set-Cookie": ["s=1; Path=/; Domain=localhost; HttpOnly", "t=2"],
            "X-Frame-Options": "DENY",
            "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; img-src *",
            "Access-Control-Allow-Origin": "http://localhost:5173",
          })
          .end(),
  );
  const { name, cookie } = await comeIn(`http://127.0.0.1:${port}/`);
  const r = await get(name, "/", { headers: { cookie } });
  assert.equal(r.headers.location, `http://p${port}.localhost:${d.port}/next?a=1`);
  assert.deepEqual(r.headers["set-cookie"], ["s=1; Path=/; HttpOnly", "t=2"]);
  assert.equal(r.headers["x-frame-options"], undefined);
  assert.equal(r.headers["content-security-policy"], "default-src 'self'; img-src *");
  assert.equal(r.headers["access-control-allow-origin"], `http://p5173.localhost:${d.port}`);
  assert.equal((await get(name, "/away", { headers: { cookie } })).headers.location, "https://example.com/");
});

test("large bodies pass both ways, and a stream arrives while it is being written", async () => {
  let more = () => {};
  const port = await serve((req, res) => {
    if (req.method === "POST") return void req.pipe(res);
    res.writeHead(200, { "Content-Type": "text/event-stream" });
    res.write("data: first\n\n");
    more = () => res.end("data: last\n\n");
  });
  const { name, cookie } = await comeIn(`http://localhost:${port}/`);
  const body = "0123456789".repeat(400_000);
  assert.equal((await get(name, "/", { method: "POST", headers: { cookie }, body })).text, body);
  const parts = await new Promise<string[]>((done, fail) => {
    const got: string[] = [];
    http
      .get({ port: d.port, host: "127.0.0.1", headers: { host: `${name}:${d.port}`, cookie } }, (r) => {
        r.on("data", (x) => {
          got.push(String(x));
          more(); // it ends only once its beginning has arrived
        });
        r.on("end", () => done(got));
      })
      .on("error", fail);
  });
  assert.deepEqual(parts, ["data: first\n\n", "data: last\n\n"]);
});

test("WebSockets go through, with the cookie or the helper's word", async () => {
  const s = http.createServer();
  servers.push(s);
  const sockets = new WebSocketServer({ server: s });
  let from: string | undefined;
  sockets.on("connection", (ws, req) => {
    from = req.headers.origin;
    ws.send("hello");
    ws.on("message", (m) => ws.send(`${m}!`));
  });
  await new Promise<void>((done) => s.listen(0, "127.0.0.1", done));
  const port = (s.address() as AddressInfo).port;
  const { name, cookie } = await comeIn(`http://localhost:${port}/`);
  const open = (headers: Record<string, string>) =>
    new Promise<string[]>((done, fail) => {
      const heard: string[] = [];
      const ws = new WebSocket(`ws://127.0.0.1:${d.port}/chat`, { headers: { host: `${name}:${d.port}`, ...headers } });
      ws.on("message", (m) => {
        heard.push(String(m));
        if (heard.length === 1) ws.send("and you");
        else ws.close();
      });
      ws.on("close", () => done(heard));
      ws.on("error", fail);
    });
  const origin = `http://p${port}.localhost:${d.port}`;
  assert.deepEqual(await open({ cookie, origin }), ["hello", "and you!"]);
  assert.equal(from, `http://localhost:${port}`);
  assert.deepEqual(await open({ "x-ocsr-pass": cookie.split("=")[1] }), ["hello", "and you!"]);
  await assert.rejects(open({}), /401/);
});

test("before the program runs the page says so, and it opens once it does", async () => {
  const port = await serve(() => {});
  await new Promise((done) => servers.pop()!.close(done));
  const { name, cookie } = await comeIn(`http://localhost:${port}/`);
  const r = await get(name, "/", { headers: { cookie } });
  assert.equal(r.status, 502);
  assert.match(r.text, new RegExp(`Nothing answers at localhost:${port} yet[\\s\\S]*location\\.reload`));
  assert.equal((await get(name, "/.ocsr/up", { headers: { cookie } })).text, "no");
  await serve((_, res) => void res.end("here now"), "::1", port); // some listen on this address only
  assert.equal((await get(name, "/.ocsr/up", { headers: { cookie } })).text, "yes");
  assert.equal((await get(name, "/", { headers: { cookie } })).text, "here now");
  const desk = await comeIn(`http://localhost:${d.port}/`);
  assert.match((await get(desk.name, "/", { headers: { cookie: desk.cookie } })).text, /the desk itself/);
});

test("https with a certificate of one's own", { skip: !hasOpenssl() }, async () => {
  const dir = mkdtempSync(join(tmpdir(), "ocsr-cert-"));
  const file = (n: string) => join(dir, n);
  execFileSync(
    "openssl",
    [
      "req",
      "-x509",
      "-newkey",
      "rsa:2048",
      "-nodes",
      "-keyout",
      file("k"),
      "-out",
      file("c"),
      "-days",
      "2",
      "-subj",
      "/CN=localhost",
    ],
    { stdio: "ignore" },
  );
  const s = https.createServer({ key: readFileSync(file("k")), cert: readFileSync(file("c")) }, (_, res) =>
    res.end("private"),
  );
  servers.push(s);
  await new Promise<void>((done) => s.listen(0, "127.0.0.1", done));
  const { port } = s.address() as AddressInfo;
  const { name, cookie } = await comeIn(`https://localhost:${port}/`);
  assert.equal(name, `s${port}.localhost`);
  assert.equal((await get(name, "/", { headers: { cookie } })).text, "private");
  const other = await comeIn(`http://localhost:${port}/`);
  assert.equal((await get(other.name, "/", { headers: { cookie: other.cookie } })).status, 502);
  rmSync(dir, { recursive: true });
});
function hasOpenssl() {
  try {
    execFileSync("openssl", ["version"], { stdio: "ignore" });
    return true;
  } catch {
    return false;
  }
}

test("a program that begins to listen in a workspace is announced, and others are not", async () => {
  const heard: any[] = [];
  const ws = new WebSocket(`ws://127.0.0.1:${d.port}/ws/events`, { headers: { Authorization: "Bearer " + d.key } });
  ws.on("message", (m) => {
    const e = JSON.parse(String(m));
    if (e.name === "port") heard.push(e);
  });
  await new Promise((done) => ws.on("open", done));
  await new Promise((done) => setTimeout(done, 1500));
  const id = (await d.api("POST", "/workspaces", { name: "Serves" })).data.id;
  const start = (port: number, env: Record<string, string>) =>
    spawn(process.execPath, ["-e", `require("http").createServer(() => {}).listen(${port}, "127.0.0.1")`], {
      env: { PATH: process.env.PATH, ...env },
      stdio: "ignore",
    });
  const free = async (from: number) => {
    for (let p = from; ; p++)
      try {
        await serve(() => {}, "127.0.0.1", p);
        await new Promise((done) => servers.pop()!.close(done));
        return p;
      } catch {
        servers.pop();
      }
  };
  const mine = await free(8310);
  const other = await free(mine + 1);
  const all = [start(mine, { OCSR_WORKSPACE: id }), start(other, {})];
  try {
    for (let i = 0; i < 100 && !heard.length; i++) await new Promise((done) => setTimeout(done, 100));
    assert.deepEqual(
      heard.map((e) => [e.workspace, e.port, e.title]),
      [[id, mine, undefined]],
    );
    assert.equal(heard[0].by, "node");
    assert.equal(called(["/usr/bin/python3.12", "-u", "/home/x/server.py", "80"]), "server.py");
    assert.equal(called(["python3", "-m", "http.server"]), "http.server");
    assert.equal(called(["python3", "-c", "import http.server"]), "python3");
    assert.equal(called(["./server", "8080"]), "server");
    assert.deepEqual(
      (await d.api("GET", "/ports")).data
        .filter((p: any) => p.port === mine || p.port === other)
        .map((p: any) => p.port),
      [mine],
    );
  } finally {
    all.forEach((p) => p.kill());
    ws.close();
  }
});

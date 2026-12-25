// Taking files, archives and code from the web into a workspace: what an address offers, archives from strangers, collisions.
import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, readlinkSync, statSync, writeFileSync } from "node:fs";
import { createServer, type IncomingMessage, type Server, type ServerResponse } from "node:http";
import type { AddressInfo } from "node:net";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { fileAt, offerOf } from "../shared/take.ts";
import { type Desk, startDesk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";
process.env.OCSR_ALLOW_PRIVATE = "1"; // these files are served from this machine
const { safe, unpack } = await import("../server/modules/take/archive.ts");
const { gist, part, received, whole } = await import("../server/modules/take/code.ts");

test("what an address has for a workspace", () => {
  const is = (href: string, type?: string) => {
    const o = offerOf(href, type);
    return o && [o.what, o.name, o.at, o.raw ?? o.url];
  };
  const gh = "https://github.com/";
  for (const [href, ...said] of [
    [
      "http://csapp.cs.cmu.edu/3e/datalab-handout.tar",
      "file",
      "datalab-handout.tar",
      undefined,
      "http://csapp.cs.cmu.edu/3e/datalab-handout.tar",
    ],
    [gh + "mit-pdos/xv6-riscv", "repository", "xv6-riscv", undefined, gh + "mit-pdos/xv6-riscv.git"],
    [gh + "mit-pdos/xv6-riscv/", "repository", "xv6-riscv", undefined, gh + "mit-pdos/xv6-riscv.git"],
    [gh + "o/r/tree/main", "repository", "r", "main", gh + "o/r.git"],
    [gh + "o/r/tree/main/src/lib", "folder", "lib", "main/src/lib", gh + "o/r.git"],
    [gh + "o/r/blob/main/a%20b.c", "file", "a b.c", "main/a b.c", "https://raw.githubusercontent.com/o/r/main/a%20b.c"],
    [gh + "o/r/archive/refs/heads/main.zip", "file", "main.zip", undefined, gh + "o/r/archive/refs/heads/main.zip"],
    [
      "https://gist.github.com/karpathy/d4dee566867f8291f086",
      "code",
      "gist",
      undefined,
      "https://gist.github.com/d4dee566867f8291f086.git",
    ],
    ["https://gitlab.com/a/b/c/-/tree/main/x", "folder", "x", "main/x", "https://gitlab.com/a/b/c.git"],
    ["https://codeberg.org/o/r/src/branch/main/x", "code", "x", "main/x", "https://codeberg.org/o/r.git"],
    [
      "https://www.dropbox.com/s/abc/hw1.zip?dl=0",
      "file",
      "hw1.zip",
      undefined,
      "https://www.dropbox.com/s/abc/hw1.zip?dl=1",
    ],
  ] as const)
    assert.deepEqual(is(href), said, href);
  for (const x of [
    gh + "o/r/issues/3",
    gh + "topics/c",
    gh + "o",
    "https://x.org/a.html",
    "https://x.org/a.exe",
    "file:///etc/a.zip",
  ])
    assert.equal(offerOf(x), undefined, x);
  assert.equal(offerOf("https://x.org/main.c"), undefined, "a page like any other, as long as nobody knows better");
  assert.equal(offerOf("https://x.org/main.c", "text/plain")?.name, "main.c");
  assert.equal(offerOf("https://x.org/", "text/plain"), undefined);
  // Opened from a pasted link, these are pages with something on them, not files.
  for (const x of [
    "https://www.dropbox.com/s/abc/hw1.zip?dl=0",
    gh + "o/r/blob/main/x.csv",
    "https://huggingface.co/o/m/blob/main/x.safetensors",
  ])
    assert.equal(fileAt(x), undefined, x);
});

/* ── Archives ────────────────────────────────────────────────────────────── */

const dir = scratch("ocsr-take");
/** Writes archives as other programs do. `items`: name → text, or [text, mode], or {link}. */
function pack(name: string, items: Record<string, string | [string, number] | { link: string; hard?: boolean }>) {
  const file = join(dir, name);
  const python = `
import sys, json, io, zipfile, tarfile, stat
name, items = sys.argv[1], json.load(sys.stdin)
def each():
    for k, v in items.items():
        if isinstance(v, dict): yield k, v["link"], None, v
        elif isinstance(v, list): yield k, v[0], v[1], None
        else: yield k, v, None, None
if ".zip" in name:
    z = zipfile.ZipFile(name, "w", zipfile.ZIP_DEFLATED)
    for k, text, mode, link in each():
        i = zipfile.ZipInfo(k)
        i.compress_type = zipfile.ZIP_DEFLATED
        if link: i.create_system = 3; i.external_attr = (stat.S_IFLNK | 0o777) << 16
        elif mode: i.create_system = 3; i.external_attr = (stat.S_IFREG | mode) << 16
        else: i.create_system = 0
        z.writestr(i, text)
    z.close()
else:
    how = {"gz": "gz", "xz": "xz", "bz2": "bz2"}.get(name.rsplit(".", 1)[1], "")
    t = tarfile.open(name, "w:" + how)
    for k, text, mode, link in each():
        i = tarfile.TarInfo(k)
        i.mode = mode or 0o644
        if link:
            i.type = tarfile.LNKTYPE if link.get("hard") else tarfile.SYMTYPE
            i.linkname = text
            t.addfile(i)
        elif k.endswith("/"): i.type = tarfile.DIRTYPE; t.addfile(i)
        else:
            d = text.encode()
            i.size = len(d)
            t.addfile(i, io.BytesIO(d))
    t.close()
`;
  execFileSync("python3", ["-c", python, file], { input: JSON.stringify(items) });
  return file;
}
let n = 0;
const into = () => {
  const d = join(dir, "out" + ++n);
  mkdirSync(d);
  return d;
};
const all = (d: string): string[] =>
  (readdirSync(d, { recursive: true }) as string[])
    .filter((p) => !statSync(join(d, p), { throwIfNoEntry: false })?.isDirectory())
    .sort();
const plenty = { bytes: 1 << 30, files: 10_000 };

describe("archives", () => {
  const lab = {
    "lab/README": "Read this.\n",
    "lab/bits.c": "int x;\n",
    "lab/driver.pl": ["#!/usr/bin/perl\n", 0o755],
    "lab/ünï/ñ — 1.txt": "x",
    [`lab/${"long".repeat(20)}/${"name".repeat(30)}.txt`]: "y",
    "lab/empty/": "",
    "lab/latest": { link: "ünï" },
  } as Parameters<typeof pack>[1];
  for (const name of ["lab.zip", "lab.tar", "lab.tar.gz", "lab.tar.xz", "lab.tar.bz2"])
    test(name, async () => {
      const d = into();
      const r = (await unpack(pack(name, lab), d, plenty))!;
      assert.deepEqual([r.top, r.left], [["lab"], 0]);
      assert.equal(readFileSync(join(d, "lab/bits.c"), "utf8"), "int x;\n");
      assert.equal(readFileSync(join(d, "lab/latest/ñ — 1.txt"), "utf8"), "x", "through its link");
      assert.equal(readFileSync(join(d, `lab/${"long".repeat(20)}/${"name".repeat(30)}.txt`), "utf8"), "y");
      assert.ok(statSync(join(d, "lab/empty")).isDirectory());
      assert.deepEqual(
        [statSync(join(d, "lab/driver.pl")).mode & 0o777, statSync(join(d, "lab/bits.c")).mode & 0o777],
        [0o755, 0o644],
      );
    });

  for (const name of ["bad.zip", "bad.tar.gz"])
    test(`${name}: nothing leaves its folder`, async () => {
      const d = into();
      const outside = join(dir, "outside");
      mkdirSync(outside, { recursive: true });
      const r = (await unpack(
        pack(name, {
          "../evil.txt": "1",
          "a/../../evil.txt": "2",
          "a\\..\\..\\evil.txt": "3",
          "/absolute.txt": "kept inside",
          "C:\\drive.txt": "kept inside",
          "a/out": { link: outside },
          "a/up": { link: "../../outside" },
          "a/out/through.txt": "4",
          "a/up/through.txt": "5",
          "a/ok": { link: "good.txt" },
          "a/good.txt": "good",
          "a/.git/config": "[core]\n\tfsmonitor = touch /tmp/owned\n",
          "a/.ocsr/workspace.json": "{}",
          "__MACOSX/a/._good.txt": "junk",
          "a/.DS_Store": "junk",
        }),
        d,
        plenty,
      ))!;
      assert.deepEqual(readdirSync(outside), []);
      assert.ok(!existsSync(join(dir, "evil.txt")) && !existsSync("/absolute.txt"));
      assert.equal(readFileSync(join(d, "absolute.txt"), "utf8"), "kept inside");
      assert.equal(readFileSync(join(d, "drive.txt"), "utf8"), "kept inside");
      assert.equal(readlinkSync(join(d, "a/ok")), "good.txt");
      // What was to be written through a link stands in a folder of that name, and the link is left out.
      assert.equal(readFileSync(join(d, "a/out/through.txt"), "utf8"), "4");
      assert.ok(statSync(join(d, "a/out")).isDirectory());
      assert.ok(!existsSync(join(d, "a/.git")) && !existsSync(join(d, "a/.ocsr")) && !existsSync(join(d, "__MACOSX")));
      assert.equal(r.left, 5);
    });
  test("a hard link cannot name a file outside", async () => {
    const d = into();
    const r = (await unpack(
      pack("hard.tar", {
        "a/x": "x",
        "a/y": { link: "a/x", hard: true },
        "a/z": { link: "../../../etc/passwd", hard: true },
      }),
      d,
      plenty,
    ))!;
    assert.deepEqual([all(d), r.left], [["a/x", "a/y"], 0]);
  });
  test("one that grows without end is stopped", async () => {
    const big = { "a/zeros": "0".repeat(3 << 20), "a/more": "0".repeat(3 << 20) };
    for (const name of ["big.zip", "big.tar.gz"])
      await assert.rejects(unpack(pack(name, big), into(), { bytes: 4 << 20, files: 100 }), /takes more room/);
    const many = Object.fromEntries(Array.from({ length: 50 }, (_, i) => ["f" + i, ""]));
    await assert.rejects(unpack(pack("many.zip", many), into(), { bytes: 1 << 20, files: 20 }), /too many files/);
  });
  test("files keep their dates, which make goes by", async () => {
    const when = new Date(2019, 11, 16, 10, 30, 20);
    for (const name of ["dates.zip", "dates.tar.gz"]) {
      const file = join(dir, name);
      const python = `
import sys, time, zipfile, tarfile, io
name, at = sys.argv[1], float(sys.argv[2])
if name.endswith("zip"):
    z = zipfile.ZipFile(name, "w")
    z.writestr(zipfile.ZipInfo("a/old.c", time.localtime(at)[:6]), "x")
    z.writestr(zipfile.ZipInfo("a/none.c"), "x")
    z.close()
else:
    t = tarfile.open(name, "w:gz")
    for n, when in (("a/old.c", at), ("a/none.c", 0)):
        i = tarfile.TarInfo(n); i.size = 1; i.mtime = when
        t.addfile(i, io.BytesIO(b"x"))
    t.close()
`;
      execFileSync("python3", ["-c", python, file, String(when.getTime() / 1000)]);
      const d = into();
      await unpack(file, d, plenty);
      assert.equal(statSync(join(d, "a/old.c")).mtimeMs, when.getTime(), name);
      assert.ok(Date.now() - statSync(join(d, "a/none.c")).mtimeMs < 60_000, "without a date, it is of today");
    }
  });
  test("large files are written as they come, and compared with what they should be", async () => {
    const text = "0123456789abcdef".repeat(400_000); // more than is read at once
    for (const name of ["large.zip", "large.tar.gz"]) {
      const d = into();
      await unpack(pack(name, { "a/large.txt": text }), d, plenty);
      assert.equal(readFileSync(join(d, "a/large.txt"), "utf8"), text);
    }
  });
  test("a damaged one says so; a locked one too", async () => {
    for (const name of ["lab.zip", "lab.tar.gz", "lab.tar.xz"]) {
      const b = readFileSync(pack(name, lab));
      const cut = join(dir, "cut-" + name);
      writeFileSync(cut, b.subarray(0, b.length - 60));
      await assert.rejects(unpack(cut, into(), plenty), /damaged/, name);
    }
    const b = readFileSync(pack("locked.zip", { "a/x": "x" }));
    b[b.indexOf("PK\x01\x02") + 8] |= 1;
    writeFileSync(join(dir, "locked.zip"), b);
    await assert.rejects(unpack(join(dir, "locked.zip"), into(), plenty), /locked with a password/);
    await assert.rejects(unpack(join(dir, "locked.zip"), into(), { ...plenty, signal: AbortSignal.abort() }), {
      name: "AbortError",
    });
    writeFileSync(join(dir, "page.zip"), "<!doctype html>");
    await assert.rejects(unpack(join(dir, "page.zip"), into(), plenty), /not an archive/);
  });
  test("one file made smaller is no archive", async () => {
    execFileSync("sh", ["-c", `printf 'just a text\\n' | gzip > "${dir}/one.gz"`]);
    assert.equal(await unpack(join(dir, "one.gz"), into(), plenty), null);
  });
  test("names", () => {
    assert.deepEqual(["./a//b/", "a\\b", "../a", "a/..", "x\0y", "c:/x"].map(safe), ["a/b", "a/b", "", "", "", "x"]);
  });
});

/* ── Into a workspace ────────────────────────────────────────────────────── */

let d: Desk;
let web: Server;
let at = "";
const pages: Record<string, (q: IncomingMessage, r: ServerResponse) => unknown> = {};
before(async () => {
  web = createServer((q, r) =>
    (pages[new URL(q.url!, "http://x").pathname] ?? ((_, r) => r.writeHead(404).end()))(q, r),
  ).listen(0, "127.0.0.1");
  await new Promise((go) => web.on("listening", go));
  at = `http://127.0.0.1:${(web.address() as AddressInfo).port}`;
  d = await startDesk({ env: { OCSR_ALLOW_PRIVATE: "1" } });
});
after(() => {
  web.closeAllConnections();
  web.close();
  return d.stop();
});
const serve = (path: string, body: Buffer | string, headers: Record<string, string> = {}) => {
  pages[path] = (_, r) => r.writeHead(200, { "Content-Type": "application/octet-stream", ...headers }).end(body);
  return at + path;
};
const space = async (name: string) => {
  const w = (await d.api("POST", "/workspaces", { name })).data;
  return {
    id: w.id as string,
    dir: join(d.home, "workspaces", w.id),
    take: async (o: object) => await d.api("POST", `/workspaces/${w.id}/take`, o),
  };
};

test("an archive lands in a folder of its own, and a second time only when it is another", async () => {
  const w = await space("Lab");
  const url = serve("/lab.zip", readFileSync(pack("a.zip", { "lab/README.md": "# Lab", "lab/x.c": "1" })));
  assert.deepEqual((await w.take({ url })).data, { path: "lab", dir: true, open: "lab/README.md" });
  writeFileSync(join(w.dir, "lab/build.o"), "made here");
  assert.deepEqual((await w.take({ url })).data, { path: "lab", dir: true, open: "lab/README.md", same: true });
  writeFileSync(join(w.dir, "lab/x.c"), "my own work");
  assert.deepEqual((await w.take({ url })).data, { path: "lab-2", dir: true, open: "lab-2/README.md", beside: "lab" });
  assert.equal(readFileSync(join(w.dir, "lab/x.c"), "utf8"), "my own work");
  assert.equal((await w.take({ url })).data.same, true, "and the second copy is known too");
  // Many things at its top: they get a folder with the archive's name. One file needs none.
  const loose = serve("/hw1.tar.gz", readFileSync(pack("b.tar.gz", { "x.c": "1", "y.c": "2" })));
  assert.deepEqual((await w.take({ url: loose })).data, { path: "hw1", dir: true });
  // A name that could be any week's gives way to the archive's.
  const week = serve("/a1.zip", readFileSync(pack("d.zip", { "student/x.py": "1", "student/y.py": "2" })));
  assert.deepEqual((await w.take({ url: week })).data, { path: "a1", dir: true });
  const one = serve("/one.zip", readFileSync(pack("c.zip", { "only.c": "1" })));
  assert.deepEqual((await w.take({ url: one })).data, { path: "only.c", dir: false, open: "only.c" });
  assert.deepEqual(
    readdirSync(join(w.dir, ".ocsr")).filter((x) => x.startsWith("take-")),
    [],
    "nothing is left behind",
  );
});

test("a file keeps its name, or gets the next one; the name may come from the server", async () => {
  const w = await space("Data");
  const url = serve("/data.csv", "a,b\n1,2\n");
  assert.deepEqual((await w.take({ url })).data, { path: "data.csv", dir: false, open: "data.csv" });
  assert.equal((await w.take({ url })).data.same, true);
  serve("/data.csv", "a,b\n3,4\n");
  assert.deepEqual((await w.take({ url })).data, {
    path: "data-2.csv",
    dir: false,
    open: "data-2.csv",
    beside: "data.csv",
  });
  serve("/get", "x", { "Content-Disposition": `attachment; filename*=UTF-8''..%2F..%2Fsch%C3%B6n.txt` });
  assert.equal((await w.take({ url: at + "/get", name: "" })).data.path, "schön.txt", "a name, not a path");
  serve("/train.gz", execFileSync("gzip", ["-c"], { input: "digits" }));
  assert.equal((await w.take({ url: at + "/train.gz" })).data.path, "train.gz", "data that is packed stays packed");
  serve("/main.c", "int x;", { "Content-Type": "text/plain" });
  assert.equal((await w.take({ url: at + "/main.c" })).status, 400, "a page, as long as the window does not say more");
  assert.equal((await w.take({ url: at + "/main.c", type: "text/plain" })).data.path, "main.c");
});

test("a page instead of the file, a refusal, a large one: the window hears why", async () => {
  const w = await space("Away");
  serve("/in.zip", "<html>Sign in</html>", { "Content-Type": "text/html; charset=utf-8" });
  assert.deepEqual((await w.take({ url: at + "/in.zip" })).data, { ask: "sign-in" });
  pages["/no.zip"] = (_, r) => r.writeHead(403).end();
  assert.deepEqual((await w.take({ url: at + "/no.zip" })).data, { ask: "sign-in" });
  const gone = await w.take({ url: at + "/gone.zip" });
  assert.deepEqual([gone.status, gone.data.error], [502, "Nothing is at that address."]);
  pages["/huge.bin"] = (_, r) => r.writeHead(200, { "Content-Length": 5e9, "Content-Type": "x/y" }).write("x");
  assert.deepEqual((await w.take({ url: at + "/huge.bin" })).data, { ask: "size", size: 5e9 });
  // What the window fetched itself, with the reader's sign-in.
  const r = await fetch(`${d.base}/api/workspaces/${w.id}/taken/in.zip`, {
    method: "POST",
    headers: { Authorization: "Bearer " + d.key },
    body: readFileSync(pack("in.zip", { "in/x": "1" })),
  });
  assert.deepEqual(await r.json(), { path: "in", dir: true });
  assert.deepEqual(readdirSync(w.dir).sort(), [".ocsr", "in"]);
});

test("one on its way can be stopped, and tells how far it is", async () => {
  const w = await space("Slow");
  pages["/slow.bin"] = (_, r) => {
    r.writeHead(200, { "Content-Length": 1e6, "Content-Type": "x/y" });
    const t = setInterval(() => r.write(Buffer.alloc(1000)), 20);
    r.on("close", () => clearInterval(t));
  };
  const heard: any[] = [];
  const line = new WebSocket(d.base.replace("http", "ws") + "/ws/events?key=" + d.key, {
    headers: { Authorization: "Bearer " + d.key },
  } as any);
  line.onmessage = (e) => {
    const m = JSON.parse(String(e.data));
    if (m.name === "take") heard.push(m.data);
  };
  await new Promise((go) => (line.onopen = go));
  const taking = w.take({ url: at + "/slow.bin", job: "j1" });
  while (heard.length < 2) await new Promise((go) => setTimeout(go, 20));
  assert.deepEqual([heard[0].workspace, heard[0].job, heard[0].total], [w.id, "j1", 1e6]);
  assert.ok(heard[1].got > heard[0].got);
  await d.api("DELETE", "/take/j1");
  assert.equal((await taking).status, 499);
  assert.deepEqual(readdirSync(w.dir), [".ocsr"]);
  assert.deepEqual(
    readdirSync(join(w.dir, ".ocsr")).filter((x) => x.startsWith("take-")),
    [],
  );
  line.close();
});

test("an archive that lies in the workspace is opened beside itself", async () => {
  const w = await space("Here");
  mkdirSync(join(w.dir, "week1"));
  writeFileSync(join(w.dir, "week1/lab.tgz"), readFileSync(pack("h.tar.gz", { "lab/x": "1" })));
  assert.deepEqual((await d.api("POST", `/workspaces/${w.id}/unpack`, { path: "week1/lab.tgz" })).data, {
    path: "week1/lab",
    dir: true,
  });
  assert.equal((await d.api("POST", `/workspaces/${w.id}/unpack`, { path: "../x" })).status, 400);
});

/* ── Repositories ────────────────────────────────────────────────────────── */

describe("code", () => {
  const git = (cwd: string, ...a: string[]) =>
    execFileSync("git", ["-c", "user.name=T", "-c", "user.email=t@t", "-c", "init.defaultBranch=main", ...a], {
      cwd,
      stdio: "pipe",
    });
  const bare = join(dir, "repos/o/r.git");
  let base = "";
  let server: Server;
  before(async () => {
    const src = join(dir, "src");
    mkdirSync(join(src, "lib/deep"), { recursive: true });
    writeFileSync(join(src, "README.md"), "# R\n");
    writeFileSync(join(src, "lib/a.c"), "int a;\n");
    writeFileSync(join(src, "lib/deep/b.c"), "int b;\n");
    writeFileSync(join(src, "large.bin"), Buffer.alloc(200_000, "x"));
    git(src, "init", "-q");
    git(src, "add", ".");
    git(src, "commit", "-qm", "one");
    git(src, "checkout", "-qb", "feature/x");
    writeFileSync(join(src, "lib/a.c"), "int feature;\n");
    git(src, "commit", "-qam", "two");
    git(src, "checkout", "-q", "main");
    mkdirSync(join(dir, "repos/o"), { recursive: true });
    git(dir, "clone", "-q", "--bare", src, bare);
    git(bare, "config", "uploadpack.allowFilter", "true");
    git(bare, "config", "uploadpack.allowAnySHA1InWant", "true");
    // Git's own server, as GitHub's: a program that is started for each request.
    server = createServer((q, r) => {
      const u = new URL(q.url!, "http://x");
      const p = spawn("git", ["http-backend"], {
        env: {
          ...process.env,
          GIT_PROJECT_ROOT: join(dir, "repos"),
          GIT_HTTP_EXPORT_ALL: "1",
          PATH_INFO: u.pathname,
          QUERY_STRING: u.search.slice(1),
          REQUEST_METHOD: q.method!,
          CONTENT_TYPE: q.headers["content-type"] ?? "",
          HTTP_CONTENT_ENCODING: String(q.headers["content-encoding"] ?? ""),
          GIT_PROTOCOL: String(q.headers["git-protocol"] ?? ""),
        },
      });
      q.pipe(p.stdin);
      let head = Buffer.alloc(0);
      let open = false;
      p.stdout.on("data", (b: Buffer) => {
        if (open) return void r.write(b);
        head = Buffer.concat([head, b]);
        const i = head.indexOf("\r\n\r\n");
        if (i < 0) return;
        open = true;
        const h = Object.fromEntries(
          head
            .subarray(0, i)
            .toString()
            .split("\r\n")
            .map((l) => l.split(": ")),
        );
        r.writeHead(Number(h.Status?.slice(0, 3)) || 200, h);
        r.write(head.subarray(i + 4));
      });
      p.stdout.on("end", () => r.end());
    }).listen(0, "127.0.0.1");
    await new Promise((go) => server.on("listening", go));
    base = `http://127.0.0.1:${(server.address() as AddressInfo).port}/o/`;
  });
  after(() => {
    server.closeAllConnections();
    server.close();
  });
  const how = { signal: new AbortController().signal, told: () => {} };
  const offer = (at?: string) => ({ kind: "part", name: "", url: base + "r.git", at, what: "folder" }) as const;

  test("a repository comes with its history, on the branch one looked at", async () => {
    const w = await space("Repo");
    const r = await w.take({ url: base + "r.git" });
    assert.deepEqual(r.data, { path: "r", dir: true, open: "r/README.md" });
    assert.equal(String(git(join(w.dir, "r"), "log", "--oneline", "--all")).split("\n").length, 3);
    assert.equal((await w.take({ url: base + "r.git" })).data.same, true, "one is enough");
    const to = join(dir, "branch");
    await whole({ ...offer("feature/x"), kind: "repo" }, to, how);
    assert.equal(readFileSync(join(to, "lib/a.c"), "utf8"), "int feature;\n");
    await assert.rejects(
      whole({ ...offer("nothing"), kind: "repo" }, join(dir, "none"), how),
      /has no nothing any more/,
    );
    const gone = await w.take({ url: base + "gone.git" });
    assert.deepEqual([gone.status, gone.data.error], [404, "There is no such repository, or it is not open to you."]);
  });
  test("a folder or a file comes without the rest, whatever its branch is called", async () => {
    const lib = await part(offer("feature/x/lib"), join(dir, "p1"), how);
    assert.deepEqual([lib, all(lib)], [join(dir, "p1/lib"), ["a.c", "deep/b.c"]]);
    assert.equal(readFileSync(join(lib, "a.c"), "utf8"), "int feature;\n");
    assert.ok(!existsSync(join(dir, "p1/large.bin")));
    const file = await part(offer("main/lib/deep/b.c"), join(dir, "p2"), how);
    assert.equal(readFileSync(file, "utf8"), "int b;\n");
    const sha = String(git(bare, "rev-parse", "main")).trim();
    assert.equal(readFileSync(await part(offer(sha + "/lib/a.c"), join(dir, "p3"), how), "utf8"), "int a;\n");
    await assert.rejects(part(offer("main/nowhere"), join(dir, "p4"), how), /no longer has this/);
  });
  test("a gist is a few files, and no repository", async () => {
    const to = join(dir, "gist");
    assert.equal(await gist({ ...offer(), kind: "gist" }, to, how), "README");
    assert.deepEqual(all(to), ["README.md", "large.bin", "lib/a.c", "lib/deep/b.c"]);
  });
  test("how far git is", () => {
    assert.deepEqual(
      received(
        "Receiving objects:  50% (5/10), 12.00 MiB | 4.10 MiB/s\rReceiving objects:  75% (7/10), 18.00 MiB | 4 MiB/s\r",
      ),
      {
        got: 18 << 20,
        total: 24 << 20,
      },
    );
    assert.equal(received("Counting objects: 3"), null);
  });
});

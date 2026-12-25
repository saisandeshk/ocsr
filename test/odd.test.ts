// A workspace holds whatever a program can make: named pipes, sockets, links to devices, files and folders that nobody may read.
// The desk answers all the same, says what it is, and stays up.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { chmodSync, existsSync, mkdirSync, readdirSync, symlinkSync, writeFileSync } from "node:fs";
import { createServer, type Server } from "node:net";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { type Desk, patience, startDesk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";

let d: Desk;
let id = "";
let dir = "";
let sock: Server;
const temp = scratch("ocsr-odd"); // for this desk alone, so that one can see what it leaves there
const root = process.getuid?.() === 0 && "root may read everything";
const locked = () => [join(dir, "locked"), join(dir, "deep/locked")];
before(async () => {
  d = await startDesk({ env: { TMPDIR: temp } });
  id = (await d.api("POST", "/workspaces", { name: "Odd" })).data.id;
  dir = join(d.home, "workspaces", id);
  mkdirSync(join(dir, "deep/locked"), { recursive: true });
  mkdirSync(join(dir, "locked"));
  for (const [f, text] of Object.entries({ "main.c": "int words;\n", "secret.txt": "words", "locked/in.txt": "words" }))
    writeFileSync(join(dir, f), text);
  chmodSync(join(dir, "secret.txt"), 0);
  locked().forEach((l) => chmodSync(l, 0));
  execFileSync("mkfifo", [join(dir, "pipe")]);
  symlinkSync("/dev/zero", join(dir, "endless"));
  symlinkSync("nowhere", join(dir, "broken"));
  symlinkSync("round", join(dir, "round"));
  sock = createServer().listen(join(dir, "sock"));
});
after(async () => {
  sock.close();
  locked().forEach((l) => existsSync(l) && chmodSync(l, 0o700));
  await d.stop();
});
/** What the desk says, unless it says nothing. */
const ask = async (method: string, path: string, body?: unknown) => {
  const late = new Promise<never>((_, no) =>
    setTimeout(no, 5000 * patience, new Error(`${method} ${path}: no answer`)).unref(),
  );
  const { status, data } = await Promise.race([d.api(method, path, body), late]);
  return [status, data?.error ?? "", data] as [number, string, any];
};
const file = (f: string) => `/workspaces/${id}/file/${f}`;
const act = (body: object) => ask("POST", `/workspaces/${id}/files`, body);

test("what is no file is not read, and says what it is", async () => {
  for (const [f, status, says] of [
    ["pipe", 400, "pipe is a named pipe, and not a file."],
    ["sock", 400, "sock is a socket, and not a file."],
    ["endless", 400, "endless is a device, and not a file."],
    ["broken", 404, "That file no longer exists."],
    ["round", 404, "That file no longer exists."],
  ] as const) {
    assert.deepEqual((await ask("GET", file(f))).slice(0, 2), [status, says]);
    if (status === 400) {
      assert.deepEqual((await ask("GET", file(f) + "?lines=1")).slice(0, 2), [status, says]);
      assert.deepEqual((await ask("PUT", file(f), { text: "x" })).slice(0, 2), [status, says]);
    }
  }
  assert.equal((await ask("GET", `/workspaces/${id}/tree`))[0], 200);
  const names = (await ask("GET", `/workspaces/${id}/names`))[2];
  assert.deepEqual(names.sort(), ["main.c", "secret.txt"], "only files are offered by their names");
});

test("a name made of whatever was in memory is counted, since it cannot be shown", async () => {
  const made = join(dir, "made");
  mkdirSync(made);
  writeFileSync(join(made, "plain \u2603.txt"), "");
  writeFileSync(Buffer.concat([Buffer.from(made + "/"), Buffer.from([0xff, 0x80, 0x41])]), "");
  const tree = (await ask("GET", `/workspaces/${id}/tree`))[2];
  const { children } = tree.find((e: any) => e.name === "made");
  assert.deepEqual(
    children.map((e: any) => [e.name, e.odd]),
    [
      ["plain \u2603.txt", undefined],
      ["1 more, with a name that is no text", 1],
    ],
  );
  assert.equal((await act({ do: "delete", path: "made" }))[0], 200);
});

test("what nobody may read says so, and how to change that", { skip: root }, async () => {
  const [status, says] = await ask("GET", file("secret.txt"));
  assert.equal(status, 403);
  assert.match(
    says,
    /^The permissions of secret\.txt do not allow that\. In the terminal, chmod u\+rwX changes them\.$/,
  );
  // One such file does not keep the others from being searched.
  const [, , found] = await ask("POST", `/workspaces/${id}/find`, { text: "words" });
  assert.match(JSON.stringify(found), /main\.c/);
  // Nor does a folder, where there is no ripgrep to look for it.
  const other = await startDesk({ home: d.home, env: { OCSR_NO_RG: "1" } });
  try {
    const r = await other.api("POST", `/workspaces/${id}/find`, { text: "words" });
    assert.match(JSON.stringify(r.data), /main\.c/);
    assert.equal((await other.api("POST", `/workspaces/${id}/find`, { text: "a(", regex: true })).status, 400);
  } finally {
    await other.stop();
  }
});

test("copying stops at them, leaves no half, and the desk goes on", { skip: root }, async () => {
  for (const [from, status] of [
    ["deep", 403],
    ["locked", 403],
    ["pipe", 400],
    ["secret.txt", 403],
  ] as const) {
    // prettier-ignore
    const [is, says] = await act({ do: "copy", path: from, to: "copy" });
    assert.equal(is, status, `${from}: ${says}`);
    assert.ok(!existsSync(join(dir, "copy")), from);
  }
  assert.equal((await act({ do: "copy", path: "main.c", to: "other.c" }))[0], 200);
});

test("they can be moved and deleted", async () => {
  assert.equal((await act({ do: "move", path: "pipe", to: "deep/pipe" }))[0], 200);
  assert.equal((await act({ do: "delete", path: "deep/pipe" }))[0], 200);
  assert.equal((await act({ do: "delete", path: "secret.txt" }))[0], 200);
  assert.deepEqual(readdirSync(join(dir, "deep")), ["locked"]);
});

test("a program that leaves something odd is told what, and nothing of it stays behind", async () => {
  // The slip of everybody's first copy of a file: O_CREAT without permissions. And what a program may leave in its place.
  const made = {
    "open(argv[2], O_WRONLY | O_CREAT, 0)": root
      ? /^$/
      : /nobody may read it: its permissions are 0000.*third argument/s,
    "mkfifo(argv[2], 0600)": /\(a named pipe\)/,
    "mkdir(argv[2], 0)": /\(a folder\)/,
    'symlink("/dev/zero", argv[2])': /\(a device\)/,
    "0": /\(no such file\)/,
  };
  mkdirSync(join(dir, "projects/unix"), { recursive: true });
  for (const [call, says] of Object.entries(made)) {
    writeFileSync(
      join(dir, "projects/unix/cp.c"),
      `#include <fcntl.h>\n#include <sys/stat.h>\n#include <unistd.h>\nint main(int argc, char **argv)\n{\n    (void)argc;\n    return ${call} < 0;\n}\n`,
    );
    const [status, wrong, r] = await ask("POST", `/check/${id}`, { path: "projects/unix/cp.c" });
    if (status === 400) return; // the exercises are not here
    assert.equal(status, 200, `${call}: ${wrong}`);
    assert.equal(r.passed, 0, call);
    if (says.source !== "^$") assert.match(`${r.results[0].got} ${r.results[0].message}`, says, call);
  }
  assert.deepEqual(
    readdirSync(temp).filter((f) => f.startsWith("ocsr-case-")),
    [],
  );
});

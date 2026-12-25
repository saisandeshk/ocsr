import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { chmodSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { conflicts, kept } from "../shared/conflicts.ts";
import type { Repo } from "../shared/git.ts";
import { startDesk, type Desk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";

// Real repositories, with a bare one as the other side. The settings of whoever runs this stay out of it.
let d: Desk;
const own = scratch("ocsr-git");
const settings = join(own, "gitconfig");
const env = { ...process.env, GIT_CONFIG_GLOBAL: settings, GIT_CONFIG_NOSYSTEM: "1", LC_ALL: "C.UTF-8" };
before(async () => {
  writeFileSync(settings, "[user]\n\tname = Tester\n\temail = tester@example.com\n[init]\n\tdefaultBranch = main\n");
  d = await startDesk({ env: { GIT_CONFIG_GLOBAL: settings, GIT_CONFIG_NOSYSTEM: "1" } });
});
after(async () => {
  await d.stop();
  rmSync(own, { recursive: true, force: true });
});
const run = (cwd: string, ...a: string[]) => execFileSync("git", a, { cwd, env, encoding: "utf8", stdio: "pipe" });
async function space(name: string) {
  const id = (await d.api("POST", "/workspaces", { name })).data.id as string;
  const dir = join(d.home, "workspaces", id);
  const write = (path: string, text: string) => {
    mkdirSync(join(dir, path, ".."), { recursive: true });
    writeFileSync(join(dir, path), text);
  };
  const say = (what: string, o: object = {}) => d.api("POST", `/workspaces/${id}/git/${what}`, { root: "", ...o });
  const look = async (root = "") => (await d.api("GET", `/workspaces/${id}/git/repo?root=${root}`)).data as Repo;
  return { id, dir, write, say, look, text: (p: string) => readFileSync(join(dir, p), "utf8") };
}
const list = (l: Repo["staged"]) => l.map((c) => `${c.state} ${c.path}`);

test("a workspace becomes a repository, and its first commits are made, taken back and made again", async () => {
  const w = await space("first");
  w.write("a.c", "one\ntwo\n");
  assert.equal((await d.api("POST", `/workspaces/${w.id}/git`)).data.branch, "main");
  assert.equal((await d.api("POST", `/workspaces/${w.id}/git`)).status, 409);
  let r = await w.look();
  assert.deepEqual([list(r.staged), list(r.open), r.commits], [[], ["U a.c"], []]);
  // Staged and taken out again before there is any commit to compare with.
  r = (await w.say("stage", { paths: ["a.c"] })).data;
  assert.deepEqual([list(r.staged), r.staged[0].added], [["A a.c"], 2]);
  r = (await w.say("unstage", { paths: ["a.c"] })).data;
  assert.deepEqual([list(r.staged), list(r.open)], [[], ["U a.c"]]);

  assert.match((await w.say("commit", { message: "  \n", all: true })).data.error, /what you changed/);
  const made = (await w.say("commit", { message: "Begin\n\n# This line stays", all: true })).data;
  assert.deepEqual([made.open, made.commits.map((c: any) => c.title)], [[], ["Begin"]]);
  assert.match(run(w.dir, "log", "-1", "--format=%B%an"), /# This line stays[\s\S]*Tester/);

  assert.equal(
    run(w.dir, "status", "--porcelain"),
    "",
    "the desk's own folder is not in the way, in the terminal either",
  );

  r = (await w.say("uncommit", { hash: made.made, all: true })).data;
  assert.deepEqual([list(r.open), r.staged, r.commits], [["U a.c"], [], []]);
});

test("what is staged is committed and the rest waits, also inside one file", async () => {
  const w = await space("parts");
  run(w.dir, "init", "-q"); // in the terminal, everything at once: the desk's own folder stays out of it all the same
  w.write("a.c", "1\n2\n3\n");
  w.write("old name.c", "the same text, long enough to know it again\n");
  w.write("gone.c", "x\n");
  run(w.dir, "add", ".");
  run(w.dir, "commit", "-qm", "All");
  w.write("a.c", "1\nstaged\n3\n");
  run(w.dir, "add", "a.c");
  w.write("a.c", "1\nstaged\n3\nnot staged\n");
  run(w.dir, "mv", "old name.c", "new [name].c");
  rmSync(join(w.dir, "gone.c"));
  w.write("*.c", "a name like a pattern\n");
  let r = await w.look();
  assert.deepEqual(list(r.staged), ["M a.c", "R new [name].c"]);
  assert.equal(r.staged[1].from, "old name.c");
  assert.deepEqual(list(r.open), ["U *.c", "M a.c", "D gone.c"]);
  assert.deepEqual([r.staged[0].added, r.staged[0].removed, r.open[1].added], [1, 1, 1]);
  const at = async (side: string) => (await d.api("GET", `/workspaces/${w.id}/git/${side}/a.c`)).data.text;
  assert.deepEqual([await at("head"), await at("staged")], ["1\n2\n3\n", "1\nstaged\n3\n"]);

  // "*.c" is that one file and not all of them.
  r = (await w.say("stage", { paths: ["*.c"] })).data;
  assert.deepEqual(list(r.staged), ["A *.c", "M a.c", "R new [name].c"]);
  r = (await w.say("unstage", { paths: ["*.c", "new [name].c", "old name.c"] })).data;
  assert.deepEqual(list(r.staged), ["M a.c"]);
  r = (await w.say("commit", { message: "One line" })).data;
  assert.equal(run(w.dir, "show", "HEAD:a.c"), "1\nstaged\n3\n");
  assert.ok(list(r.open).includes("M a.c"), "the other line still waits");
  const shown = (await d.api("GET", `/workspaces/${w.id}/git/commit/${r.commits[0].hash}?root=`)).data.text;
  assert.match(shown, /One line[\s\S]*-2\n\+staged/);
});

test("putting a file back keeps what it was, so that this can be undone", async () => {
  const w = await space("back");
  run(w.dir, "init", "-q");
  w.write("src/a.c", "good\n");
  w.write("src/b.c", "stays\n");
  run(w.dir, "add", ".");
  run(w.dir, "commit", "-qm", "All");
  w.write("src/a.c", "an hour of work\n");
  w.write("src/new.c", "new\n");
  rmSync(join(w.dir, "src/b.c"));
  const r = (await w.say("discard", { paths: ["src/a.c", "src/new.c", "src/b.c", "src/unknown.c"] })).data;
  assert.deepEqual(
    [w.text("src/a.c"), w.text("src/b.c"), existsSync(join(w.dir, "src/new.c"))],
    ["good\n", "stays\n", false],
  );
  assert.deepEqual([r.staged, r.open], [[], []]);
  const before = Object.fromEntries(r.before.map((b: any) => [b.path, b.version]));
  assert.equal(before["src/b.c"], null, "there was no file");
  for (const p of ["src/a.c", "src/new.c"]) await d.api("POST", `/history/${w.id}/restore`, { id: before[p] });
  assert.deepEqual([w.text("src/a.c"), w.text("src/new.c")], ["an hour of work\n", "new\n"]);
});

test("commits go to the other side and come from there, and what stands in the way is said in words", async () => {
  const w = await space("away");
  const [there, else_] = [join(own, "there.git"), join(own, "elsewhere")];
  execFileSync("git", ["init", "-q", "--bare", there], { env });
  run(w.dir, "init", "-q");
  w.write("a.c", "1\n");
  await w.say("commit", { message: "One", all: true });
  assert.match((await w.say("push")).data.error, /knows no other place/);
  run(w.dir, "remote", "add", "origin", there);
  let r = await w.look();
  assert.deepEqual([r.remote, r.upstream, r.commits[0].unsent], ["origin", "", true]);
  r = (await w.say("push")).data;
  assert.deepEqual([r.upstream, r.ahead, r.commits[0].unsent], ["origin/main", 0, undefined]);
  assert.match((await w.say("uncommit", { hash: r.commits[0].hash })).data.error, /has been sent/);

  execFileSync("git", ["clone", "-q", there, else_], { env });
  const theirs = (text: string, m: string) => {
    writeFileSync(join(else_, "a.c"), text);
    run(else_, "commit", "-qam", m);
    run(else_, "push", "-q");
  };
  theirs("1\n2\n", "Two");
  r = (await w.say("pull")).data;
  assert.deepEqual([w.text("a.c"), r.commits.map((c) => c.title)], ["1\n2\n", ["Two", "One"]]);

  theirs("1\n2\n3\n", "Three");
  w.write("a.c", "mine\n");
  let no = await w.say("pull");
  assert.match(no.data.error, /would lose what you changed in a\.c/);
  await w.say("commit", { message: "Mine", all: true });
  r = await w.look();
  assert.deepEqual([r.ahead, r.behind, r.commits.map((c) => !!c.unsent)], [1, 1, [true, false, false]]);
  const light = (await d.api("GET", `/workspaces/${w.id}/git`)).data.repos[0];
  assert.deepEqual([light.ahead, light.behind], [1, 1]);
  no = await w.say("push");
  assert.deepEqual(
    [no.status, no.data.error],
    [409, "There are commits on the other side that you do not have yet. Pull them first."],
  );
  no = await w.say("pull");
  assert.equal(no.data.type, "git pull --rebase");

  // The owner goes on in the terminal, and the panel says where they stand.
  assert.throws(() => run(w.dir, "pull", "-q", "--rebase"));
  r = await w.look();
  assert.deepEqual([r.under?.what, list(r.open)], ["rebase", ["C a.c"]]);
});

test("a merge is finished here once every file is settled, and never with the marks in it", async () => {
  const w = await space("merge");
  run(w.dir, "init", "-q");
  w.write("a.c", "begin\nold\nend\n");
  w.write("b.c", "b\n");
  await w.say("commit", { message: "One", all: true });
  run(w.dir, "switch", "-qc", "other");
  w.write("a.c", "begin\ntheirs\nend\n");
  w.write("b.c", "b from there\n");
  await w.say("commit", { message: "Theirs", all: true });
  run(w.dir, "switch", "-q", "main");
  w.write("a.c", "begin\nmine\nend\n");
  await w.say("commit", { message: "Mine", all: true });
  assert.throws(() => run(w.dir, "merge", "other"));
  let r = await w.look();
  assert.deepEqual(
    [r.under, list(r.staged), list(r.open)],
    [{ what: "merge", message: "Merge branch 'other'" }, ["M b.c"], ["C a.c"]],
  );
  for (const [what, o] of [
    ["stage", { paths: ["a.c"] }],
    ["stage", {}],
    ["commit", { message: "Merge", all: true }],
  ] as const)
    assert.match((await w.say(what, o)).data.error, /Both versions are still in a\.c/, what);
  assert.match((await w.say("commit", { message: "Merge" })).data.error, /still in conflict/);
  await w.say("discard", {});
  assert.match(w.text("a.c"), /<{7} HEAD\nmine\n={7}\ntheirs\n>{7} other/, "putting all back leaves it alone");
  w.write("a.c", "begin\nmine\ntheirs\nend\n");
  r = (await w.say("stage", { paths: ["a.c"] })).data;
  assert.deepEqual([list(r.staged), r.open], [["M a.c", "M b.c"], []]);
  r = (await w.say("commit", { message: r.under!.message })).data;
  assert.deepEqual(
    [r.under, r.commits[0].title, run(w.dir, "log", "-1", "--format=%p").split(" ").length],
    [undefined, "Merge branch 'other'", 2],
  );
});

test("both versions of a conflict are told apart, with the older one between them too", () => {
  const text = [
    "a",
    "<<<<<<< HEAD",
    "1",
    "||||||| 3f2",
    "0",
    "=======",
    "2",
    "3",
    ">>>>>>> x",
    "b",
    "=======",
    "<<<<<<<",
    "=======",
    ">>>>>>> y",
  ];
  const [c, empty, ...none] = conflicts(text);
  assert.deepEqual([c, none], [{ from: 1, base: 3, mid: 5, to: 8 }, []]);
  assert.deepEqual(
    [kept(text, c, "first"), kept(text, c, "second"), kept(text, c, "both")],
    [["1"], ["2", "3"], ["1", "2", "3"]],
  );
  assert.deepEqual(kept(text, empty, "both"), []);
  assert.deepEqual(conflicts(["<<<<<<< a", "=======", "not closed"]), []);
});

test("the commit behind a line, at the place where it wrote it, also after the file got another name", async () => {
  const w = await space("origin");
  const from = async (path: string, line: number) =>
    (await d.api("GET", `/workspaces/${w.id}/git/origin/${path}?line=${line}`)).data;
  const lines = Array.from({ length: 30 }, (_, i) => `line ${i + 1}`);
  const save = (path: string) => w.write(path, lines.join("\n") + "\n");
  save("old name.c");
  await d.api("POST", `/workspaces/${w.id}/git`);
  await w.say("commit", { message: "Begin", all: true });
  lines[1] = "second";
  lines[24] = "changed";
  save("old name.c");
  await w.say("commit", { message: "Two of them", all: true });
  run(w.dir, "mv", "old name.c", "über.c");
  lines.splice(2, 0, "not yet");
  lines[25] = "\tchanged"; // only further in: nobody wrote it anew
  save("über.c");
  const at = (c: any) => [c.title, c.text.split("\n")[c.line - 1]];
  await w.say("commit", { message: "Moved", all: true });
  assert.deepEqual(at(await from("über.c", 26)), ["Two of them", "+changed"]);
  assert.deepEqual(at(await from("über.c", 5)), ["Begin", "+line 4"]);
  assert.deepEqual(at(await from("über.c", 3)), ["Moved", "+not yet"]);
  w.write("über.c", "new\n" + lines.join("\n"));
  assert.deepEqual(await from("über.c", 1), { hash: null });
  w.write("unknown.c", "one\n");
  assert.deepEqual(await from("unknown.c", 1), { hash: null });
});
test("branches: listed with the latest first, made, changed, and taken over from the other side", async () => {
  const w = await space("branches");
  const there = join(own, "branches.git");
  execFileSync("git", ["init", "-q", "--bare", there], { env });
  run(w.dir, "init", "-q");
  w.write("a.c", "1\n");
  await w.say("commit", { message: "One", all: true });
  run(w.dir, "remote", "add", "origin", there);
  run(w.dir, "push", "-q", "origin", "main", "main:refs/heads/from-there");
  let r = (await w.say("switch", { name: "try this", make: true })) as any;
  assert.match(r.data.error, /not a valid branch name/);
  r = (await w.say("switch", { name: "try/this", make: true })).data;
  assert.equal(r.branch, "try/this");
  const all = (await d.api("GET", `/workspaces/${w.id}/git/branches?root=`)).data;
  assert.deepEqual(all.map((b: any) => [b.name, b.on, b.away]).sort(), [
    ["from-there", false, "origin"],
    ["main", false, undefined],
    ["try/this", true, undefined],
  ]);
  r = (await w.say("switch", { name: "from-there" })).data;
  assert.deepEqual([r.branch, r.upstream], ["from-there", "origin/from-there"]);
  assert.match((await w.say("switch", { name: "--orphan=x" })).data.error, /needs a name/);
});

test("the owner's hooks run, and what they say is passed on", async () => {
  const w = await space("hooks");
  run(w.dir, "init", "-q");
  w.write("a.c", "1\n");
  const hook = join(w.dir, ".git/hooks/pre-commit");
  writeFileSync(hook, "#!/bin/sh\necho 'a.c is not formatted' >&2\nexit 1\n");
  chmodSync(hook, 0o755);
  const no = await w.say("commit", { message: "One", all: true });
  assert.match(no.data.error, /a\.c is not formatted/);
  const r = await w.look();
  assert.deepEqual([r.staged, list(r.open)], [[], ["U a.c"]], "what was not staged before is not staged now");
});

test("a repository inside the workspace, and nothing outside of it", async () => {
  const w = await space("inner");
  mkdirSync(join(w.dir, "lib"));
  run(join(w.dir, "lib"), "init", "-q");
  w.write("lib/x.c", "1\n");
  w.write("other.c", "1\n");
  const r = await w.look("lib");
  assert.deepEqual(list(r.open), ["U lib/x.c"]);
  assert.equal((await w.say("stage", { root: "lib", paths: ["other.c"] })).status, 400);
  assert.equal((await w.say("stage", { root: "lib", paths: ["lib/../../../x"] })).status, 400);
  assert.equal((await w.say("stage", { root: "..", paths: [] })).status, 404);
  assert.equal((await w.say("constructor", { root: "lib" })).status, 404);
  assert.deepEqual(list((await w.say("stage", { root: "lib", paths: ["lib/x.c"] })).data.staged), ["A lib/x.c"]);
});

test("without a name for the commits it says so, and what to type", async () => {
  const bare = await startDesk({
    env: {
      GIT_CONFIG_GLOBAL: "/dev/null",
      GIT_CONFIG_NOSYSTEM: "1",
      EMAIL: "",
      HOME: own,
      GIT_AUTHOR_NAME: "",
      GIT_COMMITTER_NAME: "",
    },
  });
  try {
    const id = (await bare.api("POST", "/workspaces", { name: "who" })).data.id;
    writeFileSync(join(bare.home, "workspaces", id, "a.c"), "1\n");
    await bare.api("POST", `/workspaces/${id}/git`);
    const no = await bare.api("POST", `/workspaces/${id}/git/commit`, { root: "", message: "One", all: true });
    assert.match(no.data.error, /whose commits/);
    assert.match(no.data.type, /git config --global user\.name/);
  } finally {
    await bare.stop();
  }
});

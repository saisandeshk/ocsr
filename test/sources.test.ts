import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { Library } from "../server/modules/content/library.ts";
import { fetchSource, find, refreshSource, type Spec } from "../server/modules/content/sources.ts";
import { root } from "./lib/desk.ts";

// Material that comes from the web, on a machine where things go wrong: two desks at once, a full disk, a power cut.
const dir = mkdtempSync(join(tmpdir(), "ocsr-sources-"));
const there = join(dir, "there");
const git = (at: string, ...a: string[]) =>
  execFileSync("git", ["-C", at, "-c", "user.name=t", "-c", "user.email=t@example.com", ...a], { encoding: "utf8" });
const write = (at: string, files: Record<string, string>) => {
  for (const [f, t] of Object.entries(files)) {
    mkdirSync(join(at, f, ".."), { recursive: true });
    writeFileSync(join(at, f), t);
  }
};
const spec = (cache: string, o: Partial<Spec> = {}): Spec => ({
  id: "x",
  title: "X",
  repo: "file://" + there,
  local: [join(cache, "nowhere")],
  keep: ["first.txt", "many/"],
  gives: "",
  ...o,
});
const never = new AbortController().signal;
const N = 300;
before(() => {
  mkdirSync(there);
  git(there, "init", "-q", "-b", "main");
  git(there, "config", "uploadpack.allowFilter", "true");
  write(there, { "first.txt": "1", "aside/large.bin": "not wanted" });
  write(there, Object.fromEntries(Array.from({ length: N }, (_, i) => [`many/${i}.md`, `${i}\n`.repeat(50)])));
  git(there, "add", ".");
  git(there, "commit", "-qm", "One");
});
after(() => rmSync(dir, { recursive: true, force: true }));

test("several desks fetch the same at once: whoever looks finds nothing or all of it, and nothing is left over", async () => {
  const cache = join(dir, "together");
  const s = spec(cache);
  const child = `import { fetchSource } from ${JSON.stringify(join(root, "server/modules/content/sources.ts"))};
    await fetchSource(${JSON.stringify(s)}, ${JSON.stringify(cache)}, new AbortController().signal, () => {});`;
  let going = 4;
  const ends = Array.from({ length: going }, () => {
    const p = spawn(process.execPath, ["--input-type=module-typescript", "-e", child], { stdio: "ignore" });
    return new Promise<number | null>((done) => p.on("exit", (code) => (going--, done(code))));
  });
  let seen = 0;
  while (going) {
    const t = find(s, cache);
    if (t) {
      seen++;
      const l = existsSync(join(cache, "x/many")) ? t.list("many").length : N; // it may change hands between two looks
      assert.equal(l, N);
    }
    await new Promise((r) => setTimeout(r, 5));
  }
  assert.deepEqual(await Promise.all(ends), [0, 0, 0, 0]);
  assert.equal(find(s, cache)!.list("many").length, N);
  assert.ok(!find(s, cache)!.has("aside/large.bin"), "only what is needed");
  assert.deepEqual(readdirSync(cache), ["x"], `seen ${seen} times`);
});

test("a copy that was damaged counts as not there, and a new one takes its place", async () => {
  const cache = join(dir, "damaged");
  const s = spec(cache);
  await fetchSource(s, cache, never, () => {});
  rmSync(join(cache, "x/many/7.md"));
  assert.equal(find(s, cache), null);
  await fetchSource(s, cache, never, () => {});
  assert.equal(find(s, cache)!.list("many").length, N);
  writeFileSync(join(cache, "x/many/8.md"), "half");
  assert.equal(find(s, cache), null, "also when a file was cut off");
});

test("newer material is fetched, and what is up to date stays as it is", async () => {
  const cache = join(dir, "newer");
  const s = spec(cache);
  await fetchSource(s, cache, never, () => {});
  assert.equal(await refreshSource(s, cache, never, () => {}), false);
  write(there, { "many/new.md": "new\n" });
  git(there, "add", ".");
  git(there, "commit", "-qm", "Two");
  assert.equal(await refreshSource(s, cache, never, () => {}), true);
  assert.equal(readFileSync(join(cache, "x/many/new.md"), "utf8"), "new\n");
  assert.equal(find(s, cache)!.list("many").length, N + 1);
});

test("one source that cannot be read does not take the others with it", () => {
  const at = join(dir, "own");
  const page = (t: string) => `# ${t}\n\nWords.\n`;
  write(at, {
    "courses/index.json": "{}",
    "oser/curriculum/README.md": page("OSER"), // its list of paths is missing
    "roadmap/research/skeleton.yaml": "paths: [unclosed\n",
  });
  cpSync(join(at, "oser/curriculum"), join(at, "oser/site"), { recursive: true });
  const nowhere = { path: join(at, "nowhere") };
  const said = console.error;
  const errors: string[] = [];
  console.error = (...a) => void errors.push(String(a[0]));
  try {
    const lib = new Library(join(dir, "lib"), {
      courses: { path: join(at, "courses") },
      oser: { path: join(at, "oser") },
      roadmap: { path: join(at, "roadmap") },
      trentorch: nowhere,
      atlas: nowhere,
    } as any);
    assert.deepEqual(lib.hurt, ["OSER", "The roadmap"]);
    assert.deepEqual(errors.length, 2);
    assert.equal(lib.index.oser, null);
    assert.deepEqual(lib.atlas.paths, []);
    assert.deepEqual(readdirSync(join(dir, "lib/content")), [], "and it is not kept as if that were all there is");
  } finally {
    console.error = said;
  }
});

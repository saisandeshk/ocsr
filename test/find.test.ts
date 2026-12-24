import assert from "node:assert/strict";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { after, before, test } from "node:test";
import { startDesk, type Desk } from "./lib/desk.ts";
import type { Findings, Query } from "../shared/types.ts";
let a: Desk;
let b: Desk;
before(async () => {
  [a, b] = await Promise.all([startDesk(), startDesk({ env: { OCSR_NO_RG: "1" } })]);
});
after(() => Promise.all([a.stop(), b.stop()]));
const files = {
  "main.c": "#include <stdio.h>\nint main(void) { int count = 0; Count(count); return count; }\n",
  "src/list.c": 'int count;\r\nchar *é = "count é count";\r\n',
  "src/deep/list.h": "extern int count;\n",
  "notes.md": "count, recount\n",
  "data.bin": "count\0count",
  ".ocsr/x": "count",
  "node_modules/x.js": "count",
};
// The same questions go to ripgrep and to the search used without it; both must answer alike.
async function both(name: string, f: (d: Desk, w: string, dir: string) => Promise<void>) {
  for (const d of [a, b]) {
    const w = (await d.api("POST", "/workspaces", { name })).data.id;
    const dir = join(d.home, "workspaces", w);
    for (const [p, t] of Object.entries(files)) {
      mkdirSync(dirname(join(dir, p)), { recursive: true });
      writeFileSync(join(dir, p), t);
    }
    await f(d, w, dir);
  }
}
const flat = (r: Findings) =>
  r.files.flatMap((f) =>
    f.lines.map(
      (l) =>
        `${f.path}:${l.line}:${l.spans.map((s) => `${s.start}-${s.end}${s.to !== undefined ? "=" + s.to : ""}`).join(",")}`,
    ),
  );

test("finds words, case, patterns and kinds of files, and skips what is not the owner's", () =>
  both("find", async (d, w) => {
    const ask = async (q: Query) => flat((await d.api("POST", `/workspaces/${w}/find`, q)).data);
    assert.deepEqual(await ask({ text: "count" }), [
      "main.c:2:21-26,32-37,38-43,53-58",
      "notes.md:1:0-5,9-14",
      "src/deep/list.h:1:11-16",
      "src/list.c:1:4-9",
      "src/list.c:2:11-16,19-24",
    ]);
    assert.deepEqual(await ask({ text: "Count", case: true }), ["main.c:2:32-37"]);
    assert.deepEqual(await ask({ text: "count", word: true, include: "*.md" }), ["notes.md:1:0-5"]);
    assert.deepEqual(await ask({ text: "count", include: "src", exclude: "*.h" }), [
      "src/list.c:1:4-9",
      "src/list.c:2:11-16,19-24",
    ]);
    assert.deepEqual(await ask({ text: "^int (\\w+);$", regex: true, to: "long $1;" }), [
      "src/list.c:1:0-10=long count;",
    ]);
    assert.deepEqual(await ask({ text: "a$b(" }), []);
    assert.deepEqual(await ask({ text: "<stdio.h>\\nint", regex: true }), ["main.c:1:9-22"]);
    const bad = await d.api("POST", `/workspaces/${w}/find`, { text: "(", regex: true });
    assert.equal(bad.status, 400);
    assert.match(bad.data.error, /^That pattern is not finished: ./);
  }));
test("replaces exactly what was shown, keeps everything else byte for byte, and undoes it", () =>
  both("replace", async (d, w, dir) => {
    const r = (
      await d.api("POST", `/workspaces/${w}/replace`, { text: "count", to: "$1 é", skip: ["notes.md", "main.c:2"] })
    ).data;
    assert.deepEqual([r.count, r.files.sort()], [4, ["src/deep/list.h", "src/list.c"]]);
    assert.equal(readFileSync(join(dir, "src/list.c"), "utf8"), 'int $1 é;\r\nchar *é = "$1 é é $1 é";\r\n');
    assert.equal(readFileSync(join(dir, "main.c"), "utf8"), files["main.c"]);
    // An edit made in the meantime survives the undo when it is elsewhere in the file.
    writeFileSync(join(dir, "src/deep/list.h"), "extern int $1 é;\n\n// more\n");
    assert.deepEqual((await d.api("POST", `/workspaces/${w}/replace/undo`, { undo: r.undo })).data.kept, []);
    assert.equal(readFileSync(join(dir, "src/list.c"), "utf8"), files["src/list.c"]);
    assert.equal(readFileSync(join(dir, "src/deep/list.h"), "utf8"), "extern int count;\n\n// more\n");
    assert.match((await d.api("GET", `/history/${w}?path=src/list.c`)).data.versions.at(-1).why, /Before replacing/);
  }));
test("a hopeless pattern and a huge workspace do not stop the desk", async () => {
  const w = (await b.api("POST", "/workspaces", { name: "slow" })).data.id;
  const dir = join(b.home, "workspaces", w);
  writeFileSync(join(dir, "a.txt"), "a".repeat(40) + "!");
  const slow = b.api("POST", `/workspaces/${w}/find`, { text: "(a+)+$", regex: true });
  const t = Date.now();
  assert.equal((await b.api("GET", "/about")).status, 200);
  assert.ok(Date.now() - t < 1000);
  assert.equal((await slow).status, 400);
  const v = (await a.api("POST", "/workspaces", { name: "huge" })).data.id;
  const big = join(a.home, "workspaces", v);
  for (let i = 0; i < 60; i++) {
    mkdirSync(join(big, "d" + i));
    for (let j = 0; j < 50; j++) writeFileSync(join(big, `d${i}/f${j}.c`), "needle\nhay\n");
  }
  const s = performance.now();
  const r = (await a.api("POST", `/workspaces/${v}/find`, { text: "needle" })).data as Findings;
  assert.equal(r.cut, true);
  assert.equal(r.count, 2000);
  assert.ok(performance.now() - s < 1500);
});

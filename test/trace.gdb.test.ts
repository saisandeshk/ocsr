// The time machine and gdb look at the same runs. Where gdb can tell, both have to say the same.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { basename, join } from "node:path";
import { test } from "node:test";
import type { Report } from "./trace/against-gdb.ts";
import { root } from "./lib/desk.ts";
import { tested, zig } from "./lib/record.ts";

const has = (what: string) => spawnSync(what, ["--version"]).status === 0;
const folder = join(root, "test/trace/programs");
/** What would mislead a reader. The rest is in how the two take a value apart. */
const wrong =
  /VALUE DIFFERS|SHOWN DIFFERENTLY|LEADS ELSEWHERE|variable is missing|global is missing|other frames|other line|OTHER PLACE/;
const differences = (r: Report, gdbs: RegExp | null) =>
  r.differences
    .filter((d) => wrong.test(d.kind) && !gdbs?.test(d.kind === "OTHER PLACE" ? d.kind : d.what))
    .map((d) => `${d.kind}: ${d.where}: ${d.what} is ${d.here}, gdb says ${d.there}`);

for (const [files, there, gdbs] of [
  [["flow.c"], true, /^(lock|shared|own)\b/], // what the other thread changes, whenever it gets there
  [["layout.c"], true, null],
  [["storage.c", "storage.h"], true, null],
  [["mappings.c"], true, null],
  [["shared.c"], true, /^(more|name)\b/], // the end of what is left: gdb sees that nothing is there; and a name made by chance
  [["classes.cpp"], true, null],
  [["containers.cpp"], true, null],
  [["owned.rs"], has("rustc"), /^(ArcInner<|t\.0\.|threads\b|u8\[48\]|OTHER PLACE)/], // threads count there and ask for memory, each run in its own order
  [["collections.rs"], has("rustc"), null],
  [["shapes.zig"], !!zig, null],
  [["collections.zig"], !!zig, null],
] as const)
  test(`${files[0]} runs the same in the time machine and under gdb`, { skip: !there || !has("gdb") }, async () => {
    const { against } = await import("./trace/against-gdb.ts");
    const all = Object.fromEntries(files.map((f) => [f, readFileSync(join(folder, f), "utf8")]));
    const r = await against(basename(files[0]), all, { main: files[0], limit: files[0] === "owned.rs" ? 700 : 400 });
    assert.ok(r.stops > 35 && r.values > 5000, `${r.stops} stops, ${r.values} values: ${r.problem}`);
    assert.deepEqual(differences(r, gdbs), []);
  });

test("so does one test of an exercise, where main and malloc are not the reader's", { skip: !has("gdb") }, async () => {
  const { against } = await import("./trace/against-gdb.ts");
  const at = join(root, "test/trace/tested");
  const files = { "solution.cpp": readFileSync(join(at, "reference/solution.cpp"), "utf8") };
  const { end, ...made } = await tested(join(at, "tests.cpp"), "everything", files);
  const r = await against("tested", files, { ...made, limit: 400 });
  end();
  assert.ok(r.stops > 80 && r.values > 400, `${r.stops} stops, ${r.values} values: ${r.problem}`);
  assert.deepEqual(differences(r, null), []);
});

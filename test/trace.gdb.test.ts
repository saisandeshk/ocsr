// The time machine and gdb look at the same runs. Where gdb can tell, both have to say the same.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { basename, join } from "node:path";
import { test } from "node:test";
import { root } from "./lib/desk.ts";
import { zig } from "./lib/record.ts";

const has = (what: string) => spawnSync(what, ["--version"]).status === 0;
const folder = join(root, "test/trace/programs");
/** What would mislead a reader. The rest is in how the two take a value apart. */
const wrong =
  /VALUE DIFFERS|SHOWN DIFFERENTLY|LEADS ELSEWHERE|variable is missing|global is missing|other frames|other line|OTHER PLACE/;

for (const [files, there, gdbs] of [
  [["flow.c"], true, /^(lock|shared|own)\b/], // what the other thread changes, whenever it gets there
  [["layout.c"], true, null],
  [["storage.c", "storage.h"], true, null],
  [["mappings.c"], true, null],
  [["shared.c"], true, /^(more|name)\b/], // the end of what is left: gdb sees that nothing is there; and a name made by chance
  [["classes.cpp"], true, null],
  [["containers.cpp"], true, null],
  [["owned.rs"], has("rustc"), /^(ArcInner<|t\.0\.|threads\b|u8\[48\])/], // threads count there, and their handles stand anywhere
  [["collections.rs"], has("rustc"), null],
  [["shapes.zig"], !!zig, null],
  [["collections.zig"], !!zig, null],
] as const)
  test(`${files[0]} runs the same in the time machine and under gdb`, { skip: !there || !has("gdb") }, async () => {
    const { against } = await import("./trace/against-gdb.ts");
    const all = Object.fromEntries(files.map((f) => [f, readFileSync(join(folder, f), "utf8")]));
    const r = await against(basename(files[0]), all, { main: files[0], limit: files[0] === "owned.rs" ? 700 : 400 });
    assert.ok(r.stops > 35 && r.values > 5000, `${r.stops} stops, ${r.values} values: ${r.problem}`);
    // Where an async function keeps its variables is up to the allocator, and that to which thread came first.
    // And in shared.c the child writes at some moment between its start and the end of the wait for it.
    const chance = (d: { kind: string; where: string }) =>
      (/OTHER PLACE/.test(d.kind) && /\{async_fn/.test(d.where)) || /line (25|30), (main|heap) shared\.c/.test(d.where);
    const found = r.differences.filter((d) => wrong.test(d.kind) && !gdbs?.test(d.what) && !chance(d));
    assert.deepEqual(
      found.map((d) => `${d.kind}: ${d.where}: ${d.what} is ${d.here}, gdb says ${d.there}`),
      [],
    );
  });

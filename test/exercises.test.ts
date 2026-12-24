// The tests we wrote for exercises are held to their own standard: the reference solution passes all of them, every
// typical mistake beside it (reference/wrong-*) is caught, and what the exercise begins with builds but does not pass.
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { extname, join, relative } from "node:path";
import { after, before, test } from "node:test";
import { root, startDesk, type Desk } from "./lib/desk.ts";

const all = join(root, "content/tests"), found: string[] = [], only = process.env.ONLY;
const look = (dir: string) => { for (const e of readdirSync(dir, { withFileTypes: true })) if (e.isDirectory()) { if (e.name === "reference") found.push(dir); else look(join(dir, e.name)); } };
if (existsSync(all)) look(all);
let d: Desk; before(async () => { d = await startDesk(); }); after(() => d.stop());

/** Checks a text as the answer to an exercise, in a workspace of its own. */
async function check(ref: string, text: string, ext: string, beside: string[]) {
  const [, project, step] = ref.split("/"), ws = (await d.api("POST", "/workspaces", { name: ref })).data.id, path = step ? `projects/${project}/${step}${ext}` : `projects/${project}/main${ext}`;
  for (const f of beside) await d.api("PUT", `/workspaces/${ws}/file/projects/${project}/${f.split("/").pop()}`, { text: readFileSync(f, "utf8") });
  await d.api("PUT", `/workspaces/${ws}/file/${path}`, { text }); const r = await d.api("POST", `/check/${ws}`, { path }); assert.equal(r.status, 200, r.data.error); await d.api("DELETE", `/workspaces/${ws}`); return r.data;
}
const told = (r: any) => (r.broken ? `${r.broken} ${JSON.stringify(r.problems?.[0]?.message ?? "")}` : r.results.filter((x: any) => x.ok === false).map((x: any) => `${x.name}: ${x.message ?? x.asserted ?? `${x.got} instead of ${x.want}`}`).join("; "));

for (const dir of found) {
  const ref = relative(all, dir); if (only && !ref.includes(only)) continue;
  test(ref, async () => {
    assert.ok(existsSync(join(dir, "about.md")), "about.md says what the tests expect"); const files = readdirSync(join(dir, "reference")), good = files.filter((f) => /^solution\.\w+$/.test(f)), beside = files.filter((f) => !/^(solution|wrong-)/.test(f)).map((f) => join(dir, "reference", f)); assert.ok(good.length, "a reference solution");
    for (const f of good) {
      const ext = extname(f), r = await check(ref, readFileSync(join(dir, "reference", f), "utf8"), ext, beside); assert.equal(told(r), "", `${f} passes`); assert.ok(r.total >= 3, `${r.total} tests are too few`); assert.ok(r.ms < 15_000, `it takes ${Math.round(r.ms)} ms`);
      const wrong = files.filter((x) => x.startsWith("wrong-") && extname(x) === ext); assert.ok(wrong.length >= 2, "at least two typical mistakes to catch");
      for (const w of wrong) { const x = await check(ref, readFileSync(join(dir, "reference", w), "utf8"), ext, beside); assert.ok(!x.broken, `${w} builds: ${told(x)}`); assert.ok(x.passed < x.total, `${w} is caught`); }
      const start = join(dir, "start" + ext); if (existsSync(start)) { const s = await check(ref, readFileSync(start, "utf8"), ext, beside); assert.ok(!s.broken, `the starter builds: ${told(s)}`); assert.ok(s.passed < s.total, "the starter does not pass yet"); }
    }
  });
}

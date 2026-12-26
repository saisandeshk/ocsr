// The routes in content/routes, held to what a route promises: every step is there, tells what to do with it, and each stage ends
// with something made. Whoever writes one runs this: node --test test/routes.test.ts
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { basename } from "node:path";
import { after, before, describe, it, test } from "node:test";
import { parse as yaml } from "yaml";
import { routeFiles, routeId, type Written } from "../server/modules/content/routes.ts";
import type { Atlas, Doc } from "../shared/types.ts";
import { startDesk, type Desk } from "./lib/desk.ts";

const all = routeFiles().map((f) => ({ id: routeId(f), text: readFileSync(f, "utf8") }));
const read = (text: string) => yaml(text) as Written;
let d: Desk;
let atlas: Atlas;
let here = false;
before(async () => {
  d = await startDesk();
  here = (await d.api("GET", "/content")).data.sources.every((x: any) => x.here);
  atlas = (await d.api("GET", "/atlas")).data;
});
after(() => d.stop());

/** Wherever words are: [where, the words, how long they may be]. */
function* words(r: Written): Generator<[string, string, number]> {
  yield ["title", r.title, 44];
  if (r.asked) yield ["asked", r.asked, 60];
  yield ["text", r.text, 300];
  yield ["gives", r.gives, 160];
  for (const [i, g] of r.stages.entries()) {
    const at = `stage ${i + 1}`;
    yield [`${at}, title`, g.title, 34];
    yield [`${at}, text`, g.text, 280];
    yield [`${at}, gives`, g.gives, 120];
    for (const [k, s] of g.steps.entries()) {
      yield [`${at}, step ${k + 1}`, s.do, 300];
      if (s.title) yield [`${at}, step ${k + 1}, title`, s.title, 90];
    }
  }
}
describe("each route", () => {
  for (const { id, text } of all) {
    it(`${id} is well formed and speaks plainly`, () => {
      const r = read(text);
      for (const [where, all, most] of words(r)) {
        assert.equal(typeof all, "string", `${where} is missing`);
        const said = all.replace(/\[([^\]]+)\]\([^)]*\)/g, "$1"); // a link counts with its words alone
        assert.ok(said.trim() === said && said.length > 2, `${where} is empty, or has blanks around it`);
        assert.ok(said.length <= most, `${where} has ${said.length} signs, and ${most} is the most: ${said}`);
        assert.doesNotMatch(
          said,
          /[—–!]| - |\bsimply\b|\bjust\b|\bsimple\b|\beasy\b|\beasily\b|\bdelve\b|\bcrucial\b/i,
          `${where}: ${said}`,
        );
        assert.doesNotMatch(
          said,
          /\b(\d+|one|two|three|a few|half an?|an?) (minutes?|hours?|days?|weeks?|months?|evenings?|weekends?)\b/i,
          `${where} says how long it takes, which nobody can know: ${said}`,
        );
        assert.equal((said.match(/`/g) ?? []).length % 2, 0, `${where} has an odd backtick`);
      }
      assert.ok(r.stages.length >= 4 && r.stages.length <= 7, `${r.stages.length} stages`);
      const refs = r.stages.flatMap((g) => g.steps.map((s) => s.ref ?? s.url));
      assert.deepEqual(
        refs.filter((x, i) => refs.indexOf(x) !== i),
        [],
        "nothing comes twice",
      );
      assert.ok(refs.length >= 15 && refs.length <= 36, `${refs.length} steps in all`);
      for (const g of r.stages) {
        assert.ok(g.steps.length >= 2 && g.steps.length <= 7, `"${g.title}" has ${g.steps.length} steps`);
        assert.doesNotMatch(g.gives, /[.]$/, "what a stage gives is a thing, and no sentence");
        for (const s of g.steps) {
          assert.ok(!!s.ref !== !!s.url, "a step has a ref or a url");
          if (s.url) assert.match(s.url, /^https:\/\/\S+$/);
        }
      }
    });
    it(`${id} leads through things that are there`, async (t) => {
      if (!here) return t.skip("the material is not on this machine");
      const lost = (await d.api("GET", "/content")).data.missing.filter((m: string) => m.startsWith(`route ${id}:`));
      assert.deepEqual(lost, []);
      const r = atlas.routes.find((x) => x.id === id)!;
      const docs = new Map<string, Doc>();
      for (const s of r.stages.flatMap((g) => g.steps))
        if (s.kind !== "link") {
          const a = await d.api("GET", "/doc/" + s.ref);
          assert.equal(a.status, 200, `${s.ref}: ${a.data.error}`);
          docs.set(s.ref, a.data);
        }
      for (const g of r.stages) {
        for (const s of g.steps) {
          const doc = docs.get(s.ref);
          if (!doc) continue;
          // Lessons that are private keep their titles for themselves: a route file is public.
          if (s.kind === "lesson" && s.title.split(" ").length > 3)
            for (const [where, said] of words(read(all.find((x) => x.id === id)!.text)))
              assert.ok(!said.includes(s.title), `${where} has the title of a lesson in it: ${s.title}`);
          const place = (a?: string) => {
            if (!a) return -1;
            const i = doc.toc.findIndex((x) => x.id === a);
            assert.ok(i >= 0, `${s.ref} has no heading ${a}. It has: ${doc.toc.map((x) => x.id).join(", ")}`);
            return doc.html.indexOf(`id="${a}"`);
          };
          const [a, b] = [place(s.from), place(s.until)];
          if (s.until) assert.ok(b > a, `${s.ref}: ${s.until} comes before ${s.from ?? "its beginning"}`);
        }
        const last = g.steps.at(-1)!;
        const makes = g.steps.some(
          (s) => s.kind === "exercise" || s.kind === "problem" || /Milestone|Capstone/.test(s.title),
        );
        assert.ok(makes, `"${g.title}" ends without anything made or solved: ${last.title}`);
      }
    });
  }
});
test("routes name each other, and one is for whoever does not know yet", () => {
  assert.equal(new Set(all.map((r) => r.id)).size, all.length);
  assert.equal(all.filter((r) => read(r.text).asked).length, 1);
  assert.equal(basename(routeFiles()[0]), "01-unsure.yaml");
});

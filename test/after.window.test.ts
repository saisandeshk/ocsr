// From a lesson to the problems that train what it teaches (content/practice.yaml), from one of them to the next, and back to the lesson.
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import type { Atlas, Doc } from "../shared/types.ts";
import { openApp, shown, startDesk, type Desk } from "./lib/desk.ts";

const LESSON = "data-structures-and-algorithms/prefix-sums-and-difference-arrays";
let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
let atlas: Atlas;
let here = false;
before(async () => {
  d = await startDesk();
  atlas = (await d.api("GET", "/atlas")).data;
  here = !!atlas.practice[LESSON]?.length;
  if (here) a = await openApp(d);
});
after(async () => {
  await a?.browser.close();
  await d.stop();
});

test("no problem has two places in a course, and the first ones are there to begin with", (t) => {
  if (!here) return t.skip("the material is not on this machine");
  const seen = new Map<string, string>();
  for (const [lesson, problems] of Object.entries(atlas.practice)) {
    assert.ok(problems.length, `${lesson} has none`);
    for (const p of problems) {
      const key = `${lesson.split("/")[0]} ${p.ref}`;
      assert.equal(seen.get(key), undefined, `${p.ref} belongs to ${seen.get(key)} and to ${lesson}`);
      seen.set(key, lesson);
    }
  }
});

test("a lesson ends with its problems, each says where it is taught, and one leads to the next", async (t) => {
  if (!here) return t.skip("the material is not on this machine");
  const { page } = a;
  const all = atlas.practice[LESSON];
  const lesson = (await d.api("GET", "/doc/" + LESSON)).data as Doc;
  const { id } = (await d.api("POST", "/workspaces", { name: "Sums" })).data;
  const source = { id: "s1", kind: "lesson", ref: LESSON, title: lesson.title };
  await d.api("PATCH", "/workspaces/" + id, { active: "s1", sources: [source], view: "both" });
  await a.go("/w/" + id);
  const list = page.getByRole("region", { name: "Practice" });
  await shown(page, list.getByText(`${all.length} problems train what this lesson teaches.`));
  await list.getByRole("button", { name: `Show all ${all.length}` }).click();
  assert.equal(await list.getByRole("listitem").count(), all.length);

  await list.getByRole("button", { name: all[0].title }).click();
  await shown(page, page.getByRole("heading", { level: 1, name: all[0].title }));
  const back = page.getByRole("button", { name: `Taught in ${lesson.no} ${lesson.title}` });
  await shown(page, back);

  // Solved, it leads to the next one about the same lesson, and not to what follows in its set.
  const at = `practice/${all[0].ref.slice("trentorch/".length)}/solution.py`;
  await page.getByRole("button", { name: /^Start$/ }).click();
  await page.locator(".monaco-editor .view-line").first().waitFor();
  const code = (await d.api("GET", `/doc/${all[0].ref}/solution`)).data.files.find((f: any) =>
    f.path.endsWith(".py"),
  ).text;
  await d.api("PUT", `/workspaces/${id}/file/${at}`, { text: code });
  await page.locator(".monaco-editor").first().click();
  await page.keyboard.press("Alt+t");
  const next = page.locator(".tests .next", { hasText: all[1].title });
  await shown(page, next);
  await next.click();
  await shown(page, page.getByRole("heading", { level: 1, name: all[1].title }));

  await back.click();
  await shown(page, list.getByText(`You have solved 1 of ${all.length}.`));
  assert.deepEqual(a.errors, []);
});

test("beside the editor an example with long lines is set smaller, and ends where the page ends", async (t) => {
  if (!here) return t.skip("the material is not on this machine");
  const { page } = a;
  const ref = "trentorch/agentic-tool-selection"; // it has a line of 84 letters
  const { title } = (await d.api("GET", "/doc/" + ref)).data as Doc;
  const { id } = (await d.api("POST", "/workspaces", { name: "Long lines" })).data;
  const source = { id: "s1", kind: "problem", ref, title };
  await d.api("PATCH", "/workspaces/" + id, { active: "s1", sources: [source], view: "both" });
  await a.go("/w/" + id);
  await shown(page, page.getByRole("heading", { level: 1, name: title }));
  const code = page.locator(".lesson .code-text").first();
  const is = () => code.evaluate((e) => [e.scrollWidth - e.clientWidth, parseFloat(getComputedStyle(e).fontSize)]);
  const [over, size] = await is();
  assert.equal(over, 0);
  assert.ok(size > 11 && size < 12.3, `${size} px`);
  // With the page alone there is room enough for letters of the usual size.
  await page.keyboard.press("Alt+1");
  await page.locator(".view.wide").waitFor();
  const [none, full] = await is();
  assert.equal(none, 0);
  assert.ok(full > 12.5, `${full} px`);
});

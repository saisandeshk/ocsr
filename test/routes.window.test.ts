// On a route, as a reader goes along it: from the front page into its workspace, through a stretch of a lesson, from stage to stage.
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import type { Atlas } from "../shared/types.ts";
import { openApp, ours, startDesk, type Desk } from "./lib/desk.ts";

let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
let atlas: Atlas;
let here = false;
const wrong: string[] = [];
before(async () => {
  d = await startDesk();
  here = (await d.api("GET", "/content")).data.sources.every((x: any) => x.here);
  atlas = (await d.api("GET", "/atlas")).data;
  a = await openApp(d);
  a.page.on("pageerror", (e) => ours(e) && wrong.push(e.message));
});
after(async () => {
  await a?.browser.close();
  await d.stop();
});
const marks = async () => (await d.api("GET", "/progress")).data.marks;
/** What the window sends goes out a moment later. */
async function until(what: () => Promise<unknown>, why: string) {
  for (let i = 0; !(await what()); i++) {
    assert.ok(i < 60, why);
    await a.page.waitForTimeout(50);
  }
}
const spaces = async () => (await d.api("GET", "/workspaces")).data as { id: string; route?: string; active: string }[];

test("whoever does not know where to go begins with one click", async (t) => {
  if (!here) return t.skip("the material is not on this machine");
  const p = a.page;
  const begin = p.getByRole("region", { name: "Where to begin" });
  await begin.waitFor();
  // Whoever has only opened a page so far has no direction either.
  const page = { id: "s", kind: "site", title: "A page", url: "https://example.org/" };
  await d.api("POST", "/workspaces", { name: "A page", sources: [page] });
  await p.getByRole("button", { name: /^Continue/ }).waitFor();
  await begin.getByRole("button", { name: /^One book, six programs/ }).click();
  await p.getByRole("heading", { level: 1, name: "One book, six programs" }).waitFor();
  assert.match(p.url(), /#\/route\/unsure$/);
  await p.getByRole("button", { name: /^Start/ }).click();
  await p.getByRole("region", { name: "Your route" }).waitFor();
  const [w] = await spaces();
  assert.equal(w.route, "unsure");
  const goal = async () => (await d.api("GET", "/prefs")).data.goal;
  await until(async () => (await goal()) === "route/unsure", "it is on the front page from now on");
  await p.getByRole("treeitem", { name: /Most Frequent Characters/, selected: true }).waitFor();
});

test("what the tests have passed is done, and between two stages stands what was made", async (t) => {
  if (!here) return t.skip();
  const p = a.page;
  const guide = p.getByRole("region", { name: "Your route" });
  // Not solved yet: the way on is there, and claims nothing.
  await guide.getByRole("button", { name: /^Go on without it/ }).click();
  await p.getByRole("heading", { level: 1, name: "Count the words of a book" }).waitFor();
  assert.ok(!(await marks())["trentorch/sheet-top-characters"].done);
  await d.api("PATCH", "/progress", {
    "trentorch/sheet-top-characters": { passed: true },
    "desk/words/count": { passed: true },
  });
  await guide.getByText("You have made: a program that says which words a book uses most.").waitFor();
  await guide.getByRole("button", { name: "Go on", exact: true }).click();
  await p.getByText("A program that says which words a book uses most").waitFor();
  await p.getByRole("button", { name: "Read it" }).click();
});

test("a stretch of a lesson begins and ends where the route says, and the lesson stays unread", async (t) => {
  if (!here) return t.skip();
  const p = a.page;
  const step = atlas.routes.find((r) => r.id === "unsure")!.stages[1].steps[0];
  assert.equal(step.key, `${step.ref}@${step.until}`);
  const seen = (id: string) =>
    p.evaluate((id) => {
      const r = document.querySelector(`.lesson [id="${id}"]`)?.getBoundingClientRect();
      return !!r && r.top > 60 && r.top < innerHeight;
    }, id);
  await p.waitForFunction((id) => !!document.querySelector(`.lesson [id="${id}"]`), step.from!);
  await until(() => seen(step.from!), "it opens where the stretch begins");
  const end = p.getByRole("complementary", { name: "Your route goes on from here" });
  await end.scrollIntoViewIfNeeded();
  assert.ok(
    await end.evaluate(
      (e, id) =>
        !!(
          e.compareDocumentPosition(document.querySelector(`.lesson [id="${id}"]`)!) & Node.DOCUMENT_POSITION_FOLLOWING
        ),
      step.until!,
    ),
    "it stands before what the route leaves out",
  );
  await end.getByRole("button", { name: "Done, go on" }).click();
  await p.getByRole("heading", { level: 1, name: "Look at every letter" }).waitFor();
  await until(async () => (await marks())[step.key]?.read, "the stretch is done");
  assert.ok(!(await marks())[step.ref].read, "the lesson as a whole was not read");
  // The week's record tells it all the same, under the name of the lesson.
  const did = (await d.api("GET", "/days")).data.days[0].did as { ref: string; what: string; title: string }[];
  assert.ok(did.some((x) => x.what === "read" && x.ref === step.ref && x.title === step.title));
});

test("back at the front page the route says what comes next, and leads into the same workspace", async (t) => {
  if (!here) return t.skip();
  const p = a.page;
  await p.evaluate(() => (location.hash = "#/"));
  const mine = p.getByRole("region", { name: "Your route" });
  await mine.getByText("3 of 18").waitFor();
  await mine.getByRole("button", { name: /^Build: Look at every letter/ }).click();
  await p.getByRole("heading", { level: 1, name: "Look at every letter" }).waitFor();
  const all = await spaces();
  assert.equal(all.filter((w) => w.route === "unsure").length, 1);
});

test("an exercise of the desk's own begins with its files, and is checked like any other", async (t) => {
  if (!here) return t.skip();
  const p = a.page;
  await p.getByRole("button", { name: /^Start in C/ }).click();
  await p.locator(".monaco-editor .view-line").first().waitFor();
  const [w] = await spaces();
  for (const f of ["letters.c", "book.txt", "line.txt"]) {
    const got = await d.api("GET", `/workspaces/${w.id}/file/projects/words/${f}`);
    assert.equal(got.status, 200, `${f} lies in the workspace`);
  }
  const r = (await d.api("POST", `/check/${w.id}`, { path: "projects/words/letters.c" })).data;
  assert.equal(r.ref, "desk/words/letters");
  assert.ok(r.total >= 5 && r.passed < r.total, "what it begins with does not pass yet");
});

test("a route is offered where one chooses a goal, and found by its name", async (t) => {
  if (!here) return t.skip();
  const p = a.page;
  await p.evaluate(() => (location.hash = "#/map?goal"));
  await p.getByRole("option", { name: /I am not sure yet/ }).waitFor();
  await p.getByRole("combobox", { name: "A route, a line or a station" }).fill("six programs");
  await p.keyboard.press("Enter");
  await p.getByRole("heading", { level: 1, name: "One book, six programs" }).waitFor();
  await p.getByRole("button", { name: /^CS\s*Route$/ }).click();
  await p.getByText("The stations that this route still passes through.").waitFor();
  assert.deepEqual(wrong, []);
});

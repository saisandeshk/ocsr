// On a route, as a reader goes along it: from the front page into its workspace, through a stretch of a lesson, from stage to stage.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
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
  assert.ok(!(await marks())["trentorch/sheet-top-characters"]?.done); // what was opened is sent a moment later
  // The key does what the button does.
  await p.keyboard.press("Alt+g");
  await p.getByRole("heading", { level: 1, name: "One book, six programs" }).waitFor();
  assert.ok(!(await marks())["desk/words/count"]?.done, "going on does not say that it was built");
  await p.getByRole("treeitem", { name: /Count the words of a book/ }).click();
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
  assert.equal(step.key, `${step.ref}@part`);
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
  // Its page says: write line.txt under Arguments, and run it from there.
  const sheet = p.getByRole("dialog", { name: "How this file is run" });
  await p.getByRole("button", { name: "How this file is run" }).click();
  await sheet.getByLabel("Arguments").fill("line.txt");
  await p.keyboard.press("Control+Enter");
  await sheet.waitFor({ state: "hidden" });
});

test("what was begun in one workspace is offered in another, and copied there", async (t) => {
  if (!here) return t.skip();
  const p = a.page;
  const [w] = await spaces();
  const mine = "/* mine, half done */\nint main(void) { return 0; }\n";
  await d.api("PUT", `/workspaces/${w.id}/file/projects/words/letters.c`, { text: mine });
  await d.api("PUT", `/workspaces/${w.id}/file/projects/words/book.txt`, { text: "Another book.\n" });
  // What lies there already is not written over.
  await d.api("POST", `/given/${w.id}`, { ref: "desk/words/letters" });
  const book = async (id: string) => (await d.api("GET", `/workspaces/${id}/file/projects/words/book.txt`)).data.text;
  assert.equal(await book(w.id), "Another book.\n");
  const source = { id: "e", kind: "exercise", ref: "desk/words/letters", title: "Look at every letter" };
  const other = (await d.api("POST", "/workspaces", { name: "Elsewhere", sources: [source] })).data.id;
  await p.evaluate((id) => (location.hash = "#/w/" + id), other);
  await p.getByRole("button", { name: "Go on with yours from One book, six programs" }).click();
  await p.getByRole("button", { name: "Open your file" }).waitFor();
  const there = async () => (await d.api("GET", `/workspaces/${other}/file/projects/words/letters.c`)).data.text;
  await until(async () => (await there()) === mine, "it goes on with what was written on the route");
  assert.match(await book(other), /^CHAPTER I/, "and the book came with it");
  // Both are found, the one that was written in last first.
  const begun = (await d.api("GET", "/begun/desk/words/letters")).data;
  assert.deepEqual(
    begun.map((x: any) => x.workspace),
    [other, w.id],
  );
  assert.deepEqual((await d.api("GET", "/begun/computer-systems/your-first-c-program")).data, []);
  await p.evaluate((id) => (location.hash = "#/w/" + id), w.id);
  await p.getByRole("region", { name: "Your route" }).waitFor();
});

test("when all tests pass, the next step of the route comes next, and not the next of the project", async (t) => {
  if (!here) return t.skip();
  const p = a.page;
  const [w] = await spaces();
  const text = readFileSync(
    new URL("../content/tests/desk/words/letters/reference/solution.c", import.meta.url),
    "utf8",
  );
  const at = `/workspaces/${w.id}/file/projects/words/letters.c`;
  assert.equal((await d.api("PUT", at, { text })).status, 200);
  await p
    .locator(".monaco-editor", { hasText: /\{0\};\s\/\*/ })
    .first()
    .waitFor();
  await p.keyboard.press("Alt+t");
  const step = atlas.routes.find((r) => r.id === "unsure")!.stages[1].steps[2];
  await p.getByRole("button", { name: `Next ${step.title}`, exact: true }).click();
  await p.getByRole("treeitem", { name: new RegExp(step.title), selected: true }).waitFor();
});

test("a tick can be taken back, also from a lesson that was read as a whole", async (t) => {
  if (!here) return t.skip();
  const p = a.page;
  const step = atlas.routes.find((r) => r.id === "unsure")!.stages[1].steps[0];
  await d.api("PATCH", "/progress", { [step.ref]: { read: true } });
  await p.evaluate(() => (location.hash = "#/route/unsure"));
  const stage = p.getByRole("button", { name: /^Look underneath/ });
  await stage.waitFor();
  if ((await stage.getAttribute("aria-expanded")) === "false") await stage.click();
  await p.getByRole("button", { name: `Not done: ${step.title}` }).click();
  await p.getByRole("button", { name: `Done: ${step.title}`, exact: true }).waitFor();
  await until(async () => {
    const m = await marks();
    return !m[step.key]?.read && !m[step.ref]?.read;
  }, "neither the stretch nor the lesson counts as read");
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
});

test("at its end the route begins with that, and asks where to go on", async (t) => {
  if (!here) return t.skip();
  const p = a.page;
  const all = atlas.routes.find((r) => r.id === "unsure")!.stages.flatMap((g) => g.steps);
  await p.evaluate(() => (location.hash = "#/route/unsure"));
  await p.locator(".page h1", { hasText: "One book, six programs" }).waitFor();
  await p.evaluate(() => document.querySelector(".page")!.scrollTo({ top: 1e5 }));
  await d.api("PATCH", "/progress", Object.fromEntries(all.map((s) => [s.key, { done: true }])));
  await p.getByText("You have been all the way.").waitFor();
  await until(() => p.evaluate(() => document.querySelector(".page")!.scrollTop === 0), "its beginning is in view");
  const onward = await p.locator(".onward button b").allInnerTexts();
  assert.ok(onward.length && new Set(onward).size === onward.length, "each route is offered once");
  assert.deepEqual(wrong, []);
});

// The goal and the days: where the reader wants to get, what is next on the way there, and what was done on which day.
import assert from "node:assert/strict";
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { after, before, test } from "node:test";
import { days, morning, type Day, type Days } from "../shared/days.ts";
import { openApp, startDesk, type Desk } from "./lib/desk.ts";

const HOUR = 3_600_000;
let d: Desk;
let here = false;
let atlas: any;
before(async () => {
  d = await startDesk();
  here = (await d.api("GET", "/content")).data.sources.every((x: any) => x.here);
  if (here) atlas = (await d.api("GET", "/atlas")).data;
});
after(() => d.stop());
const get = async (q = ""): Promise<Days> => (await d.api("GET", "/days" + q)).data;
/** What the clock would have to run for: written into the desk's own tables. */
const wrote = (f: (db: DatabaseSync) => void) => {
  const db = new DatabaseSync(join(d.home, "desk.db"));
  db.exec("pragma busy_timeout=5000");
  f(db);
  db.close();
};
const lessons = (t: string): string[] => atlas.topics[t].parts.flatMap((p: any) => p.lessons.map((l: any) => l.ref));

test("a day begins at four in the morning, also when the clocks change", () => {
  const at = (h: number, day = 10) => new Date(2026, 5, day, h, 30).getTime();
  assert.equal(morning(at(3)), new Date(2026, 5, 9, 4).getTime());
  assert.equal(morning(at(4)), new Date(2026, 5, 10, 4).getTime());
  assert.equal(morning(at(23)), morning(at(1, 11)));
  for (const month of [2, 3, 9, 10])
    // where there is summer time, one of these days has 23 hours, or 25
    for (let i = 0, day = new Date(2026, month, 1, 4).getTime(); i < 31; i++, day = days(day, 1))
      assert.equal(new Date(day).getHours(), 4);
});

test("a day tells what was finished, looked at, written and remembered, and nothing that was only passed", async (t) => {
  if (!here) return t.skip();
  assert.deepEqual(await get(), { days: [] }, "nothing yet");
  const [one, two] = lessons("c-programming");
  const today = morning();
  const problem = atlas.topics["c-programming"].projects[0].steps[0].ref;
  await d.api("PATCH", "/progress", { [one]: { read: true }, [problem]: { passed: true } });
  const w = (await d.api("POST", "/workspaces", { name: "Pointers", path: "core" })).data;
  await d.api("PATCH", "/workspaces/" + w.id, {
    sources: [
      { id: "page", kind: "site", title: "A page", url: "https://example.org/a" },
      { id: "film", kind: "video", title: "A film", url: "https://youtu.be/aaaaaaaaaaa", at: { seconds: 75 } },
    ],
    active: "film",
  });
  // New, and then written into. One that only came is not the reader's work.
  await d.api("PUT", `/workspaces/${w.id}/file/came.c`, { text: "int came;\n" });
  await d.api("PUT", `/workspaces/${w.id}/file/mine.c`, { text: "" });
  await d.api("PUT", `/workspaces/${w.id}/file/mine.c`, { text: "int mine;\n" });
  let [day] = (await get()).days;
  assert.deepEqual(
    day.did.map((x) => [x.what, x.ref, x.path]),
    [
      ["read", one, "core"],
      ["solved", problem, "core"],
    ],
  );
  assert.match(day.did[0].by!, /^Lesson \d/);
  assert.deepEqual(day.wrote.map((x) => [x.name, x.files]), [["Pointers", ["mine.c"]]]); // prettier-ignore
  assert.deepEqual(day.seen, [], "a film that was only opened");

  wrote((db) => {
    db.prepare("update seen set first = first - ?").run(20 * 60_000);
    const put = db.prepare("insert into reviews (card, at, grade, ms, before) values ('x', ?, ?, 1, null)");
    for (const grade of [1, 3, 3]) put.run(today + HOUR, grade);
    put.run(today - HOUR, 3); // before four: yesterday
    db.prepare("insert into progress values (?,null,?,null,null,null)").run(two, days(today, -8) + HOUR);
  });
  const all = await get();
  assert.deepEqual(all.days.map((x: Day) => x.at), [today, days(today, -1)], "the last seven, newest first"); // prettier-ignore
  assert.equal(all.first, days(today, -8), "and when it all began");
  day = all.days[0];
  assert.deepEqual([day.asked, day.kept], [3, 2]);
  assert.equal(all.days[1].asked, 1);
  assert.deepEqual(
    day.seen.map(({ kind, title, place, workspace, open }) => ({ kind, title, place, workspace, open })),
    [{ kind: "video", title: "A film", place: { seconds: 75 }, workspace: w.id, open: true }],
  );
  assert.equal((await get(`?from=${days(today, -10)}`)).days.at(-1)!.did[0].ref, two);
  // A workspace that is gone takes what was open in it along; what was learned stays.
  await d.api("DELETE", "/workspaces/" + w.id);
  day = (await get()).days[0];
  assert.deepEqual([day.seen.length, day.wrote.length, day.did.length], [0, 0, 2]);
});

test("a goal is chosen by what one can do there, and the front page leads to it", async (t) => {
  if (!here) return t.skip();
  await d.api("POST", "/workspaces", { name: "Something" });
  await d.api("PATCH", "/progress", { "python-programming": { done: true } });
  const { browser, page, errors, go } = await openApp(d);
  try {
    await page.getByRole("button", { name: "Choose a goal" }).click();
    const box = page.getByRole("combobox", { name: "A route, a line or a station" });
    await box.waitFor();
    assert.ok(await page.getByRole("option", { name: /You can work on kernels/ }).isVisible(), "what one can do there");
    await box.fill("no such thing at all");
    await page.getByText("There is no route, line or station of that name.").waitFor();
    await box.fill("operating sys");
    await page.keyboard.press("Enter");
    await page.getByRole("heading", { name: "The way to Operating Systems" }).waitFor();
    // The next station is open beside it, with the one button that begins it.
    const sheet = page.locator("aside.sheet");
    await sheet.getByRole("button", { name: /^(Start with|Read|Continue) \d/ }).waitFor();
    await page.getByText("Your goal. 3 stations to go, one after the other.").waitFor();

    // What is known already is marked in one go; until it is done, no station moves.
    await page.getByRole("button", { name: "Mark what I know" }).click();
    await page.getByRole("heading", { name: "What do you know already?" }).waitFor();
    await sheet.waitFor({ state: "detached" });
    await page.getByRole("listbox", { name: "Map" }).focus();
    await page.keyboard.press("ArrowRight");
    await page.keyboard.press("Enter");
    await page.getByRole("button", { name: "Done" }).click();
    // Whoever knows a station needs nothing that only leads to it.
    await page.getByText("Your goal. One station to go.").waitFor();

    await go("#/");
    const way = page.getByRole("region", { name: "On the way to Operating Systems" });
    await way.getByText("1 to go").waitFor();
    assert.equal(await way.getByRole("listitem").count(), 1);
    await page.reload();
    await way.waitFor();

    // From the map straight into the lesson, with one click.
    await way.getByText("1 to go").waitFor();
    await go("#/map/core/c-programming");
    const lesson = (await sheet.getByRole("button", { name: /^(Start with|Read|Continue) \d/ }).innerText())
      .split("\n")
      .at(-1)!;
    await sheet.getByRole("button", { name: /^(Start with|Read|Continue) \d/ }).click();
    await page.getByRole("heading", { level: 1, name: lesson.trim() }).waitFor();

    // The desk goes on without one as before.
    await go("#/map?goal");
    await page.getByRole("button", { name: "Go on without a goal" }).click();
    await go("#/");
    await page.getByRole("region", { name: /^Next on/ }).waitFor();
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
});

test("the last seven days are on the front page, and each thing leads back to where it was", async (t) => {
  if (!here) return t.skip();
  const w = (await d.api("POST", "/workspaces", { name: "Lists" })).data;
  await d.api("PATCH", "/workspaces/" + w.id, {
    sources: [
      { id: "a", kind: "code", title: "Something else", ref: "x" },
      { id: "b", kind: "site", title: "Linked lists, drawn", url: "https://example.org/lists" },
    ],
    active: "b",
  });
  wrote((db) => db.prepare("update seen set first = first - ?").run(20 * 60_000));
  await d.api("PATCH", "/workspaces/" + w.id, { active: "a" });
  const { browser, page, errors } = await openApp(d);
  try {
    const week = page.getByRole("region", { name: "The last seven days" });
    await week.getByText(/^Read 1 lesson, solved 1 exercise, answered 4 questions/).waitFor();
    assert.equal(await week.getByRole("listitem").count(), 7);
    await week.getByRole("button", { name: /^Today/ }).click();
    await page.getByRole("heading", { name: "Your days" }).waitFor();
    await page.getByRole("button", { name: /Studied Linked lists, drawn/ }).click();
    await page.waitForFunction((id) => location.hash === "#/w/" + id, w.id);
    await page.locator('.pane [role=tab][aria-selected="true"]', { hasText: "Linked lists, drawn" }).waitFor();
    assert.deepEqual(errors.filter((e) => !/example\.org|Failed to load/.test(e)), []); // prettier-ignore
  } finally {
    await browser.close();
  }
});
test("sixty exercises of one's own are told in a moment", async () => {
  const marks: Record<string, object> = {};
  for (let i = 0; i < 60; i++) {
    const at = join(d.home, "made", "thing-" + i);
    mkdirSync(at, { recursive: true });
    const about = '{"title":"A","of":"A lecture","kind":"video","scope":"x"}';
    writeFileSync(
      join(at, "exercise.md"),
      `---\ntitle: "Thing ${i}"\nlang: python\nabout: ${about}\n---\n\nBuild it.\n`,
    );
    marks["made/thing-" + i] = { passed: true };
  }
  await d.api("PATCH", "/progress", marks);
  await d.api("GET", "/days");
  const t = performance.now();
  const { did } = (await d.api("GET", "/days")).data.days[0];
  assert.ok(performance.now() - t < 300, "each is read once, and not all of them for each");
  assert.equal(did.filter((x: any) => /^Thing/.test(x.title)).length, 60);
});

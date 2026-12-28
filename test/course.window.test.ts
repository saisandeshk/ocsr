// A course on a website, as somebody follows it: from the button in the bar of the site over its steps to what was added later.
import assert from "node:assert/strict";
import { mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { pathToFileURL } from "node:url";
import type { Route } from "../shared/types.ts";
import { type Desk, patience, startDesk } from "./lib/desk.ts";
import { type Helped, openHelped, website } from "./lib/helper.ts";

/** Some pages, each of them with nothing but its number. */
function pdf(name: string, pages: number) {
  const parts = ["<< /Type /Catalog /Pages 2 0 R >>", ""];
  const kids: string[] = [];
  for (let n = 1; n <= pages; n++) {
    const text = `BT /F1 24 Tf 72 700 Td (${name}, page ${n}) Tj ET`;
    parts.push(`<< /Length ${text.length} >>\nstream\n${text}\nendstream`);
    parts.push(
      `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents ${parts.length} 0 R /Resources << /Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> >> >> >>`,
    );
    kids.push(`${parts.length} 0 R`);
  }
  parts[1] = `<< /Type /Pages /Kids [${kids.join(" ")}] /Count ${pages} >>`;
  let out = "%PDF-1.4\n";
  const at = parts.map((p, i) => {
    const begins = out.length;
    out += `${i + 1} 0 obj\n${p}\nendobj\n`;
    return `${String(begins).padStart(10, "0")} 00000 n \n`;
  });
  const table = out.length;
  return `${out}xref\n0 ${at.length + 1}\n0000000000 65535 f \n${at.join("")}trailer << /Size ${at.length + 1} /Root 1 0 R >>\nstartxref\n${table}\n%%EOF\n`;
}

let d: Desk;
let h: Helped;
let t: Awaited<ReturnType<typeof website>>;
let lectures = 5;
const names = ["Lists", "Trees", "Graphs", "Hashing", "Sorting", "Strings"];
const row = (n: number) =>
  `<tr><td>Jan ${n * 3}</td><td>Lecture ${n}: ${names[n - 1]}</td><td><a href="/slides${n}.pdf">slides</a> <a href="/notes${n}">notes</a></td></tr>${n === 2 ? `<tr><td>Jan 8</td><td>Assignment 1: A list of one's own</td><td><a href="/a1">handout</a></td></tr>` : ""}`;
before(async () => {
  const load = "--import " + pathToFileURL(join(import.meta.dirname, "lib/names.mjs"));
  d = await startDesk({ env: { NODE_OPTIONS: load, OCSR_ALLOW_PRIVATE: "1" } });
  t = await website((q, r) => {
    const path = new URL(q.url!, "http://x").pathname;
    if (/^\/slides\d\.pdf$/.test(path))
      return r.writeHead(200, { "Content-Type": "application/pdf" }).end(pdf(path.slice(1, -4), 4));
    r.writeHead(200, { "Content-Type": "text/html" });
    // The page of a lecture, with its film in a player that is told by its own words what to show, or put there by a script.
    if (path === "/film1")
      return r.end(
        `<title>Lecture 1</title><h1>Lecture 1</h1><div id="v" data-setup="x"></div><video-js data-setup='{"sources":[{"type":"video/youtube","src":"https://www.youtube.com/watch?v=abcdefghij1"}]}'></video-js>`,
      );
    if (path === "/film2")
      return r.end(
        `<title>Lecture 2</title><h1>Lecture 2</h1><div id="v"></div><script>setTimeout(() => (v.innerHTML = '<iframe src="https://www.youtube.com/embed/abcdefghij2?loop=0"></iframe>'), 1200)</script>`,
      );
    if (path !== "/course") return r.end(`<title>${path.slice(1)}</title><h1>${path.slice(1)}</h1><p>Words.</p>`);
    // The lectures are put in by a script, a moment after the page is there. One is there only for those who look into the page.
    const rows = Array.from({ length: lectures }, (_, i) => row(i + 1)).join("");
    r.end(
      `<title>CS900: Tests</title><h1>CS900: Tests</h1><style>.old { display: none }</style><table id="all"><tr><th>Date</th><th>Topic</th><th>Materials</th></tr><tr class="old"><td>Jan 1</td><td>Lecture 0: Not any more</td><td><a href="/none">notes</a></td></tr></table><script>setTimeout(() => all.insertAdjacentHTML("beforeend", ${JSON.stringify(rows)}), 300)</script>`,
    );
  });
  const url = `${t.url}/course`;
  const w = await d.api("POST", "/workspaces", {
    name: "CS900",
    sources: [{ id: "s", kind: "site", title: "CS900", url }],
  });
  h = await openHelped(d, { hash: "#/w/" + w.data.id });
  await h.ready();
});
after(async () => {
  await h?.close();
  t.close();
  await d.stop();
});
const own = async (): Promise<Route> => (await d.api("GET", "/routes")).data.routes[0];
const marks = async () => (await d.api("GET", "/progress")).data.marks;
const button = (name: string | RegExp) => h.app().getByRole("button", { name, exact: typeof name === "string" });
const picture = async (name: string) => {
  const dir = process.env.OCSR_PICTURES;
  if (!dir) return;
  mkdirSync(dir, { recursive: true });
  await h.page.waitForTimeout(400);
  await h.page.screenshot({ path: join(dir, name + ".png") });
};
const until: Helped["until"] = (...a) => h.until(...a);

test("a page that is a course offers to be followed, and shows what it is", async () => {
  await button("Follow").waitFor();
  await picture("1-site");
  await button("Follow").click();
  const p = h.app();
  await p.getByText("5 lectures and 1 assignment").waitFor();
  assert.equal(await p.getByRole("textbox", { name: "Name of the route" }).inputValue(), "CS900: Tests");
  const step = (name: string) => p.getByRole("checkbox", { name, exact: true });
  assert.ok(await step("Lists").isChecked());
  assert.equal(await p.getByText("Not any more").count(), 0, "what the page hides is not in it");
  // Without the last lecture, without notes, and with a name of the reader's own.
  await step("Sorting").click();
  await p
    .getByRole("group", { name: "What is on the route" })
    .getByRole("button", { name: /^Notes/ })
    .click();
  await p.locator("textarea[aria-label='Name of the step']").first().fill("Linked lists");
  await p.getByText("4 lectures and 1 assignment").waitFor();
  await picture("2-preview");
  // Somebody in a hurry stays on the keys until something happens. It is one route all the same.
  await h.page.keyboard.down("Control");
  for (let i = 0; i < 80 && (await button(/^Follow it/).count()); i++) await h.page.keyboard.down("Enter");
  await h.page.keyboard.up("Enter");
  await h.page.keyboard.up("Control");
  await p.locator("article").getByRole("heading", { level: 1, name: "CS900: Tests" }).waitFor();
  await p.locator(".toast", { hasText: "You follow it now" }).hover(); // it stays as long as somebody reads it
  assert.equal((await d.api("GET", "/routes")).data.routes.length, 1);
  const r = await own();
  assert.deepEqual(
    r.stages.flatMap((g) => g.steps.map((s) => `${s.no ?? ""} ${s.title}: ${s.links!.map((l) => l.kind)}`)),
    ["1 Linked lists: slides", "2 Trees: slides", " Assignment 1: A list of one's own: assignment", "3 Graphs: slides", "4 Hashing: slides"], // prettier-ignore
  );
  await until(async () => (await d.api("GET", "/prefs")).data.goal === "route/" + r.id, "it is the goal");
  // The workspace that was there for the page is the one of the route now.
  const spaces = (await d.api("GET", "/workspaces")).data;
  assert.deepEqual([spaces.length, spaces[0].route, spaces[0].name], [1, r.id, "CS900: Tests"]);
  await picture("3-route");
});

test("a paper read up to its last page is done, and with it the step; the key goes on", async () => {
  const p = h.app();
  const said = p.locator(".toast", { hasText: "You follow it now" });
  assert.equal(await said.count(), 1);
  await button(/^Start/).click();
  await said.waitFor({ state: "detached", timeout: 1500 * patience });
  const guide = p.getByRole("region", { name: "Your route" });
  await guide.getByText("Linked lists").waitFor();
  const page = p.locator('input[aria-label^="Page, or"]');
  await until(async () => (await page.inputValue()) === "1", "the paper");
  const read = async () => Object.keys(await marks()).filter((k) => /^link/.test(k));
  await p.locator(".on [role=document]").hover();
  // To the end at once: nobody has read that.
  await h.page.keyboard.press("End");
  await until(async () => (await page.inputValue()) === "4", "the last page");
  await h.page.keyboard.press("Home");
  await until(async () => (await page.inputValue()) === "1", "the first page");
  assert.deepEqual(await read(), []);
  for (let i = 0; i < 60 && (await page.inputValue()) !== "4"; i++) {
    await h.page.mouse.wheel(0, 250);
    await h.page.waitForTimeout(40);
  }
  await until(async () => (await read()).length === 1, "the paper is done");
  await guide.getByRole("button", { name: "Go on", exact: true }).waitFor();
  await picture("4-read");
  // The next one takes the place of the last, and the key says that it is done.
  await h.page.keyboard.press("Alt+g");
  await guide.getByText("Trees").waitFor();
  await until(async () => {
    const { sources } = (await d.api("GET", "/workspaces/" + (await d.api("GET", "/workspaces")).data[0].id)).data;
    const papers = sources.filter((s: { kind: string }) => s.kind === "pdf").map((s: { url: string }) => s.url);
    return papers.join() === t.url + "/slides2.pdf";
  }, "the slides in the same tab");
  await until(async () => (await page.inputValue()) === "1", "the second paper");
  await h.page.keyboard.press("Alt+g");
  await guide.getByText("Assignment 1").waitFor();
  const r = await own();
  const second = r.stages.flatMap((g) => g.steps)[1];
  await until(async () => (await marks())[second.key]?.read, "the step is done because the reader says so");
  assert.equal(await p.getByRole("treeitem", { name: /Trees/ }).getByLabel("Done").count(), 1);
});

test("a course that goes on brings what is new, and nothing that was left out", async () => {
  lectures = 6;
  const p = h.app();
  await p.getByRole("button", { name: "CS900: Tests" }).first().waitFor();
  await h.page.keyboard.press("Control+k");
  await p.getByRole("combobox").last().fill("look again");
  await p
    .getByRole("option", { name: /Look again for new lectures/ })
    .first()
    .click();
  // The machine sees nothing there, for a script fills the page. The window does.
  await button("Open its page and look from there").click();
  await button("Look again").click();
  await p.getByText(/1 new step: Strings/).waitFor();
  const r = await own();
  const titles = r.stages.flatMap((g) => g.steps.map((s) => s.title));
  assert.deepEqual(titles, [
    "Linked lists",
    "Trees",
    "Assignment 1: A list of one's own",
    "Graphs",
    "Hashing",
    "Strings",
  ]);
});

test("one's own route is changed by hand, and another window sees it", async () => {
  const p = h.app();
  const r = await own();
  await p.evaluate((id) => (location.hash = "/follow/" + id), r.id);
  const title = p.getByRole("textbox", { name: "Name of the route" });
  await until(async () => (await title.inputValue()) === "CS900: Tests", "the route");
  await title.fill("Algorithms");
  // A step goes up with the arrow keys, over the one before it.
  const steps = () =>
    p
      .locator("textarea[aria-label='Name of the step']")
      .evaluateAll((l) => l.map((x) => (x as HTMLTextAreaElement).value));
  await p.getByRole("button", { name: /^Move Hashing/ }).focus();
  for (let i = 0; i < 3; i++) await h.page.keyboard.press("ArrowUp");
  await until(async () => (await steps())[2] === "Hashing", "Hashing in the third place");
  const more = p.getByRole("textbox", { name: /^One more step/ }).last();
  await more.fill("Write a summary");
  await more.press("Enter");
  await more.fill(`${t.url}/notes1`);
  await more.press("Enter");
  await p.getByRole("checkbox", { name: "Graphs", exact: true }).click();
  await picture("5-change");
  await h.page.keyboard.press("Control+Enter");
  await p.locator("article").getByRole("heading", { level: 1, name: "Algorithms" }).waitFor();
  const now = await own();
  assert.deepEqual(
    now.stages.flatMap((g) => g.steps.map((s) => s.title)),
    ["Linked lists", "Trees", "Hashing", "Assignment 1: A list of one's own", "Strings", "Write a summary", "notes1"],
  );
  assert.equal(now.stages[0].steps[1].key, r.stages[0].steps[1].key, "what is done stays done");

  // Somebody changes it elsewhere: this window has it at once.
  await d.api("PUT", "/routes/" + r.id, { ...now, title: "Algorithms, again", changed: now.own!.changed });
  await p.locator("article").getByRole("heading", { level: 1, name: "Algorithms, again" }).waitFor();

  // While it is open to be changed here, too. What was begun is kept, and writes over nothing without a word.
  const elsewhere = async (title: string) => {
    const r = await own();
    await d.api("PUT", "/routes/" + r.id, { ...r, title, changed: r.own!.changed });
  };
  await p.evaluate((id) => (location.hash = "/follow/" + id), r.id);
  await until(async () => (await title.inputValue()) === "Algorithms, again", "the route once more");
  await elsewhere("Named elsewhere");
  await until(async () => (await title.inputValue()) === "Named elsewhere", "nothing was begun, so it follows");
  await title.fill("Named here");
  await elsewhere("Named elsewhere, twice");
  await h.page.waitForTimeout(300);
  await button(/^Save/).click();
  await button("Save mine").waitFor();
  assert.deepEqual([(await own()).title, await title.inputValue()], ["Named elsewhere, twice", "Named here"]);
  await button("Save mine").click();
  await p.locator("article").getByRole("heading", { level: 1, name: "Named here" }).waitFor();
});

test("a route that one begins oneself takes what is open, and goes away when one says so", async () => {
  const p = h.app();
  await p.getByRole("treeitem", { name: /Linked lists/ }).click();
  await p.getByRole("region", { name: "Your route" }).getByText("Linked lists").waitFor();
  await h.page.keyboard.press("Control+k");
  await p.getByRole("combobox").last().fill("add what is open");
  await p
    .getByRole("option", { name: /Add what is open/ })
    .first()
    .click();
  await p.getByRole("combobox").last().fill("My plan for the exam");
  await p.getByRole("option", { name: /My plan for the exam/ }).click();
  await p.getByText("Added to My plan for the exam").waitFor();
  const plan = (await d.api("GET", "/routes")).data.routes.find((r: Route) => r.title === "My plan for the exam");
  assert.equal(plan.stages[0].steps[0].links[0].url, `${t.url}/slides1.pdf`);
  await button("Show the route").click();
  await p.locator("article").getByRole("heading", { level: 1, name: "My plan for the exam" }).waitFor();
  // The front page says what it is, and not that nothing is open in it.
  assert.equal(plan.text, "1 step");
  const here = await p.evaluate(() => location.hash);
  await p.evaluate(() => (location.hash = "/"));
  await p.locator(".home li").getByText("1 step", { exact: true }).waitFor();
  await p.evaluate((x) => (location.hash = x), here);
  await button("More").last().click();
  await p.getByRole("menuitem", { name: "Delete the route" }).click();
  await p.getByRole("dialog").getByRole("button", { name: "Delete the route" }).click();
  await p.getByText(/^Deleted My plan for the exam/).waitFor();
  assert.equal((await d.api("GET", "/routes")).data.routes.length, 1);
  // The machine found nothing on the page that a script fills, and refused to write over the other window's route, and said so.
  assert.deepEqual(
    h.errors.filter((e) => !/\b(409|502)\b/.test(e)),
    [],
  );
  assert.ok(readFileSync(join(d.home, "routes/cs900-tests.json"), "utf8").includes("Named here"));
});

test("the film on a lecture's page plays in the desk: as a step of a course, and from the bar over the page", async () => {
  const p = h.app();
  const link = (n: number) => ({ kind: "video", title: "Video", url: `${t.url}/film${n}` });
  const { data: r } = await d.api("POST", "/routes", {
    title: "Films",
    stages: [{ title: "Lectures", steps: [{ title: "The first", links: [link(1)] }] }],
  });
  await p.evaluate((id) => (location.hash = "/route/" + id), r.id);
  await p.getByRole("button", { name: /^Start/ }).click();
  let ws = "";
  const tabs = async () => (await d.api("GET", "/workspaces/" + ws)).data.sources as { kind: string; url: string }[];
  await until(async () => (ws = await p.evaluate(() => /#\/w\/([\w-]+)/.exec(location.hash)?.[1] ?? "")), "it opens");
  const film = (n: number) => `https://www.youtube.com/watch?v=abcdefghij${n}`;
  await until(async () => (await tabs()).some((s) => s.kind === "video" && s.url === film(1)), "the film itself");
  // It is the step of the course, though another address stands there.
  await p.getByRole("region", { name: "Your route" }).getByText("The first").waitFor();

  await h.page.keyboard.press("Control+l");
  await p.getByRole("combobox").last().fill(`${t.url}/film2`);
  await h.page.keyboard.press("Enter");
  await button("Watch the film").click();
  await until(async () => (await tabs()).some((s) => s.kind === "video" && s.url === film(2)), "from the page");
});

test("a playlist that was found later gives the lectures their recordings, and Start plays the first", async () => {
  const p = h.app();
  // What is kept of a playlist is not asked for again. So YouTube has whatever stands here.
  const cache = join(process.env.OCSR_TEST_CACHE || join(homedir(), ".cache/ocsr-work/cache"), "video");
  const file = join(cache, "youtube-PLocsrwindow.json");
  mkdirSync(cache, { recursive: true });
  const items = ["Lecture 1: Lists", "Lecture 2: Trees", "A trailer"].map((title, i) => ({
    id: "ocsrwindow" + i,
    title,
  }));
  writeFileSync(file, JSON.stringify({ title: "CS901", by: "", chapters: [], items }));
  try {
    const steps = ["Lists", "Trees", "Graphs"].map((title, i) => ({
      title,
      no: String(i + 1),
      what: "lecture",
      links: [{ kind: "slides", title: "", url: `${t.url}/slides${i + 1}.pdf` }],
    }));
    const { data: r } = await d.api("POST", "/routes", { title: "Recorded", stages: [{ title: "Lectures", steps }] });
    await p.evaluate((id) => (location.hash = "/route/" + id), r.id);
    await p.locator("article").getByRole("heading", { level: 1, name: "Recorded" }).waitFor();
    await button("More").last().click();
    await p.getByRole("menuitem", { name: "Add recordings" }).click();
    const box = p.getByRole("dialog");
    const link = box.getByRole("textbox", { name: "Link to a playlist" });
    // A single video first, which is not what was asked for.
    await link.fill("https://youtu.be/ocsrwindow0");
    await link.press("Enter");
    await box.getByRole("alert").getByText("That is a single video").waitFor();
    await link.fill("https://www.youtube.com/watch?v=ocsrwindow0&list=PLocsrwindow");
    await box.getByText("2 of 3 lectures have their recording here").waitFor();
    assert.equal(await box.getByRole("checkbox", { name: "A trailer" }).isChecked(), false);
    await picture("6-recordings");
    await box.getByRole("button", { name: "Add 2 recordings" }).click();
    await p.getByText("Added 2 recordings").waitFor();
    const now: Route = (await d.api("GET", "/routes")).data.routes.find((x: Route) => x.id === r.id);
    assert.deepEqual(
      now.stages.map((g) => g.steps.map((s) => s.links!.map((l) => l.kind).join())),
      [["recording,slides", "recording,slides", "slides"]],
    );
    await button(/^Start/).click();
    await p.getByRole("region", { name: "Your route" }).getByText("Lists").waitFor();
    await until(async () => {
      const ws = await p.evaluate(() => /#\/w\/([\w-]+)/.exec(location.hash)?.[1]);
      const tabs: { kind: string; url: string }[] = ws ? (await d.api("GET", "/workspaces/" + ws)).data.sources : [];
      return tabs.some((s) => s.kind === "video" && s.url.includes("ocsrwindow0"));
    }, "the recording");
  } finally {
    rmSync(file, { force: true });
  }
});

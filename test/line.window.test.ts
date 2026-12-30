// The desk over a line that is slow, or gone: what a window asks for, what can still be done, and that nothing is lost.
import assert from "node:assert/strict";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { nextOf } from "../shared/next.ts";
import { type Desk, openApp, patience, startDesk } from "./lib/desk.ts";
import { line, type Line } from "./lib/line.ts";

let d: Desk;
let way: Line;
let a: Awaited<ReturnType<typeof openApp>>;
let id = "";
let asked: string[] = [];
const file = (name: string) => join(d.home, "workspaces", id, name);
const until = async (what: string, f: () => unknown, ms = 10_000) => {
  for (const end = Date.now() + ms * patience; !(await f()); await new Promise((r) => setTimeout(r, 30)))
    if (Date.now() > end) assert.fail("Waited in vain: " + what);
};
const go = (hash: string) => a.page.evaluate((h) => void (location.hash = h), hash);

before(async () => {
  d = await startDesk({ env: { SHELL: "/bin/bash" } });
  way = await line(d.port, "here");
  id = (await d.api("POST", "/workspaces", { name: "Far away" })).data.id;
  mkdirSync(file("src"));
  writeFileSync(file("a.c"), "int first;\n");
  writeFileSync(file("src/b.c"), "int second;\n");
  await d.api("PATCH", "/workspaces/" + id, {
    view: "code",
    ide: { tabs: ["a.c", "src/b.c"], active: "a.c", panel: "terminal" },
  });
  // The graphics card draws a terminal in which nobody can read here.
  a = await openApp({ ...d, base: way.base }, { args: ["--disable-3d-apis"] });
  a.page.setDefaultTimeout(8000 * patience);
  a.page.on("request", (r) => {
    const path = r.url().slice(way.base.length);
    if (path.startsWith("/api/")) asked.push(`${r.method()} ${path.slice(4)}`);
  });
});
after(async () => {
  await a?.browser.close();
  way?.close();
  await d?.stop();
});

test("a workspace opens with one question", async () => {
  await a.page.locator(".home .last").waitFor();
  await a.page.waitForLoadState("networkidle"); // the front page asks for the hunt of the day when it has nothing else to do
  asked = [];
  await go("/w/" + id);
  await a.page.locator(".view-line", { hasText: "first" }).waitFor();
  assert.equal(asked[0], `GET /workspaces/${id}?along=1`);
  const { data: w } = await d.api("GET", "/workspaces/" + id);
  const came = nextOf(w).map((path) => "GET " + path);
  assert.deepEqual(
    asked.filter((x) => came.includes(x)),
    [],
    "what came along is not asked for",
  );
});

test("the desk opened anew asks for nothing that came with its page", async () => {
  await a.page.waitForTimeout(1200); // the map has to get into the browser's cache
  await go("/");
  await a.page.locator(".home .last").waitFor();
  await a.page.reload();
  asked = [];
  await a.page.locator(".home .last").waitFor();
  // What takes the machine longer than a moment does not come along. On a slow one that is the hunt of the day.
  const came = await a.page.evaluate(() => Object.keys(JSON.parse(document.querySelector("#along")!.textContent!)));
  for (const path of ["/workspaces", "/progress", "/routes"]) assert.ok(came.includes(path), path);
  assert.deepEqual(
    asked.filter((x) => came.includes(x.replace("GET ", ""))),
    [],
  );
});

test("a file that is clicked as soon as it is to be seen opens, also when the editor takes its time to come", async () => {
  const other = (await d.api("POST", "/workspaces", { name: "In a hurry" })).data.id;
  for (const n of ["one.c", "two.c"])
    await d.api("PUT", `/workspaces/${other}/file/${n}`, { text: `int in_${n.slice(0, 3)};\n` });
  await d.api("PATCH", "/workspaces/" + other, { view: "code", ide: { tabs: [], active: null, files: true } });
  const page = await a.context.newPage();
  page.setDefaultTimeout(8000 * patience);
  await page.route("**/assets/monaco*", async (r) => {
    await new Promise((done) => setTimeout(done, 700));
    await r.continue();
  });
  await page.goto(`${way.base}/#/w/${other}`);
  await page.locator(".files >> text=two.c").first().dblclick();
  await page.locator(".view-line", { hasText: "in_two" }).waitFor();
  await page.waitForTimeout(300);
  assert.equal(await page.locator(".view-line", { hasText: "in_two" }).count(), 1, "and stays");
  await page.close();
});

test("in a terminal far away the letters stand there at once, and are what the shell draws then", async () => {
  await go("/w/" + id);
  const screen = a.page.locator(".shell:not([hidden]) .xterm-screen");
  const rows = a.page.locator(".shell:not([hidden]) .xterm-rows");
  await until("a prompt", async () => /\$\s*$/.test(await rows.innerText()));
  await screen.click();
  way.set({ away: 600, wide: 20 });
  await a.page.keyboard.type("e");
  await until("the first letter", async () => /\$ e/.test(await rows.innerText()));
  await a.page.keyboard.type("cho hallo");
  const guess = a.page.locator(".guess:not([hidden]) span");
  assert.equal((await guess.allTextContents()).join(""), "cho hallo");
  assert.doesNotMatch(await rows.innerText(), /hallo/);
  await until("the shell's own", async () => /echo hallo/.test(await rows.innerText()));
  await until("nothing left to guess", async () => !(await guess.count()));
  await a.page.keyboard.press("Enter");
  await until("the answer", async () => /\nhallo/.test(await rows.innerText()));
  way.set("here");
});

test("several lines that are pasted right after Enter wait for the prompt, and do not run", async () => {
  const { keyboard, context } = { keyboard: a.page.keyboard, context: a.context };
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await a.page.evaluate(() => navigator.clipboard.writeText("echo one > ran.txt\necho two > ran.txt\n"));
  await a.page.locator(".shell:not([hidden]) .xterm-screen").click();
  way.set({ away: 500, wide: 20 });
  await keyboard.type("echo before > before.txt\n");
  await until("the shell has Enter", () => existsSync(file("before.txt")));
  await keyboard.press("Control+Shift+V");
  await a.page.waitForTimeout(1800);
  assert.ok(!existsSync(file("ran.txt")), "nothing has run");
  await keyboard.press("Enter");
  await until("now it has", () => existsSync(file("ran.txt")) && /two/.test(readFileSync(file("ran.txt"), "utf8")));
  way.set("here");
});

test("without a line one writes on, opens the other tabs, answers a question, and all of it arrives, once", async () => {
  const { id: card } = (await d.api("POST", "/review/cards", { front: "Six by seven?", back: "42" })).data;
  await d.api("POST", "/review/cards", { front: "Seven by eight?", back: "56" });
  await a.page.waitForTimeout(1500); // what lies in the other tab is fetched when all is quiet
  await a.page.locator(".view-line", { hasText: "first" }).click();
  await a.page.keyboard.press("Control+Home");
  way.drop();
  await a.page.keyboard.type("// far\n");
  await a.page.locator("header .off").waitFor();
  await a.page.getByRole("tab", { name: "b.c" }).click();
  await a.page.locator(".view-line", { hasText: "second" }).waitFor();
  await until("it is said where the text is", async () =>
    /Kept on this/.test(await a.page.locator(".ide").innerText()),
  );
  assert.doesNotMatch(readFileSync(file("a.c"), "utf8"), /far/);
  way.mend();
  await until("the text", () => /^\/\/ far\nint first;/.test(readFileSync(file("a.c"), "utf8")));
  await a.page.locator("header .off").waitFor({ state: "detached" });

  // A review: the questions are here already, the answers wait.
  await go("/review");
  const front = a.page.locator("main", { hasText: /by (seven|eight)\?/ });
  await front.waitFor();
  await a.page.waitForTimeout(400);
  way.drop();
  const known = async () =>
    (await d.api("GET", "/review")).data as { due: number; fresh: number; today?: number; done?: number };
  const was = await known();
  for (let i = 0; i < 2; i++) {
    await a.page.keyboard.press("Space");
    await a.page.waitForTimeout(250);
    await a.page.keyboard.press("3");
    await a.page.waitForTimeout(250);
  }
  assert.deepEqual(await known(), was, "nobody has heard of it yet");
  // The window is closed before the line is back. The next one brings what this one has left.
  await a.page.goto("about:blank");
  way.mend();
  await a.page.goto(way.base);
  await until("both answers", async () => {
    const now = await known();
    return now.due + now.fresh === was.due + was.fresh - 2;
  });
  assert.ok(card);
});

test("without a line the palette says that the library is away, and looks again when it is back", async () => {
  await go("/w/" + id);
  await a.page.locator(".view-line").first().waitFor();
  way.drop();
  await a.page.locator("header .off").waitFor();
  await a.page.keyboard.press("Control+k");
  await a.page.keyboard.type("sticky");
  const away = a.page.getByText("Its library is searched when it is back");
  await away.waitFor();
  assert.equal(await a.page.getByText("Nothing matches that").count(), 0);
  await a.page.locator("#f0", { hasText: "Keep headings in view" }).waitFor(); // what the window knows is still found
  asked = [];
  way.mend();
  await away.waitFor({ state: "detached" });
  await until("another look", () => asked.some((x) => x.startsWith("GET /search?q=sticky")));
  await a.page.keyboard.press("Escape");
});

test("a program says what becomes of it without a line: one goes on, and one that has not begun starts then", async () => {
  await go("/");
  const { id: runs } = (await d.api("POST", "/workspaces", { name: "Runs" })).data;
  const files = { "slow.py": "print('begun', flush=True)\ninput()\n", "next.py": "print('it was', 6 * 7)\n" };
  await d.api("POST", `/workspaces/${runs}/files`, { do: "write", path: "", files, keep: false });
  await d.api("PATCH", "/workspaces/" + runs, {
    view: "code",
    ide: { tabs: ["slow.py", "next.py"], active: "slow.py", panel: "output" },
  });
  await go("/w/" + runs);
  await a.page.locator(".view-line", { hasText: "begun" }).waitFor();
  await a.page.waitForTimeout(1500); // the other file is fetched when all is quiet
  const out = a.page.locator(".out");
  await a.page.keyboard.press("Control+Enter");
  await out.locator(".xterm-rows", { hasText: "begun" }).waitFor();
  way.drop();
  await out.getByText("Connecting again. The program goes on.").waitFor();
  way.mend();
  await out.getByText("Connecting again").waitFor({ state: "detached" });
  await out.locator(".xterm").click();
  await a.page.keyboard.press("Enter");
  await out.getByRole("status").filter({ hasText: "Finished" }).waitFor();

  await a.page.getByRole("tab", { name: "next.py" }).click();
  await a.page.locator(".view-line", { hasText: "it was" }).waitFor();
  way.drop();
  await a.page.locator("header .off").waitFor();
  await a.page.keyboard.press("Control+Enter");
  await out.getByText("Connecting again. The program starts then.").waitFor();
  way.mend();
  await out.locator(".xterm-rows", { hasText: "it was 42" }).waitFor();
});

test("a narrow window says that the line is gone, and nothing in its bar lies over anything else", async () => {
  await go("/w/" + id);
  await a.page.locator(".ide").first().waitFor();
  const was = a.page.viewportSize()!;
  await a.page.setViewportSize({ width: 570, height: 800 });
  // As in the app, whose buttons lie over the end of the bar.
  await a.page.evaluate(() => document.documentElement.style.setProperty("--bar-right", "120px"));
  way.drop();
  const off = a.page.locator("header .off");
  await off.waitFor();
  assert.equal((await off.textContent())!.trim(), "Reconnecting");
  // A slow machine lays the bar out a moment later.
  let bad = "";
  for (let i = 0; i < 40 * patience; i++) {
    await a.page.waitForTimeout(100);
    const boxes = await a.page
      .locator("header.bar button, header .off")
      .evaluateAll((all) => all.map((x) => x.getBoundingClientRect().toJSON()).filter((b) => b.width));
    boxes.sort((x, y) => x.left - y.left);
    const over = boxes.slice(1).findIndex((b, i) => b.left < boxes[i].right - 1);
    bad = over >= 0 ? JSON.stringify(boxes.slice(over, over + 2)) : boxes.at(-1).right > 450 ? "It ends too late." : "";
    if (!bad) break;
  }
  assert.equal(bad, "");
  await a.page.evaluate(() => document.documentElement.style.removeProperty("--bar-right"));
  way.mend();
  await off.waitFor({ state: "detached" });
  await a.page.setViewportSize(was);
});

test("whoever uses the app hears nothing of a tunnel", async () => {
  way.drop();
  const says = (app: boolean) =>
    a.page.evaluate(async (app) => {
      if (app) document.documentElement.dataset.app = "";
      else delete document.documentElement.dataset.app;
      location.hash = "/w/not-there-" + app;
    }, app);
  await says(false);
  await a.page.locator(".toast", { hasText: "Is the tunnel to it up?" }).waitFor();
  await says(true);
  await a.page.locator(".toast", { hasText: "The app connects again as soon as it can." }).waitFor();
  await a.page.evaluate(() => delete document.documentElement.dataset.app);
  way.mend();
});

test("what is said twice under one name is done once, with the same answer", async () => {
  const headers = { Authorization: "Bearer " + d.key, "x-ocsr-once": "a name" };
  const make = async () =>
    (await fetch(d.base + "/api/workspaces", { method: "POST", headers, body: '{"name":"Twice"}' })).json() as any;
  const [one, two] = [await make(), await make()];
  assert.equal(one.id, two.id);
  const all = (await d.api("GET", "/workspaces")).data.filter((w: any) => w.name === "Twice");
  assert.equal(all.length, 1);
});

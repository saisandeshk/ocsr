// The places between the parts, where a learner loses the thread: who has the keys, where one was, what comes first, what is
// said when the line is gone.
import assert from "node:assert/strict";
import { after, before, mock, test } from "node:test";
import { App } from "../server/app.ts";
import { openApp, patience, startDesk, type Desk } from "./lib/desk.ts";
import { routeVoice } from "./lib/voices.ts";

let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
const slow = 8000 * patience;
before(async () => {
  d = await startDesk();
  a = await openApp(d);
  a.page.setDefaultTimeout(slow);
  // What a player does inside its frame is not what is tested here.
  await a.context.route(/^https?:\/\/[^/]*youtube/, (r) => r.abort());
});
after(async () => {
  await a.browser.close();
  await d.stop();
});

async function space(name: string, files: Record<string, string> = {}, sources: object[] = []) {
  const { id } = (await d.api("POST", "/workspaces", { name, sources })).data;
  await d.api("POST", `/workspaces/${id}/files`, { do: "write", path: "", files });
  await d.api("PATCH", "/workspaces/" + id, {
    active: sources.length ? "s" : null,
    ide: { tabs: Object.keys(files), active: Object.keys(files)[0] ?? null },
  });
  return id as string;
}
const visit = async (id: string, name: string) => {
  await a.go("/w/" + id);
  await a.page.waitForFunction((n) => document.title === n, name);
};
/** The front page, with something to go on with. */
const front = async () => {
  await space("Something");
  await a.go("/");
  await a.page.locator(".home .last").waitFor();
};
/** Waits until the keys are inside this. */
const holds = (css: string) => a.page.waitForFunction((c) => !!document.activeElement?.closest(c), css);
const video = { id: "s", kind: "video", url: "https://www.youtube.com/watch?v=aircAruvnKk", title: "A lecture" };

test("a workspace is found again as it was left: the cursor, and the half that had the keys", async () => {
  const { keyboard } = a.page;
  const code = await space("Homework", { "main.c": "int main(void) {\n  return 0;\n}\n" });
  const talk = await space("Lecture", { "b.txt": "notes\n" }, [video]);
  await visit(code, "Homework");
  await a.page.locator(".view-line", { hasText: "return" }).click();
  await keyboard.press("End");
  await keyboard.type(" // half");
  await visit(talk, "Lecture");
  await holds(".video"); // what was opened to be watched has the keys
  await visit(code, "Homework");
  await holds(".monaco-editor");
  await keyboard.type("way");
  await a.page.locator(".view-line", { hasText: "halfway" }).waitFor();
  // The same through the front page, and after the window was opened anew.
  await a.go("/");
  await a.page.locator(".home .last").waitFor();
  await keyboard.press("Enter");
  await holds(".monaco-editor");
  await keyboard.type(" there");
  await a.page.locator(".view-line", { hasText: /halfway.there/ }).waitFor();
  await a.page.reload();
  await holds(".monaco-editor");
  await keyboard.type(".");
  await a.page.locator(".view-line", { hasText: /there\./ }).waitFor();
});

test("adding to the notes takes the moment at a video, and the line in the code", async () => {
  const { keyboard } = a.page;
  const id = await space("Taking notes", { "a.py": "x = 1\n" }, [video]);
  const notes = async () => String((await d.api("GET", `/workspaces/${id}/file/notes.md`)).data?.text);
  const noted = async (what: RegExp) => {
    for (const end = Date.now() + slow; !what.test(await notes()); await a.page.waitForTimeout(50))
      assert.ok(Date.now() < end, "not noted: " + (await notes()));
  };
  await visit(id, "Taking notes");
  await holds(".video");
  await a.page.locator(".view-line", { hasText: /x.=.1/ }).waitFor();
  await keyboard.press("Control+Shift+C");
  await noted(/youtube.com.watch/);
  assert.doesNotMatch(await notes(), /x = 1/);
  await a.page.locator(".view-line", { hasText: /x.=.1/ }).click();
  await keyboard.press("Control+Shift+C");
  await noted(/x = 1/);
});

test("the palette goes back to the last workspace, and puts what is named so first", async () => {
  const { keyboard } = a.page;
  const one = await space("Sorting");
  const two = await space("What is a neural network?", { "my-theme.txt": "" });
  await visit(one, "Sorting");
  await visit(two, "What is a neural network?");
  const first = a.page.locator("#found [role=option]").first();
  await keyboard.press("Control+K");
  await first.filter({ hasText: "Sorting" }).waitFor();
  await keyboard.press("Enter");
  await a.page.waitForFunction(() => document.title === "Sorting");
  await keyboard.press("Control+K");
  await keyboard.type("neural");
  await keyboard.press("Enter");
  await a.page.waitForFunction(() => document.title === "What is a neural network?");
  // A command too, by any of its names; what only mentions the word comes after it.
  await keyboard.press("Control+K");
  await keyboard.type("theme");
  await a.page.locator("#found [role=option]", { hasText: "my-theme.txt" }).waitFor();
  await first.filter({ hasText: "dark and light" }).waitFor();
  await keyboard.press("Escape");
});

test("another question in the palette shows its answers from the first one on", async () => {
  const { keyboard } = a.page;
  await a.go("/");
  await keyboard.press("F1");
  const list = a.page.locator("#found");
  await list.getByRole("option").nth(20).waitFor();
  await keyboard.press("ArrowUp"); // round to the last one
  const top = () => list.evaluate((e) => e.scrollTop);
  await a.page.waitForFunction(() => document.getElementById("found")!.scrollTop > 100);
  await keyboard.type("o");
  await a.page.waitForFunction(() => document.querySelector("#found [aria-selected=true]")?.id === "f0");
  await list.getByRole("option").nth(12).waitFor();
  assert.equal(await top(), 0);
  await keyboard.press("Escape");
});

/** The lessons of the courses are not public, and so not on every machine. */
const lessons = async () => (await d.api("GET", "/content")).data.sources.every((x: any) => x.here);
test("a sentence somebody remembers is found first where it was said word for word", async (t) => {
  if (!(await lessons())) return t.skip("the courses are not here");
  const { keyboard } = a.page;
  await a.go("/");
  const at = [
    { id: "abcdefghijk", title: "A lecture on sorting", at: 61, text: "so the pivot is an element that we pick" },
  ];
  await a.page.route("**/api/said?*", (r) => r.fulfill({ json: at }));
  await keyboard.press("Control+K");
  const labels = a.page.locator("#found .label");
  await keyboard.type("pivot element");
  await a.page.locator("#found [role=option]", { hasText: "Quicksort" }).first().waitFor();
  await labels.filter({ hasText: "Said in a video" }).waitFor();
  // Two words are said in many places, so that is not what stands first once every answer is there.
  await labels.first().filter({ hasNotText: "Said in a video" }).waitFor();
  await keyboard.press("Control+a");
  await keyboard.type("pivot is an element");
  await labels.first().filter({ hasText: "Said in a video" }).waitFor();
  await keyboard.press("Enter");
  await a.page.locator(".video").getByText("1:01", { exact: true }).first().waitFor(); // and it opens at that moment
  await a.page.unroute("**/api/said?*");
});

test("one's own note is found by its words, before what others wrote", async () => {
  const { keyboard } = a.page;
  await a.go("/");
  const text =
    "[▸ 9:02 · A lecture on sorting](https://youtu.be/abcdefghijk?t=542)\n\nThis pivot is an element of luck";
  const group = { id: "w", name: "Sorting", at: 1, total: 1, blocks: [{ line: 1, kind: "video", text }] };
  await a.page.route("**/api/notes?*", (r) => r.fulfill({ json: [group] }));
  await keyboard.press("Control+K");
  await keyboard.type("pivot is an element");
  await a.page.locator("#found .label").first().filter({ hasText: "Notes" }).waitFor();
  assert.match(await a.page.locator("#f0").innerText(), /^This pivot is an element of luck\s+Sorting$/);
  await keyboard.press("Escape");
  await a.page.unroute("**/api/notes?*");
});

test("what can be set is found by the name it has in other editors, and is ready to be changed", async () => {
  const { keyboard } = a.page;
  await a.go("/");
  for (const [said, title, on] of [
    ["vim", "Vim keys", "input"],
    ["font size", "Reading size", "button"],
    ["trailing whitespace", "Tidy when saving", "input"],
  ]) {
    await keyboard.press("Control+K");
    await keyboard.type(said);
    await a.page.locator("#found .label").first().filter({ hasText: "Settings" }).waitFor();
    assert.match(await a.page.locator("#f0").innerText(), new RegExp("^" + title));
    await keyboard.press("Enter");
    await a.page
      .locator("dialog .row", { hasText: title })
      .locator(on + ":focus")
      .waitFor();
    await keyboard.press("Escape");
  }
  // Who helps is on a page of its own, and the arrow keys go on to the others.
  await keyboard.press("Control+K");
  await keyboard.type("who helps");
  await a.page.locator("#found .label").first().filter({ hasText: "Settings" }).waitFor();
  await keyboard.press("Enter");
  const page = (name: string) => a.page.locator("dialog nav [aria-current=page]:focus", { hasText: name }).waitFor();
  await page("Asking");
  await keyboard.press("ArrowUp");
  await page("Reviews");
  await keyboard.press("Home");
  await page("Look");
  await a.page.getByText("Reading size").waitFor();
  await keyboard.press("Escape");
  // What one learns about comes before it.
  await keyboard.press("Control+K");
  await keyboard.type("count");
  await a.page.locator("#found .label", { hasText: "Settings" }).waitFor();
  assert.doesNotMatch(await a.page.locator("#found .label").first().innerText(), /settings/i);
  await keyboard.press("Escape");
});

test("a workspace without a name takes that of the first thing opened in it", async () => {
  await front();
  const asked: string[] = [];
  const hear = (r: { method: () => string; url: () => string }) =>
    r.method() === "POST" && r.url().endsWith("/api/workspaces") && asked.push(r.url());
  a.page.on("request", hear);
  // Somebody in a hurry presses twice, and gets one.
  await a.page.keyboard.press("Alt+N");
  await a.page.keyboard.press("Alt+N");
  await a.page.waitForFunction(() => document.title === "Untitled");
  a.page.off("request", hear);
  assert.equal(asked.length, 1);
  await holds(".start form");
  await a.page.keyboard.type("https://example.com/binary-search");
  await a.page.keyboard.press("Enter");
  await a.page.waitForFunction(() => /binary.search/i.test(document.title));
});

test("on the front page, what is typed goes into its box, wherever the keys were", async () => {
  await front();
  await a.page.evaluate(() => (document.activeElement as HTMLElement).blur());
  await a.page.keyboard.type("graphs");
  assert.equal(await a.page.locator(".home .start input").inputValue(), "graphs");
  await a.page.keyboard.press("Escape");
});

test("the name of a program, typed on the front page, begins that program", async () => {
  await front();
  await a.page.locator(".home .start input").fill("squares.c");
  await a.page.getByRole("option", { name: /squares\.c.*Write it, in C/ }).waitFor();
  await a.page.keyboard.press("Enter");
  await a.page.waitForFunction(() => document.title === "squares");
  await holds(".monaco-editor");
  await a.page.keyboard.type('printf("%d", 7 * 7);');
  const id = await a.page.evaluate(() => location.hash.split("/").at(-1)!);
  const read = async () => (await d.api("GET", `/workspaces/${id}/file/squares.c`)).data.text as string;
  for (let i = 0; i < 100 && !/7 \* 7/.test(await read()); i++) await a.page.waitForTimeout(50);
  assert.match(
    await read(),
    /int main\(void\)\n\{\n {4}printf\("%d", 7 \* 7\);\n {4}return 0;/,
    "written into the program",
  );
  // What only looks like it is a name like any other.
  await front();
  await a.page.locator(".home .start input").fill("node.js basics");
  await a.page.getByRole("option", { name: /node\.js basics.*Start a new workspace/ }).waitFor();
  await a.page.keyboard.press("Escape");
});

test("a name that is entered twice in a hurry begins one workspace", async () => {
  await front();
  const box = a.page.locator(".home .start input");
  await box.fill("An evening with graphs");
  await a.page.getByRole("option", { name: /Start a new workspace/ }).waitFor();
  for (let i = 0; i < 80 && (await box.count()); i++) await a.page.keyboard.down("Enter");
  await a.page.keyboard.up("Enter");
  await a.page.waitForFunction(() => document.title === "An evening with graphs");
  const all: { name: string }[] = (await d.api("GET", "/workspaces")).data;
  assert.equal(all.filter((w) => w.name === "An evening with graphs").length, 1);
});

test("the keys of a page leave with it", async () => {
  await front();
  await a.go("/map");
  await a.page.waitForFunction(() => !document.querySelector(".home .last"));
  await a.page.evaluate(() => (document.activeElement as HTMLElement).blur());
  await a.page.keyboard.press("Enter"); // "Continue" on the front page
  await a.page.waitForTimeout(300);
  assert.match(a.page.url(), /#\/map/);
});

test("F6 goes from what is read to the code and back, and a button that one has gone to keeps the keys", async (t) => {
  if (!(await lessons())) return t.skip("the courses are not here");
  const { keyboard } = a.page;
  const lesson = { id: "s", kind: "lesson", ref: "computer-systems/creating-processes-with-fork", title: "fork" };
  const notes = { id: "n", kind: "notes", title: "Notes" };
  const id = await space("Both halves", { "a.py": "x = 1\n" }, [lesson, { ...video, id: "v" }, notes]);
  await visit(id, "Both halves");
  await holds(".reader");
  await a.page.locator(".view-line", { hasText: /x.=.1/ }).waitFor();
  const over = async (to: string) => {
    await keyboard.press("F6");
    await holds(to);
  };
  await over(".monaco-editor");
  await over(".reader");
  // The place that is read is noted a moment after a turn of the wheel. The button is still the one that Enter presses.
  const button = a.page.locator(".reader .tools button").first();
  await button.focus();
  const at = async () => JSON.stringify((await d.api("GET", "/workspaces/" + id)).data.sources[0].at);
  const was = await at();
  await a.page.locator(".reader .view").evaluate((v) => v.scrollBy(0, 900));
  for (const end = Date.now() + slow; (await at()) === was; await a.page.waitForTimeout(50))
    assert.ok(Date.now() < end, "the place is noted");
  assert.ok(await button.evaluate((b) => b === document.activeElement), "the button keeps the keys");
  // A half that is not to be seen comes along, with the same editor as before.
  const editor = await a.page.locator(".monaco-editor").first().elementHandle();
  await keyboard.press("Alt+1");
  await a.page.waitForFunction(() => !document.querySelector(".ide")!.clientWidth);
  await a.page.waitForTimeout(100);
  await over(".monaco-editor");
  assert.ok(await editor!.evaluate((e) => e.isConnected), "nothing was built anew");
  await keyboard.press("Alt+3");
  await over(".reader");
  await keyboard.press("Alt+]");
  await holds(".video");
  await over(".monaco-editor");
  await over(".video");
  await keyboard.press("Alt+]");
  await a.page.locator(".cm-content").waitFor();
  await over(".monaco-editor");
  await over(".cm-content");
});

test("a page at rest asks the server for nothing", async () => {
  await space("Something written", { "notes.md": "# Heaps\n\nA tree in a list.\n" });
  let asked: string[] = [];
  const hear = (r: { url(): string }) => void (/\/api\//.test(r.url()) && asked.push(r.url()));
  a.page.on("request", hear);
  for (const to of ["/", "/map", "/library", "/review", "/search?q=heap", "/notes"]) {
    await a.go(to);
    for (const end = Date.now() + slow; ; assert.ok(Date.now() < end, `${to} asks on and on: ${asked.at(-1)}`)) {
      asked = [];
      await a.page.waitForTimeout(300);
      if (!asked.length) break;
    }
  }
  a.page.off("request", hear);
});

test("a page can be left over a slow line, also while an answer for it is still coming", async () => {
  const id = await space("Far away");
  const late = (ms: number) => async (r: { continue(): Promise<void> }) => {
    await new Promise((ok) => setTimeout(ok, ms));
    await r.continue().catch(() => {}); // nobody waits for it any more
  };
  await a.go("/search?q=heap");
  await a.page.route("**/api/search?*", late(300));
  // The answer comes before the workspace, and after it.
  for (const [ms, words] of [
    [900, "heaps"],
    [0, "stacks"],
  ] as const) {
    await a.page.route(`**/api/workspaces/${id}?*`, late(ms));
    const asks = a.page.waitForRequest("**/api/search?*");
    await a.page.locator("main input").first().fill(words);
    await asks;
    await visit(id, "Far away");
    await a.page.waitForTimeout(400);
    assert.equal(await a.page.title(), "Far away", words);
    await a.page.unroute(`**/api/workspaces/${id}?*`);
    await a.go("/search?q=heap");
  }
  await a.page.unroute("**/api/search?*");
});

test("a part that did not load, as after an update under an open window, has a button that brings it", async () => {
  const id = await space("Older than its desk", {}, [video]);
  const page = await a.context.newPage();
  await page.route(/\/assets\/(Video|beside)-/, (r) => r.fulfill({ status: 404, body: "" }));
  await page.goto(`${d.base}/#/w/${id}`);
  const says = page.getByRole("alert").filter({ hasText: "This part did not load." });
  const again = says.getByRole("button", { name: "Reload the window" });
  await again.waitFor({ timeout: slow });
  await page.unroute(/\/assets\/(Video|beside)-/);
  await again.click();
  await page.locator(".video").first().waitFor({ timeout: slow });
  assert.equal(await says.count(), 0);
  await page.close();
});

test("a workspace can be left while its language server is still answering", async () => {
  const code = await space("Half read", { "main.c": "struct p { int x; };\nint main(void) {\n  return 0;\n}\n" });
  const other = await space("Elsewhere", { "a.txt": "x\n" });
  const page = await a.context.newPage();
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await routeVoice(page, /^\/ws\/lsp\//, (ws) => {
    const server = ws.connectToServer();
    ws.onMessage((m) => server.send(m));
    server.onMessage((m) => void setTimeout(() => ws.send(m), 300));
  });
  await page.goto(`${d.base}/#/w/${code}`);
  await page.waitForSelector(".view-line");
  await page.waitForTimeout(1200); // it has said what it can do, and is asked for the colors
  for (const to of [other, code, other, code, other]) {
    await page.evaluate((h) => void (location.hash = h), "/w/" + to);
    await page.waitForTimeout(to === code ? 150 : 400);
  }
  assert.deepEqual(errors, []);
  await page.close();
});

test("a workspace can be left while the words around the cursor are still being counted", async () => {
  const code = await space("Near words", { "near.py": "counted = 1\n\n" });
  const other = await space("Not near", { "a.txt": "x\n" });
  const page = await a.context.newPage();
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  // The answer to that question alone arrives late, as it does on a busy machine.
  await page.addInitScript(() => {
    const on = Object.getOwnPropertyDescriptor(Worker.prototype, "onmessage")!;
    const post = Worker.prototype.postMessage as (...a: unknown[]) => void;
    const near = new Set<string>();
    Worker.prototype.postMessage = function (...a: any[]) {
      if (a[0]?.method === "$computeWordRanges") near.add(a[0].req);
      post.apply(this, a);
    };
    Object.defineProperty(Worker.prototype, "onmessage", {
      ...on,
      set(f) {
        on.set!.call(this, f && ((e: MessageEvent) => void (near.has(e.data?.seq) ? setTimeout(() => f.call(this, e), 1500) : f.call(this, e)))); // prettier-ignore
      },
    });
    (window as any).near = near;
  });
  await page.goto(`${d.base}/#/w/${code}`);
  await page.locator(".monaco-editor .view-line").first().click();
  await page.keyboard.press("Control+End");
  await page.waitForTimeout(2500);
  await page.keyboard.type("print(counted, fo"); // within brackets it looks how near each word is used
  await page.waitForTimeout(300);
  assert.ok(await page.evaluate(() => (window as any).near.size), "they are asked for");
  await page.evaluate((h) => void (location.hash = h), "/w/" + other);
  await page.waitForTimeout(2500);
  assert.deepEqual(errors, []);
  await page.close();
});

test("an answer that comes when one writes the next word already brings the list for that word", async () => {
  const id = await space("Quick hands", { "main.py": "" });
  const page = await a.context.newPage();
  const asks: { id: number; position: { character: number } }[] = [];
  let say!: (m: object) => void;
  // A language server that knows words, and takes its time.
  await routeVoice(page, /^\/ws\/lsp\//, (ws) => {
    const send = (m: object) => ws.send(JSON.stringify({ jsonrpc: "2.0", ...m }));
    ws.onMessage((m) => {
      const x = JSON.parse(m);
      if (x.method === "textDocument/completion") asks.push({ id: x.id, position: x.params.position });
      else if (x.id !== undefined) send({ id: x.id, result: null });
    });
    if (!ws.path.includes("basedpyright")) return;
    say = send;
    const caps = { completionProvider: { triggerCharacters: ["."] } };
    setTimeout(() => send({ method: "ocsr/state", params: { phase: "ready", caps } }), 50);
  });
  const asked = async (n: number) => {
    for (const end = Date.now() + slow; asks.length < n; await page.waitForTimeout(20))
      assert.ok(Date.now() < end, `it is asked ${n} times, and not only ${asks.length}`);
    return asks[n - 1];
  };
  const answer = (to: { id: number }, ...labels: string[]) =>
    say({ id: to.id, result: { isIncomplete: true, items: labels.map((label) => ({ label, kind: 7 })) } });
  await page.goto(`${d.base}/#/w/${id}`);
  await page.locator(".monaco-editor .view-line").first().click();
  await page.waitForTimeout(400);
  await page.keyboard.type("c");
  const first = await asked(1);
  await page.keyboard.type("ounts = Cou");
  answer(first, "cat", "count");
  const second = await asked(2);
  assert.equal(second.position.character, "counts = Cou".length);
  answer(second, "Counter", "Country");
  await page.locator(".suggest-widget.visible .monaco-list-row", { hasText: "Counter" }).waitFor({ timeout: slow });
  await page.close();
});

test("a line that has gone silent is said to be gone, without anyone closing it", async () => {
  const page = await a.context.newPage();
  await page.clock.install();
  await page.routeWebSocket("**/ws/all", () => {}); // open, and nothing comes
  await page.goto(d.base + "/");
  await page.waitForSelector("header");
  await page.clock.fastForward(5_000);
  assert.equal(await page.locator("header .off").count(), 0);
  await page.clock.fastForward(26_000);
  await page.locator("header .off", { hasText: "Reconnecting" }).waitFor({ timeout: slow });
  await page.close();
});

test("the server is heard from every ten seconds", () => {
  mock.timers.enable({ apis: ["setInterval"] });
  try {
    let join!: (ws: object) => void;
    new App({} as any, { socket: (_: string, f: typeof join) => (join = f) } as any, {} as any);
    const said: string[] = [];
    join({ readyState: 1, on() {}, send: (m: string) => said.push(JSON.parse(m).name) });
    mock.timers.tick(20_000);
    assert.deepEqual(said, ["beat", "beat"]);
  } finally {
    mock.timers.reset();
  }
});

test("nothing went wrong on the way", () =>
  // The lecture is refused, as above.
  assert.deepEqual(
    a.errors.filter((e) => !/ERR_|Failed to load/i.test(e)),
    [],
  ));

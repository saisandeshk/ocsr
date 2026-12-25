// An owner's evenings in the window: what only goes wrong between two screens, or between two days.
import assert from "node:assert/strict";
import { createServer } from "node:net";
import { after, before, test } from "node:test";
import { openApp, patience, shown, startDesk, type Desk } from "./lib/desk.ts";

let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
before(async () => {
  d = await startDesk();
  a = await openApp(d);
  a.page.setDefaultTimeout(8000 * patience);
});
after(async () => {
  await a.browser.close();
  await d.stop();
});

async function space(name: string, files: Record<string, string>) {
  const { id } = (await d.api("POST", "/workspaces", { name })).data;
  await d.api("POST", `/workspaces/${id}/files`, { do: "write", path: "", files });
  const [first] = Object.keys(files);
  await d.api("PATCH", "/workspaces/" + id, { view: "code", ide: { tabs: [first], active: first } });
  return id as string;
}
const line = () => a.page.locator(".monaco-editor .view-line").first();

test("arguments that stand under a bracket are not the indentation of the file", async () => {
  const text = "plot(x, y, color='red',\n     width=2)\nplot(x, z, color='blue',\n     width=2)\n";
  const c = "int f(int a,\n       int b);\nint g(int a,\n       int b);\n";
  await a.go("/w/" + (await space("Bracket", { "plot.py": text })));
  await shown(a.page, a.page.getByRole("button", { name: "4 spaces" }));
  await a.go("/w/" + (await space("Bracket in C", { "f.c": c })));
  await shown(a.page, a.page.getByRole("button", { name: "4 spaces" }));
});

test("a quick hand drags the edge between the two sides, not the file that lies under it after the first step", async () => {
  const id = await space("Edge", Object.fromEntries(Array.from({ length: 30 }, (_, i) => [`file${i + 10}.txt`, ""])));
  await d.api("PATCH", "/workspaces/" + id, {
    view: "both",
    sources: [{ id: "s", kind: "site", title: "Page", url: "https://example.invalid/" }],
  });
  await a.go("/w/" + id);
  const edge = a.page.getByRole("separator", { name: "Resize the two sides" });
  if (!(await a.page.getByRole("treeitem").count())) await a.page.keyboard.press("Control+b");
  await a.page.getByRole("treeitem").nth(12).waitFor();
  const x = (await edge.boundingBox())!.x + 5;
  await a.page.mouse.move(x, 420);
  await a.page.mouse.down();
  for (let i = 1; i <= 8; i++) await a.page.mouse.move(x - 30 * i, 420);
  await a.page.mouse.up();
  assert.ok(Math.abs((await edge.boundingBox())!.x + 5 - (x - 240)) < 3, "it is where the hand has let go");
});

test("the page of one's own server follows when the server is started again", async () => {
  const free = (p: number): Promise<number> =>
    new Promise((done) => {
      const probe = createServer().once("error", () => done(free(p + 1)));
      probe.listen(p, "127.0.0.1", () => probe.close(() => done(p)));
    });
  const port = await free(8420);
  const text = (says: string) =>
    `import http from "node:http";\nhttp.createServer((_, r) => r.setHeader("Content-Type", "text/html").end("<h1>${says}</h1>")).listen(${port}, "127.0.0.1");\n`;
  const id = await space("A page of mine", { "server.mjs": text("First") });
  const inside = a.page.frameLocator("iframe").locator("h1");
  await a.go("/w/" + id);
  // What listens already when the desk first looks is no news.
  await a.page.waitForTimeout(1500);
  await line().click();
  await a.page.keyboard.press("Control+Enter");
  await a.page.getByRole("button", { name: "Open it beside the code" }).click();
  await inside.filter({ hasText: "First" }).waitFor();
  await d.api("POST", `/workspaces/${id}/files`, { do: "write", path: "", files: { "server.mjs": text("Second") } });
  await a.page.locator(".monaco-editor .view-line", { hasText: "Second" }).waitFor();
  await line().click();
  await a.page.keyboard.press("Control+Enter");
  await inside.filter({ hasText: "Second" }).waitFor();
});

test("a page that a click in the bar has opened has the keyboard: Enter goes on, the arrows walk the map", async () => {
  const id = await space("Tonight", { "a.txt": "" });
  await a.go("/w/" + id);
  await shown(a.page, line());
  await a.page.getByRole("button", { name: "ocsr, go to the desk" }).click();
  await shown(a.page, a.page.getByRole("button", { name: "Continue" }));
  // Without the courses, as on GitHub, there is no map to walk.
  if ((await d.api("GET", "/atlas")).data.paths?.length) {
    await a.page.getByRole("button", { name: "Map", exact: true }).click();
    await a.page.waitForFunction(() => document.activeElement?.closest(".map"));
  }
  await a.page.getByRole("button", { name: "ocsr, go to the desk" }).click();
  await shown(a.page, a.page.getByRole("button", { name: "Continue" }));
  await a.page.keyboard.press("Enter");
  await a.page.waitForURL("**/#/w/" + id);
});

test("back from the map, a workspace runs its programs, and shows what the last one said", async () => {
  const id = await space("Evening", { "a.sh": "echo hello $1\n" });
  const other = await space("Other", { "b.sh": "echo other\n" });
  const says = a.page.locator(".out .row b");
  const run = async () => {
    await line().click();
    await a.page.keyboard.press("Control+Enter");
    await shown(a.page, says.filter({ hasText: "Finished" }));
  };
  await a.go("/w/" + id);
  await run();
  for (const place of ["/map", "/", "/w/" + other]) {
    await a.go(place);
    if (place.startsWith("/w/")) await shown(a.page, line());
    await a.go("/w/" + id);
    await shown(a.page, says.filter({ hasText: "Finished" }));
    await a.page.locator(".monaco-editor .view-line", { hasText: "hello" }).waitFor();
    await run();
  }
  await line().click({ button: "right" });
  const offers = a.page.getByText("Find in your lessons");
  await shown(a.page, offers.first());
  assert.equal(await offers.count(), 1, "the menu offers a thing once, however many workspaces were open");
  await a.page.keyboard.press("Escape");
  assert.deepEqual(a.errors, []);
});

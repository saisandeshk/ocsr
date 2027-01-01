// The numbers beside the code, the panel under it, and what they do when a line changes or the program is counted again.
import assert from "node:assert/strict";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { delimiter, join } from "node:path";
import { after, before, test } from "node:test";
import { type Desk, openApp, startDesk } from "./lib/desk.ts";

const cache = process.env.OCSR_TEST_CACHE || join(homedir(), ".cache/ocsr-work/cache");
const skip =
  ![...(process.env.PATH ?? "").split(delimiter), join(cache, "tools/libs/usr/bin")].some((p) =>
    existsSync(join(p, "valgrind")),
  ) && "valgrind is not here";
const source = (j: string, k: string) => `#include <stdio.h>
enum { N = 160 };
double a[N][N], b[N][N], c[N][N];

static void product(void) {
  for (int i = 0; i < N; i++)
    for (int ${j} = 0; ${j} < N; ${j}++)
      for (int ${k} = 0; ${k} < N; ${k}++)
        c[i][j] += a[i][k] * b[k][j];
}

int main(void) {
  product();
  printf("%.0f\\n", c[1][1]);
}
`;
let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
let ws = "";
const at = (p: string) => join(d.home, "workspaces", ws, p);
before(async () => {
  d = await startDesk();
  ws = (await d.api("POST", "/workspaces", { name: "Costs" })).data.id;
  writeFileSync(at("m.c"), source("j", "k"));
  writeFileSync(at("p.py"), "total = 0\nfor i in range(1000):\n    total += i\nprint(total)\n");
  await d.api("PATCH", "/workspaces/" + ws, {
    view: "code",
    ide: { tabs: ["m.c", "p.py"], active: "m.c", run: { "m.c": { options: { opt: "-O1" } } } },
  });
  await d.api("PATCH", "/prefs", { cost: { cache: "book", metric: "near" } });
  a = await openApp(d);
  await a.go("#/w/" + ws);
  await a.page.locator(".view-lines", { hasText: "product" }).waitFor();
});
after(async () => {
  await a.browser.close();
  await d.stop();
});
const row = (line: number) => a.page.locator(`.cost-row[data-line="${line}"]`);
const panel = () => a.page.locator(".cost");

test("a program is counted, and every line that cost something has its number", { skip }, async () => {
  await a.page.locator(".view-lines").click();
  await a.page.keyboard.press("Control+Alt+Enter");
  await row(9).waitFor();
  assert.match(await row(9).locator("b").innerText(), /^4\.\d\d M$/, "every step to the next row is a miss");
  assert.equal(await row(9).getAttribute("data-heat"), "4");
  assert.equal(await row(3).count(), 0);
  await row(9).click();
  await panel().getByText("goes from row to row").waitFor();
  assert.equal(await panel().locator(".line code", { hasText: "b[k][j]" }).count(), 1);
  await panel().getByRole("button", { name: "product" }).waitFor();
  await panel().getByText("in main").waitFor();
});

test("the pointer on a number tells the same, and the number stays beside its line", { skip }, async () => {
  await row(9).hover();
  await a.page.locator(".cost-card", { hasText: "every time around" }).waitFor();
  const [number, line] = [
    (await row(9).boundingBox())!,
    (await a.page.locator(".view-line", { hasText: "c[i][j] +=" }).boundingBox())!,
  ];
  assert.ok(Math.abs(number.y + number.height / 2 - (line.y + line.height / 2)) < 3, JSON.stringify([number, line]));
  await a.page.mouse.move(400, 300);
  await a.page.locator(".cost-card").waitFor({ state: "detached" });
});

test("what is written above moves the numbers along; a line that changes loses its own", { skip }, async () => {
  await a.page.keyboard.press("Control+Home");
  await a.page.keyboard.type("// a line more\n");
  await row(10).waitFor();
  assert.equal(await row(10).evaluate((e) => e.classList.contains("stale")), false);
  await a.page.locator(".view-line", { hasText: "c[i][j] +=" }).click();
  await a.page.keyboard.press("End");
  await a.page.keyboard.type(" // changed");
  await a.page.locator(".cost-row.stale[data-line='10']").waitFor();
  for (let n = 0; n < 5 && (await a.page.locator(".cost-row.stale").count()); n++)
    await a.page.keyboard.press("Control+z");
  assert.equal(await a.page.locator(".cost-row.stale").count(), 0, "and has it again when it is as it was");
});

test("counted again, it says what has become of it", { skip }, async () => {
  // What was typed and taken back is on the disk, before another program writes there.
  const typed = "// a line more\n" + source("j", "k");
  for (const end = Date.now() + 5000; readFileSync(at("m.c"), "utf8") !== typed; await a.page.waitForTimeout(20))
    assert.ok(Date.now() < end, readFileSync(at("m.c"), "utf8"));
  await a.page.waitForTimeout(100);
  writeFileSync(at("m.c"), "// a line more\n" + source("k", "j"));
  await a.page.locator(".view-line", { hasText: "for (int k" }).first().waitFor();
  await a.page.waitForTimeout(400);
  await panel().getByRole("button", { name: "Count again" }).click();
  await panel()
    .getByText(/^−8\d%\s+against the last time/)
    .waitFor();
  await row(10).locator("i[data-better=true]").waitFor();
  await panel().getByText("goes along a row").waitFor();
  // By another measure it is another picture, without counting again.
  await panel().getByRole("button", { name: "Instructions" }).click();
  await a.page.waitForFunction(() => /M$/.test(document.querySelector(".cost-row[data-line='10'] b")!.textContent!));
});

test("Python: how often and how long", async () => {
  await a.page.getByRole("tab", { name: "p.py" }).click();
  await a.page.locator(".view-lines", { hasText: "range" }).waitFor();
  await a.page.locator(".view-lines").click();
  await a.page.keyboard.press("Control+Alt+Enter");
  await panel().getByRole("button", { name: "Times", exact: true }).click();
  await a.page.waitForFunction(() => document.querySelector(".cost-row[data-line='3'] b")?.textContent === "1,000");
  await row(3).click();
  await panel()
    .getByText(/Ran 1,000 times and took/)
    .waitFor();
  assert.deepEqual(a.errors, []);
});

test("the next workspace knows nothing of it", async () => {
  const { id } = (await d.api("POST", "/workspaces", { name: "Another" })).data;
  writeFileSync(join(d.home, "workspaces", id, "b.py"), "print(1)\n");
  await d.api("PATCH", "/workspaces/" + id, { view: "code", ide: { tabs: ["b.py"], active: "b.py" } });
  await a.page.evaluate((id) => void (location.hash = "#/w/" + id), id);
  await a.page.locator(".view-lines", { hasText: "print(1)" }).waitFor();
  await a.page.waitForTimeout(500);
  assert.equal(await a.page.locator(".toast", { hasText: "no longer exists" }).count(), 0);
  assert.equal(await a.page.locator(".cost-row").count(), 0);
  assert.deepEqual(a.errors, []);
});

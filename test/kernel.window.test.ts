// The panel "Kernel" in a browser: from a call to its line and back, less of it, typing to a program that waits, and a
// connection that breaks while one runs.
import assert from "node:assert/strict";
import { copyFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, describe, test } from "node:test";
import { type Desk, openApp, startDesk } from "./lib/desk.ts";
import { skip } from "./lib/kernel.ts";

describe("the panel", { skip }, () => {
  let d: Desk;
  let a: Awaited<ReturnType<typeof openApp>>;
  before(async () => {
    d = await startDesk();
    const ws = (await d.api("POST", "/workspaces", { name: "Kernel" })).data.id;
    const at = (p: string) => join(d.home, "workspaces", ws, p);
    for (const f of ["pipeline.c", "forever.c"]) copyFileSync(join(import.meta.dirname, "kernel", f), at(f));
    writeFileSync(
      at("ask.c"),
      '#include <stdio.h>\nint main(void) {\n  char b[20];\n  fgets(b, 20, stdin);\n  printf("<%s>", b);\n}\n',
    );
    await d.api("PATCH", "/workspaces/" + ws, {
      view: "code",
      ide: { tabs: ["pipeline.c", "ask.c", "forever.c"], active: "pipeline.c" },
      sizes: { panel: 0.6 },
    });
    a = await openApp(d);
    // What a tunnel does that breaks: the connection of the panel is gone.
    await a.page.addInitScript(() => {
      const all: WebSocket[] = [];
      const Real = WebSocket;
      (window as any).WebSocket = class extends Real {
        constructor(url: string, protocols?: string[]) {
          super(url, protocols);
          if (url.includes("/ws/all")) all.push(this);
        }
      };
      (window as any).cut = () => all.splice(0).forEach((s) => s.close());
    });
    await a.page.reload();
    await a.page.waitForSelector("header");
    await a.go("#/w/" + ws);
    await a.page.locator(".view-lines", { hasText: "execlp" }).waitFor();
  });
  after(async () => {
    await a?.browser.close();
    await d?.stop();
  });
  const panel = () => a.page.locator(".kernel");
  const row = (text: string | RegExp) => panel().locator(".row", { hasText: text }).first();
  const says = (text: string | RegExp) => panel().locator(".whole", { hasText: text }).waitFor();
  const watch = async (tab?: string) => {
    if (tab) await a.page.getByRole("tab", { name: tab }).click();
    await a.page.locator(".view-lines").click();
    await a.page.keyboard.press("Alt+Shift+Enter");
  };
  const line = () => a.page.locator(".kernel-at").first();

  test("a key shows what the program asks, and a call shows its line", async () => {
    await watch();
    await says(/^\s*3 processes, \d+ calls, 1 failed/);
    // Only what is in view is drawn. Of a program that took long, the end is.
    await panel()
      .locator(".calls")
      .evaluate((e) => (e.scrollTop = 0));
    await row("Made a pipe: reads from 4, writes to 5").click();
    await line().waitFor();
    await panel().locator("aside", { hasText: "pipefd" }).waitFor();
    assert.match(await panel().locator("aside").innerText(), /pipeline\.c:10/);
    // Further with the keys, and the details along with them.
    await a.page.keyboard.press("ArrowDown");
    await panel().locator("aside", { hasText: "Started child 1" }).waitFor();
    await a.page.keyboard.press("Escape");
    await panel().locator("aside").waitFor({ state: "detached" });
    await line().waitFor({ state: "detached" });
  });

  test("a line has a number, and a click on it shows its calls", async () => {
    await panel()
      .locator(".calls")
      .evaluate((e) => (e.scrollTop = e.scrollHeight));
    await row("Ended with 0. Still open").waitFor();
    await a.page.locator(".view-line", { hasText: "dup2(" }).first().locator(".kernel-count").click();
    await panel().locator(".row[aria-selected=true]", { hasText: "Made 1 the same as 5" }).waitFor();
    // In the list it is in sight, wherever it was before.
    const [r, box] = [
      (await panel().locator(".row[aria-selected=true]").boundingBox())!,
      (await panel().locator(".calls").boundingBox())!,
    ];
    assert.ok(r.y >= box.y - 1 && r.y + r.height <= box.y + box.height + 1, JSON.stringify([r, box]));
    await a.page.keyboard.press("Escape");
  });

  test("less of it: by kind, by process and by a word, and what was put away", async () => {
    await panel().getByRole("button", { name: "Failures" }).click();
    await row("There is no /no/such").waitFor();
    assert.equal(await panel().locator(".row").count(), 1);
    await panel().getByRole("button", { name: "All", exact: true }).click();
    await panel().getByRole("button", { name: "All processes" }).click();
    await a.page.getByRole("menuitemradio", { name: /^wc/ }).click();
    await row(/Read \d+ bytes from the pipe/).waitFor();
    assert.equal(await row("Made a pipe").count(), 0);
    await panel().getByLabel("Find a call").fill("zebra");
    await panel().getByText("Nothing in this run contains").waitFor();
    await panel().getByRole("button", { name: "Show all calls" }).click();
    // The keys go to the top, and open what is folded there.
    await panel().locator(".calls").focus();
    for (const k of ["Home", "ArrowDown", "Enter"]) await a.page.keyboard.press(k);
    await panel().locator(".row.faint").nth(5).waitFor();
    assert.ok(
      (await panel()
        .locator(".calls")
        .evaluate((e) => e.scrollTop)) < 30,
      "the list stays where it is",
    );
    await panel().getByLabel("Find a call").fill("ld.so.cache");
    await row("Opened /etc/ld.so.cache for reading").waitFor();
    await a.page.keyboard.press("Escape");
  });

  test("a changed file has no numbers that would stand at the wrong lines", async () => {
    await a.page.locator(".kernel-count").first().waitFor();
    await a.page.locator(".view-lines").click();
    await a.page.keyboard.press("Control+Home");
    await a.page.keyboard.type("// new\n");
    await a.page.locator(".kernel-count").first().waitFor({ state: "detached" });
  });

  test("a program that waits is answered below its calls, and then the hands are back in the text", async () => {
    await watch("ask.c");
    await says("now waiting for the keyboard");
    await panel().getByLabel("It waits for the keyboard").waitFor();
    await a.page.waitForFunction(() => document.activeElement?.id === "kernel-line");
    await a.page.keyboard.type("yes\n");
    await row("Read 4 bytes from the keyboard: yes").waitFor();
    await panel().locator("form").waitFor({ state: "detached" });
    await a.page.waitForFunction(() => !!document.activeElement?.closest(".monaco-editor"));
  });

  test("a lesson about processes offers it on its programs", async (t) => {
    if (!(await d.api("GET", "/content")).data.sources.every((x: any) => x.here)) return t.skip("no lessons here");
    const lesson = { id: "l", kind: "lesson", ref: "computer-systems/creating-processes-with-fork", title: "fork" };
    const { id } = (await d.api("POST", "/workspaces", { name: "Lesson", sources: [lesson] })).data;
    await a.go("/w/" + id);
    const cell = a.page.locator(".code", { hasText: "fork()" }).filter({ has: a.page.getByRole("button", { name: "Run" }) }).first(); // prettier-ignore
    await cell.hover();
    await cell.getByRole("button", { name: "Watch what it asks of the kernel" }).click();
    await row(/^(child \d+|\S+)?\s*Started child 1, process \d+/)
      .first()
      .waitFor();
    const all = (await d.api("GET", "/workspaces")).data;
    await a.go("/w/" + all.find((w: any) => w.name === "Kernel").id);
  });

  test("a broken connection comes back while the program goes on, and Stop ends it", async () => {
    const calls = async () =>
      Number(/([\d,]+) calls/.exec(await panel().locator(".whole").innerText())?.[1].replaceAll(",", "") ?? 0);
    const more = async (n: number) => {
      for (let i = 0; i < 100 && (await calls()) <= n; i++) await a.page.waitForTimeout(100);
      return calls();
    };
    await watch("forever.c");
    await row(/Read .* from \/dev\/zero in/).waitFor();
    const before = await more(300);
    await a.page.evaluate(() => (window as any).cut());
    assert.ok((await more(before + 1000)) > before + 1000, "it goes on counting");
    assert.equal(await row(/Read .* from \/dev\/zero in/).count(), 1);
    await a.page.keyboard.press("Shift+F5");
    await says("ended by SIGTERM");
    assert.deepEqual(a.errors, []);
  });
});

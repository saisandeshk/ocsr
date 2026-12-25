import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { openApp, patience, shown, startDesk, type Desk } from "./lib/desk.ts";

// Git in the window: what changed, committing, and every way back, by keyboard where one would use it.
let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
const own = mkdtempSync(join(tmpdir(), "ocsr-git-"));
const settings = join(own, "gitconfig");
const env = { GIT_CONFIG_GLOBAL: settings, GIT_CONFIG_NOSYSTEM: "1" };
before(async () => {
  writeFileSync(settings, "[user]\n\tname = Tester\n\temail = tester@example.com\n");
  d = await startDesk({ env });
  a = await openApp(d);
  a.page.setDefaultTimeout(8000 * patience);
});
after(async () => {
  await a.browser.close();
  await d.stop();
  rmSync(own, { recursive: true, force: true });
});
async function space(name: string, files: Record<string, string>, active: string) {
  const { id } = (await d.api("POST", "/workspaces", { name })).data;
  await d.api("POST", `/workspaces/${id}/files`, { do: "write", path: "", files });
  await d.api("PATCH", "/workspaces/" + id, { view: "code", ide: { tabs: [active], active } });
  await a.go("/w/" + id);
  await a.page.waitForFunction((n) => document.title === n, name);
  await a.page.waitForSelector(".view-line");
  const dir = join(d.home, "workspaces", id);
  return {
    id,
    dir,
    git: (...w: string[]) => execFileSync("git", w, { cwd: dir, env: { ...process.env, ...env }, encoding: "utf8" }),
  };
}
const row = (name: string) => a.page.locator(".changes [role=treeitem]", { hasText: name });
const press = (k: string) => a.page.keyboard.press(k);

test("from a plain folder to the first commit, back again, and on", async () => {
  const w = await space("Begin", { "a.c": "int main(void)\n{\n}\n", "b.c": "int b;\n" }, "a.c");
  await press("Control+Shift+G");
  await a.page.getByRole("button", { name: "Keep it in git" }).click();
  await shown(a.page, row("b.c"));
  await a.page.waitForFunction(() => document.activeElement?.ariaLabel === "Message of the commit");
  await a.page.keyboard.type("Begin");
  await press("Control+Enter");
  await shown(a.page, a.page.locator(".commit", { hasText: "Begin" }));
  assert.equal(w.git("status", "--porcelain"), "");
  assert.equal(w.git("log", "--format=%s"), "Begin\n");
  await a.page.getByRole("button", { name: "Take it back" }).click();
  await shown(a.page, row("a.c"));
  assert.equal(await a.page.getByLabel("Message of the commit").inputValue(), "Begin", "and so does what was written");

  // One file only, chosen by keyboard.
  await row("b.c").focus();
  await a.page.locator(".changes [role=tree]").focus();
  await press("Home");
  await press("ArrowDown");
  await press("Space");
  await shown(a.page, a.page.getByRole("button", { name: "Commit 1 file" }));
  await a.page.getByLabel("Message of the commit").focus();
  await press("Control+Enter");
  await shown(a.page, a.page.locator(".commit"));
  assert.equal(w.git("show", "--name-only", "--format=", "HEAD"), "a.c\n");
  assert.equal(w.git("status", "--porcelain"), "?? b.c\n");
});

test("a file goes back to the last commit, and what was given up comes back", async () => {
  const w = await space("Return", { "a.c": "int good;\n" }, "a.c");
  w.git("init", "-q", "-b", "main");
  w.git("add", ".");
  w.git("commit", "-qm", "One");
  await a.page.locator(".view-line").first().click();
  await press("Control+Home");
  await a.page.keyboard.type("// typed a moment ago");
  await press("Control+Shift+G");
  await shown(a.page, row("a.c"));
  await row("a.c").click();
  await shown(a.page, a.page.getByRole("tab", { name: "a.c: changes" }));
  await a.page.locator(".changes [role=tree]").focus();
  await press("Delete");
  await shown(a.page, a.page.getByText("Nothing changed since the last commit."));
  assert.equal(readFileSync(join(w.dir, "a.c"), "utf8"), "int good;\n");
  await a.page.getByRole("button", { name: "Undo" }).click();
  await shown(a.page, row("a.c"));
  assert.match(readFileSync(join(w.dir, "a.c"), "utf8"), /^\/\/ typed a moment ago/);
});

test("the branch in the status bar leads to the others, and to a new one", async () => {
  const w = await space("Branches", { "a.c": "int a;\n" }, "a.c");
  w.git("init", "-q", "-b", "main");
  w.git("add", ".");
  w.git("commit", "-qm", "One");
  const branch = a.page.locator("footer .branch");
  await shown(a.page, branch.filter({ hasText: "main" }));
  await branch.click();
  await shown(a.page, a.page.locator("#found", { hasText: "You are on it" }));
  await a.page.keyboard.type("try two");
  await shown(a.page, a.page.locator("#found [aria-selected=true]", { hasText: "Make the branch try-two" }));
  await press("Enter");
  await shown(a.page, branch.filter({ hasText: "try-two" }));
  assert.equal(w.git("branch", "--show-current"), "try-two\n");
});

test("the two versions of a conflict are settled where they stand, and then committed", async () => {
  const w = await space("Merge", { "a.c": "int first;\nint old;\nint last;\n" }, "a.c");
  const all = (m: string) => w.git("commit", "-qam", m);
  w.git("init", "-q", "-b", "main");
  w.git("add", ".");
  w.git("commit", "-qm", "One");
  w.git("switch", "-qc", "other");
  writeFileSync(join(w.dir, "a.c"), "int first;\nint theirs;\nint last;\n");
  all("Theirs");
  w.git("switch", "-q", "main");
  writeFileSync(join(w.dir, "a.c"), "int first;\nint mine;\nint last;\n");
  all("Mine");
  assert.throws(() => w.git("merge", "other"));
  await shown(a.page, a.page.locator(".monaco-editor .conflict.second").first());
  await press("Control+Shift+G");
  await shown(a.page, a.page.getByText("In the middle of a merge."));
  await press("Control+Enter");
  await shown(a.page, a.page.getByText("Both versions are still in a.c."));
  await a.page.locator(".codelens-decoration a", { hasText: "Keep both" }).click();
  await a.page.getByRole("button", { name: "Stage it" }).click();
  await shown(a.page, a.page.getByRole("button", { name: "Commit 1 file" }));
  assert.equal(await a.page.getByLabel("Message of the commit").inputValue(), "Merge branch 'other'");
  await a.page.getByLabel("Message of the commit").focus();
  await press("Control+Enter");
  await shown(a.page, a.page.locator(".commit", { hasText: "Merge branch 'other'" }));
  assert.equal(w.git("show", "HEAD:a.c"), "int first;\nint mine;\nint theirs;\nint last;\n");
  assert.equal(w.git("status", "--porcelain"), "");
});

test("nothing went wrong in the window", () =>
  assert.deepEqual(
    a.errors.filter((e) => !/status of 409|Both versions are still/.test(e)),
    [],
  ));

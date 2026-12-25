// A course's page beside the code: a click on its handout puts it into the workspace, also where one has to sign in; what the
// browser saves by itself is offered; and an archive among the files opens there.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { pathToFileURL } from "node:url";
import { type Desk, patience, startDesk } from "./lib/desk.ts";
import { type Helped, openHelped, website } from "./lib/helper.ts";
import { scratch } from "./lib/scratch.ts";

const dir = scratch("ocsr-take-window");
/** A handout as a course makes it. */
const handout = (name: string) => {
  mkdirSync(join(dir, name), { recursive: true });
  writeFileSync(join(dir, name, "README"), `The ${name}.\n`);
  writeFileSync(join(dir, name, "bits.c"), "int main(void) { return 0; }\n");
  return execFileSync("tar", ["-cz", "-C", dir, name]);
};
/** One page that says "For members". */
const paper = (() => {
  const text = "BT /F1 24 Tf 72 700 Td (For members) Tj ET";
  const parts = [
    "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
    `<< /Length ${text.length} >>\nstream\n${text}\nendstream`,
    "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
  ];
  let out = "%PDF-1.4\n";
  const at = parts.map(
    (p, i) => ((out += `${i + 1} 0 obj\n${p}\nendobj\n`), out.length - `${i + 1} 0 obj\n${p}\nendobj\n`.length),
  );
  const table = out.length;
  out += `xref\n0 6\n0000000000 65535 f \n${at.map((n) => String(n).padStart(10, "0") + " 00000 n \n").join("")}`;
  return out + `trailer << /Size 6 /Root 1 0 R >>\nstartxref\n${table}\n%%EOF\n`;
})();
let d: Desk;
let h: Helped;
let t: Awaited<ReturnType<typeof website>>;
let ws = "";
let asked: string[] = [];
before(async () => {
  const load = "--import " + pathToFileURL(join(import.meta.dirname, "lib/names.mjs"));
  d = await startDesk({ env: { NODE_OPTIONS: load, OCSR_ALLOW_PRIVATE: "1" } });
  t = await website((q, r) => {
    const { pathname } = new URL(q.url!, "http://x");
    asked.push(pathname);
    const file = (body: Buffer | string, type = "application/x-tar", more = {}) =>
      r.writeHead(200, { "Content-Type": type, ...more }).end(body);
    if (pathname === "/")
      return file(
        `<!doctype html><title>Labs</title><h1>Labs</h1><a id="lab" href="/data-lab.tar.gz?v=3">Data lab</a> <a id="closed" href="/closed-lab.tgz">Members</a> <a id="named" download="points.txt" href="/export?id=7">Points</a> <a id="odd" href="/fetch/9">Something</a> <a id="code" href="/main.c">main.c</a> <a id="paper" href="/closed-paper.pdf">Paper</a>
<script>window.press = () => document.getElementById("lab").click()</script>`,
        "text/html",
        { "Set-Cookie": "member=yes; Path=/; HttpOnly; SameSite=Lax" },
      );
    if (pathname === "/data-lab.tar.gz") return file(handout("data-lab"));
    if (pathname === "/closed-lab.tgz")
      return /member=yes/.test(q.headers.cookie ?? "")
        ? file(handout("closed-lab"))
        : file("<h1>Who are you?</h1>", "text/html");
    if (pathname === "/closed-paper.pdf")
      return /member=yes/.test(q.headers.cookie ?? "") ? file(paper, "application/pdf") : r.writeHead(403).end();
    if (pathname === "/export") return file("1 2\n3 4\n", "text/plain");
    if (pathname === "/fetch/9")
      return file("a,b\n1,2\n", "text/csv", { "Content-Disposition": 'attachment; filename="table.csv"' });
    if (pathname === "/main.c") return file("int x;\n", "text/plain");
    r.writeHead(404).end();
  });
  ws = (
    await d.api("POST", "/workspaces", {
      name: "Labs",
      sources: [{ id: "s", kind: "site", title: "Labs", url: t.url + "/" }],
      active: "s",
    })
  ).data.id;
  h = await openHelped(d, { hash: "#/w/" + ws });
  await h.ready();
});
after(async () => {
  await h?.close();
  t.close();
  await d.stop();
});
const a = () => h.app();
const at = (p: string) => join(d.home, "workspaces", ws, p);
const said = (text: string | RegExp) =>
  a()
    .locator(".toast")
    .filter({ hasText: text })
    .waitFor({ timeout: 10_000 * patience });
const row = (name: string) => a().locator('[role="treeitem"]').filter({ hasText: name }).first();
const page = async () => await h.site("town.test");

test("a page cannot press its links itself, as long as nobody has touched it", async () => {
  await (await page()).evaluate("press()");
  await said(/went to your laptop/); // as in any browser; the desk only offers it
  assert.ok(!existsSync(at("data-lab")));
});

test("a click on a handout puts it into the workspace, and its README comes to the front", async () => {
  await (await page()).locator("#lab").click();
  await said("data-lab is in your workspace");
  assert.equal(readFileSync(at("data-lab/README"), "utf8"), "The data-lab.\n");
  await row("bits.c").waitFor();
  await a().locator(".view-lines", { hasText: "The data-lab." }).waitFor();
  assert.equal(
    await a().locator('.on input[aria-label="Address"]').inputValue(),
    t.url + "/",
    "the page stays where it is",
  );
  // Once more: it is there already.
  await (await page()).locator("#lab").click();
  await said("data-lab is in your workspace already");
  assert.ok(!existsSync(at("data-lab-2")));
});

test("where one has to sign in, the file comes with the reader's own sign-in", async () => {
  asked = [];
  await (await page()).locator("#closed").click();
  await said("closed-lab is in your workspace");
  assert.equal(readFileSync(at("closed-lab/README"), "utf8"), "The closed-lab.\n");
  assert.equal(asked.filter((x) => x === "/closed-lab.tgz").length, 2, "first by the machine, then by the browser");
});

test("a paper for members opens in the reader, and stays in the library", async () => {
  await (await page()).locator("#paper").click();
  await a().locator(".reader canvas").first().waitFor();
  await a().locator(".pane [role=tab][draggable]").first().click();
  const second = await h.until(async () => {
    const [, s] = (await d.api("GET", "/workspaces/" + ws)).data.sources;
    return s?.ref && s; // written down a moment later
  }, "the paper among what is open");
  assert.deepEqual([second.kind, second.url], ["pdf", t.url + "/closed-paper.pdf"]);
  // Known by its address from now on: nobody is asked again.
  asked = [];
  assert.equal((await d.api("POST", "/library/fetch", { url: second.url })).data.id, second.ref);
  assert.deepEqual(asked, []);
});

test("a link that is meant as a download goes the same way, under the name the page gives it", async () => {
  await (await page()).locator("#named").click();
  await said("points.txt is in your workspace");
  assert.equal(readFileSync(at("points.txt"), "utf8"), "1 2\n3 4\n");
});

test("what the browser has saved by itself can be had here too", async () => {
  await (await page()).locator("#odd").click();
  const toast = a().locator(".toast", { hasText: "table.csv went to your laptop" });
  await toast.waitFor();
  await toast.getByText("Put it into the workspace").click();
  await said("table.csv is in your workspace");
  assert.equal(readFileSync(at("table.csv"), "utf8"), "a,b\n1,2\n");
});

test("a page that is a file has a button for it", async () => {
  await (await page()).locator("#code").click();
  const button = a().getByRole("button", { name: "Get the file" });
  await button.waitFor();
  await button.click();
  await said("main.c is in your workspace");
  assert.equal(readFileSync(at("main.c"), "utf8"), "int x;\n");
  await a().locator('.on [aria-label="Back"]').click();
  await button.waitFor({ state: "detached" });
});

test("an archive among the files opens beside itself", async () => {
  mkdirSync(at("week2"));
  writeFileSync(at("week2/shell-lab.tar.gz"), handout("shell-lab"));
  await row("shell-lab.tar.gz").click({ button: "right" });
  await a().getByRole("menuitem", { name: "Unpack" }).click();
  await said("shell-lab is in your workspace");
  assert.ok(existsSync(at("week2/shell-lab/bits.c")));
});

test("the address of a file, given to the palette or to an empty desk, goes the same way", async () => {
  await a().locator("body").press("Control+k");
  await h.page.keyboard.type(t.url + "/data-lab.tar.gz");
  await a().locator("[role=option]", { hasText: "Into the workspace" }).waitFor();
  await h.page.keyboard.press("Escape");
  await a().evaluate(() => (location.hash = "#/"));
  const box = a()
    .getByPlaceholder(/paste a link/i)
    .last();
  await box.fill(t.url + "/data-lab.tar.gz");
  await a().locator("[role=option]", { hasText: "data-lab" }).waitFor();
  await box.press("Enter");
  await said("data-lab is in your workspace");
  const all = (await d.api("GET", "/workspaces")).data as { id: string; name: string }[];
  assert.equal(all[0].name, "data-lab");
  assert.ok(existsSync(join(d.home, "workspaces", all[0].id, "data-lab/bits.c")));
  // The machine is refused where the reader is not, and says so once.
  assert.deepEqual(
    h.errors.filter((e) => !/status of 403/.test(e)),
    [],
  );
});

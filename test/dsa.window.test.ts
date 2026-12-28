// A problem of the DSA sheet from its page to the last question, as somebody solves it: wrong at first, then right and slow, then right.
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import type { Doc } from "../shared/types.ts";
import { openApp, shown, startDesk, type Desk } from "./lib/desk.ts";

const REF = "trentorch/sheet-two-sum-first-pair";
const FOLDER = "practice/sheet-two-sum-first-pair/";
const WRONG = `def two_sum_first_pair(nums, target):
    last = {}
    for j, x in enumerate(nums):
        if target - x in last:
            return [last[target - x], j]
        last[x] = j
    return [-1, -1]
`;
const SLOW = `def two_sum_first_pair(nums, target):
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):
            if nums[i] + nums[j] == target:
                return [i, j]
    return [-1, -1]
`;
let d: Desk;
let a: Awaited<ReturnType<typeof openApp>>;
let doc: Doc | undefined;
let ws = "";
before(async () => {
  d = await startDesk();
  const r = await d.api("GET", "/doc/" + REF);
  if (r.status !== 200) return;
  doc = r.data;
  a = await openApp(d);
  ws = (await d.api("POST", "/workspaces", { name: "Pairs" })).data.id;
});
after(async () => {
  await a?.browser.close();
  await d.stop();
});
const write = (files: Record<string, string>) =>
  d.api("POST", `/workspaces/${ws}/files`, {
    do: "write",
    path: "",
    files: Object.fromEntries(Object.entries(files).map(([f, text]) => [FOLDER + f, text])),
    keep: false,
  });

test("wrong, then slow, then right: what the desk says each time, and what stays", async (t) => {
  if (!doc) return t.skip("the sheet is not on this machine");
  const { page } = a;
  const tests = page.locator(".tests");
  /** `has`: a word of the text by which one sees that the editor has it. */
  const check = async (text: string, has: string) => {
    await write({ "solution.py": text });
    await shown(page, page.locator(".monaco-editor .view-line", { hasText: has }).first());
    await page.locator(".monaco-editor .view-line").first().click();
    await page.keyboard.press("Alt+t");
  };
  await write({ ...Object.fromEntries(doc.files!.map((f) => [f.path, f.text])), "solution.py": WRONG });
  await d.api("PATCH", "/workspaces/" + ws, {
    sources: [{ id: "p", kind: "problem", ref: REF, title: doc.title }],
    active: "p",
    view: "both",
    ide: { tabs: [FOLDER + "solution.py"], active: FOLDER + "solution.py" },
  });
  await a.go("/w/" + ws);
  await shown(page, page.locator(".lesson .drawn svg").first());

  const waiting = async () => (await d.api("GET", "/review")).data.total as number;
  assert.equal(await waiting(), 0);

  // Wrong. The first thing said is the smallest input that shows it: drawn, kept, and watched.
  await page.locator(".monaco-editor .view-line").first().click();
  await page.keyboard.press("Alt+t");
  const first = tests.locator(".test").first();
  await shown(page, first.getByText("The smallest input that goes wrong"));
  await shown(page, first.locator(".drawn svg"));
  const call = (await first.locator(".call").textContent())!;
  assert.match(call, /^two_sum_first_pair\(\[-?\d+(, -?\d+){2,3}\], -?\d+\)$/, "three numbers or four are enough");
  await first.getByRole("button", { name: "Keep as a case" }).click();
  await shown(page, first.getByRole("button", { name: "Kept as a case" }));
  await first.getByRole("button", { name: "Watch it run" }).click();
  await shown(
    page,
    page
      .getByRole("tabpanel")
      .or(page.locator(".machine"))
      .getByText(/two_sum_first_pair/)
      .first(),
  );
  await page.getByRole("tab", { name: /^Tests/ }).click();

  // Right, and slow: it is measured, and the line is named.
  await check(SLOW, "len(nums)");
  const growth = tests.getByRole("region", { name: "How its time grows" });
  await growth.waitFor({ timeout: 20_000 });
  assert.match((await growth.textContent())!, /(?:Twice the input|it) takes [234]\.\d times as long/);
  assert.match((await growth.textContent())!, /if nums\[i\] \+ nums\[j\] == target:/);
  const at = growth.locator("figcaption .end");
  const last = await at.textContent();
  const box = (await growth.locator("svg").boundingBox())!;
  await page.mouse.move(box.x + 60, box.y + box.height / 2);
  assert.notEqual(await at.textContent(), last, "the pointer reads off another size");

  // Right. The input that was kept is a test like the others, and what is worth keeping comes back in the reviews.
  const solved = (await d.api("GET", `/doc/${REF}/solution`)).data.files.find(
    (f: any) => f.path === "solution.py",
  ).text;
  // On a machine that is too busy for a clean measurement nothing is said of the growth. Then it is measured again.
  const alike = growth.getByText(/grows in the same way|grows as that of the reference|The problem can be done in/);
  for (let i = 0; ; i++) {
    await check(solved + "\n".repeat(i), "best");
    await shown(page, tests.getByText(/^All \d+ pass$/));
    await shown(page, tests.getByText("Your case 1"));
    if (await alike.waitFor({ timeout: 15_000 }).then(() => true, () => false)) break; // prettier-ignore
    assert.ok(i < 3, "it says nothing of how its time grows");
  }
  await shown(page, page.getByRole("heading", { name: "Once it works" }));
  assert.ok(doc.questions.length >= 2);
  assert.equal(await waiting(), doc.questions.length);

  // The desk is opened again: it is all still there, and nothing is measured a second time.
  const text = await growth.textContent();
  await a.go("/w/" + ws);
  await growth.waitFor();
  assert.equal(await growth.textContent(), text);
  assert.deepEqual(a.errors, []);
});

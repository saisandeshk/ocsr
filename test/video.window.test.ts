// A lecture in the desk's own window, with the helper beside it: YouTube is played by a stand-in (test/lib/player.ts).
import assert from "node:assert/strict";
import { randomBytes } from "node:crypto";
import { rmSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { type Desk, startDesk } from "./lib/desk.ts";
import { type Helped, openHelped } from "./lib/helper.ts";
import { fakeYouTube } from "./lib/player.ts";

let d: Desk;
let h: Helped;
let ws = "";
// What is said in a video is kept from one run to the next, so each run has videos of its own.
const ids = [0, 1].map(() => "slow" + randomBytes(4).toString("hex").slice(1));
before(async () => {
  d = await startDesk();
  ws = (await d.api("POST", "/workspaces", { name: "Lectures" })).data.id;
  const sources = ids.map((id) => ({ id, kind: "video", url: "https://www.youtube.com/watch?v=" + id, title: id }));
  await d.api("PATCH", "/workspaces/" + ws, { sources, active: ids[0] });
  h = await openHelped(d);
  await fakeYouTube(h.context, {
    captions: [
      { at: 0, for: 200, text: "Welcome to the lecture." },
      { at: 200, for: 200, text: "Now the heap grows upwards." },
    ],
  });
  const facts = { title: "", chapters: [{ at: 0, title: "Hello" }, { at: 200, title: "The heap" }] }; // prettier-ignore
  await h.context.route("**/api/web/video?*", (r) => r.fulfill({ json: facts }));
  await h.page.goto(h.page.url().replace(/#.*/, "") + "#/w/" + ws);
  await h.page.reload();
  await h.ready();
});
after(async () => {
  await h?.close();
  await d.stop();
  const cache = process.env.OCSR_TEST_CACHE || join(homedir(), ".cache/ocsr-work/cache");
  for (const id of ids) rmSync(join(cache, "video", id + ".lines.json"), { force: true });
});
const seen = (selector: string) => h.app().locator(selector).filter({ visible: true });
const button = (name: string) => h.app().getByRole("button", { name }).filter({ visible: true }).first();
const chapter = () => seen("button").filter({ hasText: "The heap" }).last();

test("a chapter chosen before the first play begins there, and then the transcript comes", async () => {
  await chapter().click();
  await button("Pause").waitFor();
  await h.app().getByText("Now the heap grows upwards.").waitFor();
  assert.equal(await h.app().getByText("The player stopped").count(), 0);
  assert.match(await h.app().locator("body").innerText(), /3:2\d/);
});

test("a pause before there is a picture waits for it, and then it plays on when asked to", async () => {
  await h.app().getByRole("tab").nth(1).click();
  await button("Play").waitFor();
  await chapter().click();
  await button("Pause").click();
  await button("Play").waitFor();
  await new Promise((r) => setTimeout(r, 1800)); // by now the picture is there
  await button("Play").click();
  await button("Pause").waitFor();
  await seen("b")
    .filter({ hasText: /^3:2[1-4]$/ })
    .first()
    .waitFor();
  assert.equal(await h.app().getByText("The player stopped").count(), 0);
});

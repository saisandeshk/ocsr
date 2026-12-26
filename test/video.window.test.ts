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
let id = "";
before(async () => {
  d = await startDesk();
  // What is said in a video is kept from one run to the next, so each has a video of its own.
  id = "slow" + randomBytes(4).toString("hex").slice(1);
  const ws = (await d.api("POST", "/workspaces", { name: "Lectures" })).data.id;
  await d.api("PATCH", "/workspaces/" + ws, {
    sources: [{ id: "v", kind: "video", url: "https://www.youtube.com/watch?v=" + id, title: "A lecture" }],
    active: "v",
  });
  h = await openHelped(d);
  await fakeYouTube(h.context, {
    captions: [
      { at: 0, for: 200, text: "Welcome to the lecture." },
      { at: 200, for: 200, text: "Now the heap grows upwards." },
    ],
  });
  const facts = { title: "A lecture", chapters: [{ at: 0, title: "Hello" }, { at: 200, title: "The heap" }] }; // prettier-ignore
  await h.context.route("**/api/web/video?*", (r) => r.fulfill({ json: facts }));
  await h.page.goto(h.page.url().replace(/#.*/, "") + "#/w/" + ws);
  await h.page.reload();
  await h.ready();
});
after(async () => {
  await h?.close();
  await d.stop();
  const cache = process.env.OCSR_TEST_CACHE || join(homedir(), ".cache/ocsr-work/cache");
  rmSync(join(cache, "video", id + ".lines.json"), { force: true });
});

test("a chapter chosen before the first play begins there, and then the transcript comes", async () => {
  const app = h.app();
  await app.getByText("The heap", { exact: true }).last().click();
  await app
    .getByRole("button", { name: /^Pause/ })
    .first()
    .waitFor();
  await app.getByText("Now the heap grows upwards.").waitFor();
  assert.equal(await app.getByText("The player stopped").count(), 0);
  assert.match(await app.locator("body").innerText(), /3:2\d/);
});

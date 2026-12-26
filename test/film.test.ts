// A lecture that plays only on YouTube's own page: the helper shows the player of that page and nothing else, says how it is getting
// on, and reads what is said from the list beside it. The page is one of ours that has the same parts.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { chromium, type Browser, type Page } from "playwright-core";
import { findBrowser, patience, root } from "./lib/desk.ts";

const html = `<!doctype html><title>A lecture - YouTube</title>
<ytd-masthead>Search</ytd-masthead>
<div id="movie_player" style="width: 300px; height: 200px"><video playsinline></video></div>
<ytd-video-description-transcript-section-renderer><button>Show transcript</button></ytd-video-description-transcript-section-renderer>
<script>
  // It begins by itself, as YouTube does.
  const c = document.createElement("canvas"), v = document.querySelector("video");
  setInterval(() => c.getContext("2d").fillRect(Math.random() * 100, 0, 9, 9), 30);
  v.srcObject = c.captureStream(30);
  addEventListener("load", () => setTimeout(() => v.play(), 200));
  document.querySelector("button").onclick = () => setTimeout(() => {
    for (const [t, s] of [["0:00", "OK, so"], ["0:07", "last  lecture"], ["1:00:02", ""], ["1:00:03", "the end"]]) {
      const r = document.createElement("transcript-segment-view-model");
      r.innerHTML = '<div class="ytwTranscriptSegmentViewModelTimestamp">' + t + '</div><div class="ytwTranscriptSegmentViewModelTimestampA11yLabel">a time</div><span role="text">' + s + "</span>";
      document.body.append(r);
    }
  }, 50);
</script>`;
let b: Browser;
let p: Page;
const said = (what: string) => p.evaluate((w) => (window as any).said.filter((m: any) => m.say === w), what);
const until = async <T>(f: () => Promise<T | undefined | false>) => {
  for (let i = 0; ; i++) {
    const x = await f();
    if (x) return x;
    assert.ok(i < 200 * patience, "it comes");
    await p.waitForTimeout(30);
  }
};
const ask = (o: object) => p.evaluate((m) => (window as any).hear(m), { ask: "film", ...o });
before(async () => {
  b = await chromium.launch({
    executablePath: findBrowser(),
    headless: false,
    args: ["--headless=new", "--no-sandbox", "--autoplay-policy=no-user-gesture-required"],
  });
  p = await b.newPage({ viewport: { width: 706, height: 398 } });
  await p.route("https://www.youtube.com/**", (r) => r.fulfill({ contentType: "text/html", body: html }));
  const site = readFileSync(join(root, "helper/site.js"), "utf8");
  await p.addInitScript(`(() => {
    const said = (window.said = []), ears = [];
    window.hear = (m) => ears.forEach((f) => f(m));
    const chrome = { runtime: { app: true, connect: () => ({ postMessage: (m) => said.push(m), onMessage: { addListener: (f) => ears.push(f) } }), sendMessage: async () => ({}) } };
    ${site}
  })()`);
  await p.goto("https://www.youtube.com/watch?v=abcdefghijk");
});
after(() => b.close());

test("only the player is seen, and it waits until somebody wants it to play", async () => {
  await ask({});
  const first = await until(async () => (await said("film")).find((m: any) => m.at > 0));
  assert.equal(first.phase, "idle", "it has begun, and stands still");
  assert.equal(first.item, "abcdefghijk");
  await p.waitForFunction(() => document.querySelector("video")!.paused);
  assert.ok(
    (await said("film")).every((m: any) => m.phase === "idle"),
    "that it had to begin is nobody's concern",
  );
  const seen = await p.evaluate(() => {
    const v = document.querySelector("video")!;
    const look = (q: string) => getComputedStyle(document.querySelector(q)!).visibility;
    return {
      paused: v.paused,
      muted: v.muted,
      head: look("ytd-masthead"),
      film: look("video"),
      box: v.getBoundingClientRect().toJSON(),
    };
  });
  assert.deepEqual([seen.paused, seen.muted, seen.head, seen.film], [true, false, "hidden", "visible"]);
  assert.deepEqual([seen.box.x, seen.box.y, seen.box.width, seen.box.height], [0, 0, 706, 398]);
});
test("it plays, stops and says so", async () => {
  await ask({ do: "play" });
  const on = await until(async () => (await said("film")).findLast((m: any) => m.phase === "playing"));
  assert.ok(on.at > 0);
  await ask({ do: "pause" });
  assert.equal(
    (await until(async () => (await said("film")).at(-1)?.phase === "paused" && (await said("film")).at(-1))).phase,
    "paused",
  );
});
test("what is said comes from the list, with its times", async () => {
  await ask({ do: "words" });
  const [m] = await until(async () => (await said("captions")).length > 0 && (await said("captions")));
  assert.equal(m.video, "abcdefghijk");
  assert.deepEqual(m.lines, [
    { at: 0, text: "OK, so", for: 7 },
    { at: 7, text: "last lecture", for: 3596 },
    { at: 3603, text: "the end", for: 5 },
  ]);
});
test("when the player gives up, that is told once", async () => {
  await p.evaluate(() => {
    const e = document.createElement("div");
    e.className = "ytp-error";
    e.textContent = "Something went wrong.";
    document.querySelector("#movie_player")!.append(e);
  });
  const sorry = async () => (await said("film")).filter((m: any) => m.error);
  await until(async () => (await sorry()).length > 0);
  await p.waitForTimeout(1300);
  assert.deepEqual(await sorry(), [{ say: "film", phase: "idle", error: "Something went wrong." }]);
});

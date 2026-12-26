// The chapters of a lecture that has none, found in what is said. The one who reads it is played by a script.
import assert from "node:assert/strict";
import { chmodSync, existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { delimiter, dirname, join } from "node:path";
import { after, before, test } from "node:test";
import { chapterOf } from "../server/modules/chapters.ts";
import { type Desk, startDesk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";

const bin = scratch("ocsr-chapters");
/** Of its own: what is found is kept where everything is that can be fetched again. */
const cache = mkdtempSync(join(tmpdir(), "ocsr-cache-"));
let d: Desk;
const stand = `#!/usr/bin/env node
const fs = require("fs"), said = fs.readFileSync(0, "utf8");
fs.writeFileSync(${JSON.stringify(join(bin, "seen"))}, said);
const put = (o) => process.stdout.write(JSON.stringify(o) + "\\n"), text = (t) => put({ type: "stream_event", event: { delta: { type: "text_delta", text: t } } });
if (/broken/.test(said)) { text("I cannot say."); put({ type: "result", subtype: "success", result: "" }); }
else { text("Here:\\n0:03 welcome\\n0:10 too near to be one\\n5:0"); setTimeout(() => { text("0 **why it works**\\n4:00 out of order\\n1:02:00 after its end\\n9:40 the end."); put({ type: "result", subtype: "success", result: "" }); }, 60); }
`;
before(async () => {
  writeFileSync(join(bin, "claude"), stand);
  chmodSync(join(bin, "claude"), 0o755);
  d = await startDesk({
    env: { OCSR_CACHE: cache, PATH: [bin, dirname(process.execPath), "/usr/bin", "/bin"].join(delimiter) },
  });
});
after(async () => {
  await d.stop();
  for (const dir of [bin, cache]) rmSync(dir, { recursive: true, force: true });
});
const find = async (id: string) => {
  const r = await fetch(`${d.base}/api/web/chapters/${id}`, {
    method: "POST",
    headers: { Authorization: "Bearer " + d.key },
  });
  const said = (await r.text()).trim();
  return { status: r.status, list: r.ok ? said.split("\n").map((l) => JSON.parse(l)) : [] };
};
const keep = (id: string, word: string) =>
  d.api("PUT", "/web/lines/" + id, {
    lang: "en",
    lines: Array.from({ length: 120 }, (_, i) => ({ at: i * 5, for: 5, text: `${word} ${i}` })),
  });

test("a line is a chapter when it has a time and a title", () => {
  assert.deepEqual(chapterOf("12:34 merging the most frequent pair"), {
    at: 754,
    title: "merging the most frequent pair",
  });
  assert.deepEqual(chapterOf("[1:02:03] - **The end.**"), { at: 3723, title: "The end" });
  assert.equal(chapterOf("Here are the chapters:"), null);
  assert.equal(chapterOf("12:34"), null);
});
test("they are found once, in their order, and are the video's from then on", async () => {
  assert.equal((await find("aaaaaaaaaaa")).status, 404, "nobody has written down what is said");
  await keep("aaaaaaaaaaa", "sentence");
  assert.equal((await find("aaaaaaaaaaa")).status, 409, "nobody was chosen");
  await d.api("PATCH", "/prefs", { ask: { using: "claude" } });
  const { list } = await find("aaaaaaaaaaa");
  assert.deepEqual(list, [
    { at: 0, title: "welcome" },
    { at: 300, title: "why it works" },
    { at: 580, title: "the end" },
  ]);
  // What is said is sent with its times, some seconds to a line.
  assert.match(
    readFileSync(join(bin, "seen"), "utf8"),
    /\[0:00\] sentence 0 sentence 1 sentence 2\n\[0:15\] sentence 3/,
  );
  assert.deepEqual(JSON.parse(readFileSync(join(cache, "video/aaaaaaaaaaa.chapters.json"), "utf8")), list);
});
test("when nothing is found it says so, and nothing is kept", async () => {
  await keep("bbbbbbbbbbb", "broken");
  assert.deepEqual((await find("bbbbbbbbbbb")).list, [{ error: "No chapters were found in it." }]);
  assert.ok(!existsSync(join(cache, "video/bbbbbbbbbbb.chapters.json")));
});

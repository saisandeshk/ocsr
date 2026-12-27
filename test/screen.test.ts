// The terminal of a debugged program: what the runtime says about being debugged is taken out, also when a line comes in pieces.
import assert from "node:assert/strict";
import { test } from "node:test";
import { Screen } from "../server/modules/debug/screen.ts";

const rest = (ms: number) => new Promise((r) => setTimeout(r, ms));
/** Gives the pieces to a screen that hides these lines, and says what was shown and what was heard. */
async function shown(pieces: string[], wait = 0) {
  let out = "";
  const heard: string[] = [];
  const s = new Screen(undefined, (d) => (out += d));
  s.hide = /Debugger listening on ws:\/\/\S+\r?\n|Debugger attached\.\r?\n/g;
  s.begin = ["Debugger listening on ws://", "Debugger attached."];
  s.onHide = (t) => heard.push(t.trim());
  for (const p of pieces) {
    (s as unknown as { take(d: string): void }).take(p);
    if (wait) await rest(wait);
  }
  await rest(200);
  s.close();
  return { out, heard };
}

test("a line of the runtime is taken out whole, however it is cut", async () => {
  const text = "one\r\nDebugger listening on ws://127.0.0.1:4711/ab-cd\r\ntwo\r\nDebugger attached.\r\nthree\r\n";
  for (let n = 1; n < 12; n += 2) {
    const r = await shown(text.match(new RegExp(`[\\s\\S]{1,${n}}`, "g"))!);
    assert.equal(r.out, "one\r\ntwo\r\nthree\r\n", `in pieces of ${n}`);
    assert.deepEqual(r.heard, ["Debugger listening on ws://127.0.0.1:4711/ab-cd", "Debugger attached."]);
  }
});
test("what only begins like one is shown, a moment later or with what follows", async () => {
  assert.equal((await shown(["De"])).out, "De", "a question that waits for an answer on its line");
  assert.equal((await shown(["Debugger", " rules\n"])).out, "Debugger rules\n");
  assert.equal((await shown(["Name: "])).out, "Name: ");
});

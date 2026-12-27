// Being asked about what one has read or watched. The one who writes the questions and reads the answers is played by a script.
import assert from "node:assert/strict";
import { chmodSync, existsSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { delimiter, dirname, join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { after, before, test } from "node:test";
import { placeOf, sameOutput, type About, type Item, type Quiz } from "../shared/quiz.ts";
import { question, thin, verdict } from "../server/modules/quiz/index.ts";
import { type Desk, openApp, patience, shown, startDesk } from "./lib/desk.ts";
import { scratch } from "./lib/scratch.ts";

const bin = scratch("ocsr-quiz");
const seen = (what: "asks" | "reads") => readFileSync(join(bin, what), "utf8");
let d: Desk;
let w = "";

const lines = [
  { kind: "say", q: "What does the slope $a$ tell you?", a: "How fast the output changes.", where: "[1:05]" },
  {
    kind: "pick",
    q: "Which one?",
    options: ["one", "two", "three", "four"],
    right: 2,
    a: "Because.",
    where: "page 12",
  },
  {
    kind: "pick",
    q: "Two of these are the same",
    options: ["one", "one", "three", "four"],
    right: 2,
    a: "No question.",
  },
  {
    kind: "predict",
    q: "What does this print?",
    code: "x = [1, 2]\nx.append(x[0] + 2)\nprint(x)",
    lang: "python",
    a: "It grows.",
  },
  {
    kind: "predict",
    q: "And this?",
    code: "print(open('/etc/passwd').read()[:10])",
    lang: "python",
    a: "It may not run.",
  },
];
/** Writes the questions one after the other, in pieces that end in the middle of a word; judges by a word in the answer. */
const stand = `#!/usr/bin/env node
const fs = require("fs"), said = fs.readFileSync(0, "utf8"), asks = process.argv.some((a) => /You write a few questions/.test(a));
fs.appendFileSync(${JSON.stringify(bin + "/")} + (asks ? "asks" : "reads"), said + "\\n=====\\n");
const put = (o) => process.stdout.write(JSON.stringify(o) + "\\n"), text = (t) => put({ type: "stream_event", event: { delta: { type: "text_delta", text: t } } });
const end = () => put({ type: "result", subtype: "success", result: "" });
if (/nobody home/.test(said)) { put({ type: "result", is_error: true, result: "You've hit your 5-hour limit · resets 9am" }); process.exit(1); }
if (asks) {
  const more = /asked already/.test(said);
  const all = more ? [{ kind: "say", q: "Something else?", a: "Yes." }] : ${JSON.stringify(lines)};
  const whole = "Here they are:\\n" + all.map((l) => JSON.stringify(l)).join("\\n");
  let at = 0;
  const t = setInterval(() => { if (at >= whole.length) { clearInterval(t); return end(); } text(whole.slice(at, at + 97)); at += 97; }, 8);
} else {
  const a = /<answer>\\n([^]*)\\n<\\/answer>/.exec(said)[1];
  if (/garbled/.test(a)) text("I would say that is right");
  else text(JSON.stringify({ verdict: /fast/.test(a) ? "right" : /changes|3/.test(a) ? "partly" : "missed", have: "You saw $x$.", missing: "How fast." }));
  end();
}
`;
before(async () => {
  writeFileSync(join(bin, "claude"), stand);
  chmodSync(join(bin, "claude"), 0o755);
  writeFileSync(join(bin, "claude-other"), "#!/bin/sh\n", { mode: 0o755 });
  d = await startDesk({ env: { PATH: [bin, dirname(process.execPath), "/usr/bin", "/bin"].join(delimiter) } });
  w = (await d.api("POST", "/workspaces", { name: "Lectures" })).data.id;
});
after(async () => {
  await d.stop();
  rmSync(bin, { recursive: true, force: true });
});
const about: About = {
  title: "The slope",
  of: "A lecture",
  kind: "video",
  url: "https://youtu.be/abcdefghijk",
  at: { seconds: 60 },
  scope: "video/abcdefghijk/60",
};
const long = "[1:00] So what does the slope tell us?\n".repeat(20);
const get = async (id: string) => (await d.api("GET", `/quiz/${w}/${id}`)).data as Quiz;
const whole = async (id: string) => {
  for (let i = 0; ; i++) {
    const q = await get(id);
    if (!q.making) return q;
    assert.ok(i < 400, "it ends");
    await new Promise((r) => setTimeout(r, 25));
  }
};
let id = "";

test("a question is taken as it was written, or not at all", () => {
  assert.equal(question("Here they are:"), null);
  assert.equal(question('{"kind":"say","q":"Why?"}'), null, "without an answer");
  assert.equal(question(JSON.stringify(lines[2])), null, "two options are the same");
  assert.equal(question(JSON.stringify({ ...lines[1], right: 4 })), null, "there is no fifth");
  assert.equal(question(JSON.stringify({ ...lines[3], lang: "c" })), null, "only Python is run");
  assert.deepEqual(question(JSON.stringify(lines[0]) + ","), {
    kind: "say",
    q: lines[0].q,
    a: lines[0].a,
    where: "1:05",
  });
  assert.deepEqual(verdict('Well: {"verdict":"partly","have":"a","missing":"b"} '), {
    verdict: "partly",
    have: "a",
    missing: "b",
  });
  assert.equal(verdict('{"verdict":"great"}'), null);
});
test("places are found in what was written, and output is compared by what it says", () => {
  assert.deepEqual(placeOf("8:41"), { seconds: 521 });
  assert.deepEqual(placeOf("1:02:03"), { seconds: 3723 });
  assert.deepEqual(placeOf("page 12"), { page: 12 });
  assert.equal(placeOf("in the middle"), null);
  assert.ok(sameOutput("[1,2, 3]", "[1, 2, 3]\n"));
  assert.ok(sameOutput("{a: 1}", "{'a': 1}"));
  assert.ok(!sameOutput("[1, 2]", "[1, 2, 3]"));
});
test("a long text is thinned out evenly, and keeps its beginning and its end", () => {
  const text = Array.from({ length: 3000 }, (_, i) => `[${i}] ${"word ".repeat(12)}`).join("\n");
  const t = thin(text, 20_000);
  assert.ok(t.length <= 20_000 && t.length > 14_000, `${t.length}`);
  assert.match(t, /^\[0\]/);
  assert.match(t, /\[2999\]/);
  const at = [...t.matchAll(/^\[(\d+)\]/gm)].map((m) => Number(m[1]));
  for (const from of [0, 750, 1500, 2250])
    assert.ok(
      at.some((n) => n >= from && n < from + 750),
      `something from ${from}`,
    );
  assert.equal(thin("short", 100), "short");
  const now = performance.now();
  thin("a line of a book\n".repeat(400_000));
  assert.ok(performance.now() - now < 1000, "a whole library is no more work than a book");
});

test("nothing is asked before somebody was chosen, nor about a few words", async () => {
  assert.equal((await d.api("POST", "/quiz/" + w, { about, text: long })).status, 409);
  await d.api("PATCH", "/prefs", { ask: { using: "claude" } });
  assert.equal((await d.api("POST", "/quiz/" + w, { about, text: "Too short." })).status, 422);
  assert.ok(!existsSync(join(bin, "asks")), "nothing was sent");
});
test("questions come one after the other, those that are none are left out, and a program is run for what it prints", async () => {
  const r = await d.api("POST", "/quiz/" + w, { about, text: long });
  assert.equal(r.status, 200);
  id = r.data.id;
  assert.ok(r.data.making && !r.data.items.length, "it answers before the first is there");
  // Somebody presses once more before anything has come.
  assert.equal((await d.api("POST", "/quiz/" + w, { about, text: long })).data.id, id);
  const q = await whole(id);
  assert.deepEqual(
    q.items.map((i) => i.kind),
    ["say", "pick", "predict"],
  );
  assert.equal(q.items[2].out, "[1, 2, 3]");
  assert.equal(q.error, undefined);
  assert.match(seen("asks"), /<material title="The slope" from="A lecture">\n\[1:00\] So what/);
});
test("an answer is judged, kept, and comes back in Review with the way to its place", async () => {
  const answer = async (n: number, answer: string) =>
    (await d.api("POST", `/quiz/${w}/${id}/${n}`, { answer })).data as Item;
  assert.equal((await answer(0, "how fast it moves")).verdict, "right");
  assert.match(
    seen("reads"),
    /<good>\nHow fast the output changes\.\n<\/good>\n<answer>\nhow fast it moves\n<\/answer>/,
  );
  const reads = seen("reads").length;
  assert.equal((await answer(1, "2")).verdict, "right");
  assert.equal((await answer(1, "0")).verdict, "missed");
  assert.equal((await answer(2, "[1,2,3]")).verdict, "right", "what it prints is what it prints");
  assert.equal(seen("reads").length, reads, "nobody has to be asked for that");
  assert.equal((await answer(2, "3")).verdict, "partly");
  assert.equal((await answer(0, "")).verdict, "missed", "who does not know, does not know");
  assert.equal((await d.api("POST", `/quiz/${w}/${id}/0`, { answer: "garbled" })).status, 502);
  assert.equal((await get(id)).items[0].verdict, "missed", "it stays as it was");
  assert.equal((await d.api("POST", `/quiz/${w}/${id}/9`, { answer: "x" })).status, 404);
  const { data: line } = await d.api("GET", "/quiz/" + w);
  assert.deepEqual([line[0].total, line[0].done, line[0].right], [3, 3, 0]);
  const { data: s } = await d.api("GET", "/review");
  assert.equal(s.total, 3);
  const { data: card } = await d.api("GET", `/review/ask?id=${encodeURIComponent(`own/quiz-${id}-1`)}`);
  assert.match(card.a, /<strong>three<\/strong>/);
  assert.equal(card.title, "A lecture: The slope");
  assert.deepEqual([card.about.where, card.about.workspace, card.about.at.seconds], ["page 12", w, 60]);
});
test("a new workspace does not inherit the questions of a deleted one, which has them when it comes back", async () => {
  const count = async (id: string) => (await d.api("GET", "/quiz/" + id)).data.length;
  const had = await count(w);
  assert.ok(had);
  const { trash } = (await d.api("DELETE", "/workspaces/" + w)).data;
  const other = (await d.api("POST", "/workspaces", { name: "Lectures" })).data.id;
  assert.equal(await count(other), 0);
  assert.equal((await d.api("POST", `/trash/${trash}/restore`)).data.id, w);
  assert.equal(await count(w), had);
});
test("more of them are about something else", async () => {
  const r = await d.api("POST", `/quiz/${w}/${id}/more`);
  assert.ok(r.data.making);
  const q = await whole(id);
  assert.deepEqual(q.items.map((i) => i.q).slice(-1), ["Something else?"]);
  assert.equal(q.items.length, 4);
  assert.match(seen("asks").split("=====").at(-2)!, /asked already[^]*- What does the slope/);
});
test("when nobody can answer it says why, and what was thrown away stays away", async () => {
  const { data } = await d.api("POST", "/quiz/" + w, { about: { ...about, scope: "x" }, text: long + "nobody home" });
  assert.match((await whole(data.id)).error!, /5-hour limit · resets 9am/);
  const { data: other } = await d.api("POST", "/quiz/" + w, { about: { ...about, scope: "y" }, text: long });
  await d.api("DELETE", `/quiz/${w}/${other.id}`);
  await new Promise((r) => setTimeout(r, 300));
  assert.equal((await d.api("GET", `/quiz/${w}/${other.id}`)).status, 404);
  assert.equal((await d.api("GET", "/quiz/" + w)).status, 200);
});
test(
  "in the window: whom to ask, a chapter of a lecture, answers, the end, and back to the place",
  { timeout: 60_000 * patience },
  async () => {
    await d.api("PATCH", "/prefs", { ask: {} });
    // A lecture whose transcript is here already. Its picture does not come: nobody needs it for this.
    const said = Array.from({ length: 60 }, (_, i) => ({
      at: i * 20,
      for: 19,
      text: `Sentence ${i} says something about slopes and inputs.`,
    }));
    await d.api("PUT", "/web/lines/abcdefghijk", { lang: "en", lines: said });
    const { id: v } = (
      await d.api("POST", "/workspaces", {
        name: "Slopes",
        sources: [
          { id: "v1", kind: "video", title: "A lecture on slopes", url: "https://www.youtube.com/watch?v=abcdefghijk" },
        ],
      })
    ).data;
    const a = await openApp(d, { theme: "dark" });
    const p = a.page;
    p.setDefaultTimeout(8000 * patience);
    try {
      await a.go("#/w/" + v);
      await p.getByRole("tab", { name: "Transcript" }).waitFor();
      // A machine that does not answer is not one without a helper.
      await p.route("**/api/ask", (r) => r.abort());
      await p.keyboard.press("Alt+Shift+Q");
      const who = p.getByRole("dialog", { name: "Who should help you?" });
      await who.getByText("Your machine is not answering").waitFor();
      assert.equal(await who.getByText("install").count(), 0);
      await p.unroute("**/api/ask");
      await who.getByRole("button", { name: "Look again" }).click();
      await who.getByText("Nothing is sent before you ask").waitFor();
      assert.equal((await d.api("GET", "/quiz/" + v)).data.length, 0);
      // The arrow keys go through the list, and stay in it.
      const at = () => p.evaluate(() => document.activeElement?.textContent?.trim());
      assert.equal(await at(), "claude");
      await p.keyboard.press("ArrowDown");
      assert.equal(await at(), "claude-other");
      await p.keyboard.press("ArrowDown");
      await p.keyboard.press("Home");
      assert.equal(await at(), "claude");
      await p.keyboard.press("Enter");
      const quiz = p.getByRole("region", { name: "Questions" });
      await quiz.getByText("What does the slope").waitFor();
      await quiz.locator(".q .katex").waitFor(); // formulas are set
      // The cursor is in the field already.
      await p.waitForFunction(() => document.activeElement?.getAttribute("aria-label") === "Your answer");
      await quiz.getByText("What does the slope").click(); // and what is typed after a click beside it lands there too
      await p.keyboard.type("it changes");
      await p.keyboard.press("Enter");
      await quiz.getByText("How fast the output changes.").waitFor();
      await quiz.getByText("Partly.").waitFor();
      // Once more, and better.
      await quiz.getByRole("button", { name: "Try again" }).click();
      await quiz.getByRole("textbox", { name: "Your answer" }).fill("how fast");
      await p.keyboard.press("Enter");
      await quiz.getByText("Right.").waitFor();
      await p.keyboard.press("Enter");
      await quiz.getByText("Which one?").waitFor();
      await quiz.getByText("2 of 3").click(); // beside everything
      await p.keyboard.press("1");
      await quiz.getByText("Not quite.").waitFor();
      await p.keyboard.press("Enter");
      await quiz.getByRole("textbox", { name: "Your answer" }).fill("[1, 2, 3]");
      await p.keyboard.press("Enter");
      await quiz.getByText("Right.").waitFor();
      await p.keyboard.press("Enter");
      await quiz.getByRole("heading", { name: "2 of 3 understood" }).waitFor();
      // Where it was explained.
      await quiz.getByRole("button", { name: "Question 1, right" }).click();
      await quiz.getByRole("button", { name: "Explained at 1:05" }).click();
      await p.getByRole("tab", { name: "A lecture on slopes", selected: true }).waitFor();
      const kept = async () => (await d.api("GET", "/workspaces/" + v)).data;
      // A little before it was said.
      for (let i = 0; ; i++) {
        const { active, sources } = await kept();
        if (active === "v1" && sources[0].at?.seconds === 62) break;
        assert.ok(i < 100, `it is in front, at its place: ${JSON.stringify(sources[0].at)}`);
        await p.waitForTimeout(50);
      }
      const quizzed = (await kept()).sources[1].ref;
      // And from Review: what was missed is asked first, and leads there.
      await d.api("PATCH", "/workspaces/" + v, { active: (await kept()).sources[1].id });
      const db = new DatabaseSync(join(d.home, "desk.db"));
      db.prepare("update cards set due=? where id=?").run(Date.now() - 1000, `own/quiz-${quizzed}-1`);
      db.close();
      await a.go("#/review");
      await p.getByRole("button", { name: "Show the answer" }).click();
      await p.getByRole("button", { name: "Open what explains it" }).click();
      await p.getByRole("tab", { name: "A lecture on slopes", selected: true }).waitFor();
      // Ask is open there with its answers. It would leave the questions no room, and stand under them.
      const ask = p.getByRole("region", { name: "Ask", exact: true });
      await p.keyboard.press("Alt+q");
      await ask.waitFor();
      await p.getByRole("button", { name: "Check yourself" }).waitFor();
      await p.keyboard.press("Alt+Shift+Q");
      await p.getByRole("tab", { name: "A lecture on slopes", selected: false }).waitFor();
      await ask.waitFor({ state: "hidden" });
      assert.deepEqual(
        a.errors.filter((e) => !/api.ask$/.test(e)),
        [],
      );
    } finally {
      await a.browser.close();
    }
  },
);
test("asked for before there is anything to ask about, the keys say why", async () => {
  const space = async (name: string, sources: object[] = []) =>
    (await d.api("POST", "/workspaces", { name, sources })).data.id as string;
  const video = { id: "v", kind: "video", title: "A talk", url: "https://www.youtube.com/watch?v=bbbbbbbbbbb" };
  const site = { id: "s", kind: "site", title: "A page", url: "https://nowhere.invalid/" };
  const [none, talk, page] = [await space("Empty"), await space("Talk", [video]), await space("Page", [site])];
  const a = await openApp(d);
  const p = a.page;
  p.setDefaultTimeout(8000 * patience);
  try {
    const says = async (text: string, all = ["Alt+Shift+Q", "Alt+p"]) => {
      for (const keys of all) {
        const away = async () => {
          await p.evaluate(() => document.querySelectorAll<HTMLElement>(".toast button").forEach((b) => b.click()));
          await p.locator(".toast").waitFor({ state: "detached" });
        };
        const said = p.locator(".toast", { hasText: text });
        // What has just come may not be known yet when the key is pressed.
        for (let i = 0; i < 6; i++) {
          await p.keyboard.press(keys);
          const there = await said.waitFor({ timeout: 700 * patience }).then(
            () => true,
            () => false,
          );
          if (there) break;
          await away();
        }
        await shown(p, said);
        await away();
      }
    };
    await says("Open something to read or watch first.", ["Alt+Shift+Q"]);
    // Where nothing is open at all, the key for an exercise leads to all there is to practise.
    await p.keyboard.press("Alt+p");
    await p.waitForURL(/#\/practice$/);
    await a.go("/w/" + none);
    await says("Open something to read or watch first.");
    // What was said in a video takes a while to come, and some have nothing.
    let come = () => {};
    // Often it has come along with the workspace.
    await p.route("**/api/workspaces/*along=*", async (r) => {
      const { along: _, ...json } = await (await r.fetch()).json();
      await r.fulfill({ json });
    });
    await p.route("**/api/web/lines/*", async (r) => {
      await new Promise<void>((done) => (come = done));
      await r.fulfill({ json: null });
    });
    await a.go("/w/" + talk);
    await shown(p, p.getByRole("tab", { name: "A talk" }));
    await says("The transcript is still on its way.");
    come();
    await p.waitForTimeout(300);
    await says("The desk has no transcript of this video.");
    await a.go("/w/" + page);
    await shown(p, p.getByRole("tab", { name: "A page" }));
    await says("What a website says can be read along only in the ocsr app.");
  } finally {
    await a.browser.close();
  }
});

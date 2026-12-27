import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, before, test } from "node:test";
import type { Page } from "playwright-core";
import { merge } from "../client/src/features/notes/merge.ts";
import { links, zip } from "../server/modules/notes.ts";
import { blockOf, blocksOf, exported, placeOf, referenceOf, type Capture } from "../shared/notes.ts";
import { type Desk, openApp, patience, startDesk } from "./lib/desk.ts";

const film = {
  kind: "video",
  title: "Pointers [CS50]",
  url: "https://www.youtube.com/watch?v=_8-ht2AKyH4",
  at: 761.4,
} satisfies Capture;
/** `now`: how things stand, for whoever reads that it never came. */
const until = async (what: string, f: () => unknown, ms = 6000, now?: () => unknown) => {
  for (const t = Date.now(); !(await f());) {
    if (Date.now() - t > ms * patience)
      assert.fail(`never came: ${what}${now ? "\n" + JSON.stringify(await now(), null, 1) : ""}`);
    await new Promise((r) => setTimeout(r, 25));
  }
};

/* ── How a capture is written, and read again ────────────────────────────── */

test("every capture is Markdown that leads back to its exact place", () => {
  const back = (c: Capture) => {
    const block = blockOf(c);
    const r = referenceOf(block.split("\n").at(-1)!);
    assert.ok(r, block);
    return { label: r.label, ...r.place };
  };
  assert.equal(blockOf(film), "[▸ 12:41 · Pointers \\[CS50\\]](https://www.youtube.com/watch?v=_8-ht2AKyH4&t=761)");
  assert.deepEqual(back(film).at, { seconds: 761 });
  assert.equal(back(film).label, "▸ 12:41 · Pointers [CS50]");
  assert.deepEqual(back({ kind: "pdf", title: "CS:APP", ref: "9f2a", page: 871, label: "847", text: "An allocator" }), {
    label: "p. 847 · CS:APP",
    kind: "pdf",
    ref: "9f2a",
    at: { page: 871, find: "An allocator" },
  });
  assert.deepEqual(
    back({
      kind: "lesson",
      title: "Linked structures",
      ref: "computer-systems/linked-structures",
      at: { anchor: "reverse" },
    }),
    {
      label: "Linked structures",
      kind: "lesson",
      ref: "computer-systems/linked-structures",
      at: { anchor: "reverse" },
    },
  );
  assert.equal(
    back({ kind: "site", title: "A page", url: "https://a.b/c_(d)", text: "well-known words" }).at.find,
    "well-known words",
  );
  assert.equal(
    blockOf({
      kind: "code",
      title: "a.c",
      ref: "src/my file.c",
      lang: "c",
      text: "    if (x)\n        y();",
      at: { line: 3, endLine: 4 },
    }),
    "```c\nif (x)\n    y();\n```\n[my file.c:3–4](src/my%20file.c#L3-L4)",
  );
  assert.deepEqual(placeOf("src/my%20file.c#L3-L4"), {
    kind: "code",
    ref: "src/my file.c",
    at: { line: 3, endLine: 4 },
  });
  assert.deepEqual(placeOf("https://youtu.be/x?t=1h2m3s")!.at, { seconds: 3723 });
  assert.equal(placeOf("../fourier/")!.ref, "fourier");
  for (const bad of ["javascript:alert(1)", "data:text/html,x", "/etc/passwd", "mailto:a@b.c", "ocsr:nothing", ""])
    assert.equal(placeOf(bad), null, bad);
  assert.ok(
    blockOf({ kind: "code", title: "a.md", ref: "a.md", lang: "", text: "```\nx\n```" }).startsWith("````\n"),
    "a fence inside a fence",
  );
  assert.ok(blockOf({ ...film, note: " Look here. " }).endsWith(")\n\nLook here."));
});
test("words of others stay as they were, and a note is cut into what belongs together", () => {
  const text = "# not a title\n- not a list\n1. nor this\n*stars* and <script> and $5 [a](b)";
  const quote = blockOf({ kind: "site", title: "T", url: "https://a.b/", text });
  assert.match(
    quote,
    /^> \\# not a title\n> \\- not a list\n> 1\\\. nor this\n> \\\*stars\\\* and \\<script> and \\\$5 \\\[a\]\(b\)\n>\n> \[T\]/,
  );
  const note = `# Title\n\nSome words\non two lines\n\n${quote}\n\nMy thought\n\n\`\`\`c\nint x;\n\n# still code\n\`\`\`\n[a.c:1](a.c#L1)\n\n![](notes/p.png)\n\n${blockOf(film)}\n`;
  const blocks = blocksOf(note);
  assert.deepEqual(
    blocks.map((b) => [b.kind, b.line]),
    [
      ["head", 1],
      ["text", 3],
      ["site", 6],
      ["text", 13],
      ["code", 15],
      ["video", 22],
    ],
  );
  assert.equal(blocksOf(note.replace(/\n/g, "\r\n")).length, 6);
  assert.equal(
    exported("See [main.c](main.c) and [▸ 0:01 · F](https://youtu.be/x?t=1), ![p](notes/p.png)\n```\n[a](b)\n```"),
    "See main.c and [▸ 0:01 · F](https://youtu.be/x?t=1), ![p](notes/p.png)\n```\n[a](b)\n```",
  );
});

/* ── Two versions of the same notes ──────────────────────────────────────── */

test("two versions are put together and nothing is lost", () => {
  const both = (base: string, mine: string, theirs: string) => {
    let out = "";
    let at = 0;
    merge(base, mine, theirs).iterChanges((from, to, _, __, text) => {
      out += mine.slice(at, from) + text;
      at = to;
    });
    return out + mine.slice(at);
  };
  assert.equal(both("one\ntwo\nthree", "ONE\ntwo\nthree", "one\ntwo\nTHREE"), "ONE\ntwo\nTHREE");
  assert.equal(both("a", "a", "b"), "b");
  assert.equal(both("a", "b", "b"), "b");
  assert.equal(both("same", "same", "same"), "same");
  assert.equal(both("a\n", "a\nmine", "a\ntheirs"), "a\nmine\n\ntheirs", "two paragraphs, not one word");
  assert.equal(both("", "typed early", "was there\n"), "was there\n\ntyped early", "what was there stays first");
  assert.equal(both("a", "a b", "a b c"), "a b c", "a save that did arrive is not added twice");
  assert.equal(both("a", "a b c", "a b"), "a b c");
  // Whatever two sides do to a text, every word either of them wrote is in the result.
  let seed = 7;
  const rnd = (n: number) => (seed = (seed * 48271) % 2147483647) % n;
  const base = Array.from({ length: 40 }, (_, i) => "line " + i);
  for (let round = 0; round < 400; round++) {
    const side = (name: string) => {
      const l = [...base];
      const own: string[] = [];
      for (let k = 0; k < 4; k++) {
        const w = `${name}${round}x${k}`;
        own.push(w);
        l.splice(rnd(l.length), rnd(2), w);
      }
      return { text: l.join("\n"), own: own.filter((w) => l.includes(w)) };
    };
    const a = side("a");
    const b = side("b");
    const out = both(base.join("\n"), a.text, b.text);
    for (const w of [...a.own, ...b.own]) assert.ok(out.includes(w), `${w} is missing in round ${round}`);
  }
});

/* ── The server ──────────────────────────────────────────────────────────── */

let d: Desk;
before(async () => {
  d = await startDesk();
});
after(() => d.stop());
const make = async (name: string, text?: string) => {
  const { id } = (await d.api("POST", "/workspaces", { name })).data;
  if (text !== undefined) await d.api("PUT", `/workspaces/${id}/file/notes.md`, { text });
  return { id, file: join(d.home, "workspaces", id, "notes.md") };
};
const read = (f: string) => (existsSync(f) ? readFileSync(f, "utf8") : "");

test("all notes: found by words and by where they came from", async () => {
  const a = await make(
    "Heaps",
    `# Heaps\n\nA heap is a tree in an array.\n\n${blockOf({ ...film, text: "sift down" })}\n\nWatch this again.\n\n${"filler\n\n".repeat(8)}`,
  );
  await make("Graphs", "Nothing in common.\n");
  await make("Empty", "\n\n");
  const all = (await d.api("GET", "/notes?counts=1")).data;
  assert.deepEqual(all.groups.map((g: any) => g.name).sort(), ["Graphs", "Heaps"]);
  assert.equal(all.counts.video, 1);
  const heaps = all.groups.find((g: any) => g.id === a.id);
  assert.equal(heaps.blocks.length, 5);
  assert.equal(heaps.total, 12);
  const find = async (q: string) => (await d.api("GET", "/notes?" + q)).data;
  assert.equal((await find("workspace=" + a.id))[0].blocks.length, 12);
  assert.deepEqual(
    (await find("q=ARRAY tree"))[0].blocks.map((b: any) => b.line),
    [3],
  );
  assert.deepEqual(await find("q=zebra"), []);
  const [v] = await find("kind=video");
  assert.equal(v.blocks.length, 1);
  assert.match(v.blocks[0].text, /sift down[^]*Watch this again\.$/, "with what was written under it");
});
test("[[ offers files, workspaces, topics and lessons, the best first", async () => {
  const lesson = { ref: "cs/linked", title: "Linked structures", no: "2.1" };
  const atlas = {
    topics: {
      pointers: {
        id: "pointers",
        title: "Pointers",
        paths: ["core"],
        parts: [{ courseTitle: "Computer Systems", lessons: [lesson] }],
      },
    },
  } as any;
  const o = {
    workspaces: [
      { id: "here", name: "Here" },
      { id: "linked-lists", name: "Linked lists", path: "core" },
    ] as any,
    here: "here",
    files: ["src/list (1).c", "point.c"],
    atlas,
  };
  assert.deepEqual(
    links("linked", o).map((l) => l.href),
    ["../linked-lists/", "ocsr:lesson/cs/linked"],
  );
  assert.equal(links("pointers", o)[0].href, "ocsr:topic/pointers");
  assert.equal(links("list", o).find((l) => l.kind === "code")!.href, "src/list%20%281%29.c");
  assert.ok(links("", o).every((l) => l.href !== "../here/"));
  for (const l of links("", o)) assert.ok(placeOf(l.href), l.href);
  const w = await make("Links", "x");
  assert.ok(
    (await d.api("GET", `/notes/links?workspace=${w.id}&q=notes`)).data.some((l: any) => l.href === "notes.md"),
  );
});
test("notes leave as Markdown, or as a zip with their pictures", async () => {
  const w = await make("Out: 1/2", "See [main.c](main.c).\n");
  const get = async () => {
    const r = await fetch(`${d.base}/api/notes/${w.id}/export`, { headers: { Authorization: "Bearer " + d.key } });
    return {
      name: decodeURIComponent(r.headers.get("content-disposition")!),
      body: Buffer.from(await r.arrayBuffer()),
    };
  };
  let out = await get();
  assert.match(out.name, /Out 1 2\.md$/);
  assert.equal(out.body.toString(), "See main.c.\n");
  await d.api("PUT", `/workspaces/${w.id}/file/notes/p.png`, { text: "a picture" });
  writeFileSync(w.file, "![](notes/p.png) ![](../../config.json) ![](notes/none.png)");
  out = await get();
  assert.match(out.name, /\.zip$/);
  assert.equal(out.body.readUInt16LE(out.body.length - 12), 2, "the notes and one picture, nothing from outside");
  assert.ok(out.body.includes("a picture") && !out.body.includes(d.key));
  await d.api("PUT", `/workspaces/${w.id}/file/notes.md`, { text: "", force: true });
  const z = zip([{ name: "é.txt", data: Buffer.from("abc") }]);
  assert.equal(z.readUInt32LE(14), 0x352441c2);
  assert.equal(z.readUInt32LE(z.length - 6), 30 + 6 + 3);
});
test("a file that is not there reads as empty, and is not written over when it appears", async () => {
  const w = await make("New");
  const at = `/workspaces/${w.id}/file/notes.md`;
  assert.equal((await d.api("GET", at)).status, 404);
  assert.deepEqual((await d.api("GET", at + "?new=1")).data, { text: "", size: 0, at: 0 });
  assert.equal((await d.api("PUT", at, { text: "first", at: 0 })).status, 200);
  assert.equal((await d.api("PUT", at, { text: "second", at: 0 })).status, 409);
  assert.equal(read(w.file), "first");
});

/* ── In a browser ────────────────────────────────────────────────────────── */

test("writing, capturing, going back and losing nothing", { timeout: 40_000 * patience }, async (t) => {
  const w = await make("Desk", "other");
  const a = await openApp(d);
  const { page } = a;
  const view = (p: Page) =>
    p.evaluateHandle(() => {
      const c = document.querySelector(".cm-content") as any;
      const x = c.cmTile || c.cmView;
      return x.root?.view || x.view;
    });
  const doc = async (p = page): Promise<string> => (await view(p)).evaluate((v) => v.state.doc.toString());
  t.after(() => a.browser.close());
  page.setDefaultTimeout(6000 * patience);
  await d.api("PUT", `/workspaces/${w.id}/file/main.c`, { text: "int a;\nint twice(int x) {\n    return 2 * x;\n}\n" });
  writeFileSync(w.file, "");
  await a.go("#/w/" + w.id);
  await page.waitForSelector(".start");
  await page.waitForTimeout(800);
  const type = async (...keys: string[]) => {
    for (const k of keys)
      if (k[0] === "*") await page.keyboard.type(k.slice(1));
      else await page.keyboard.press(k);
  };
  const notes = "Control+Shift+N";

  await t.test("it opens with the cursor in it, and Esc closes it", async () => {
    await type(notes);
    await page.waitForSelector(".notes-editor.cm-focused");
    await type("Escape");
    await page.waitForSelector(".notes-editor", { state: "hidden" });
    await type(notes);
    await page.waitForSelector(".notes-editor.cm-focused");
  });
  await t.test("it can be a tab instead of a drawer, and Esc leaves it open", async () => {
    await page.locator('.paper [aria-label="More"]').click();
    await page.getByRole("menuitem", { name: "Open as a tab" }).click();
    await page.waitForSelector(".paper.tab .cm-focused");
    assert.equal(await page.locator(".paper:not(.tab):visible").count(), 0);
    await type("*words", "Escape");
    await until("the cursor to leave", () => page.evaluate(() => !document.activeElement!.closest(".notes-editor")));
    assert.ok(await page.locator(".paper.tab").isVisible());
    await page.locator('.pane [role="tab"]', { hasText: "Notes" }).click({ button: "middle" });
    await page.waitForSelector(".paper", { state: "hidden" });
    await type(notes);
    await page.waitForSelector(".paper:not(.tab) .cm-focused");
  });
  await t.test("the keys do what they should to the text", async () => {
    // "|" is where the cursor is before and after.
    for (const [before, keys, want] of [
      ["- one|", ["Enter", "*two"], "- one\n- two|"],
      ["1. one|\n2. three", ["Enter", "*two"], "1. one\n2. two|\n3. three"],
      ["- [x] one|", ["Enter", "*two"], "- [x] one\n- [ ] two|"],
      ["- one\n- |", ["Enter", "*text"], "- one\n\ntext|"],
      ["1. one\n2. two|\n3. three", ["Tab"], "1. one\n   1. two|\n2. three"],
      ["- one\n  - two|", ["Shift+Tab"], "- one\n- two|"],
      ["> one\n> |", ["Enter", "*mine"], "> one\n\nmine|"],
      ["|", ["*```c", "Enter", "*int x;"], "```c\nint x;|\n```"],
      ["- one|", ["Home", "*x"], "- x|one"],
      ["a wo|rd b", ["Control+b"], "a **wo|rd** b"],
      ["- [ ] one|", ["Alt+x"], "- [x] one|"],
      ["- one|\n- two\n  - deep", ["Alt+ArrowDown"], "- two\n  - deep\n- one|"],
      ["1. one|\n2. two", ["Enter", "Control+z"], "1. one|\n2. two"],
    ] as [string, string[], string][]) {
      await (
        await view(page)
      ).evaluate((v, t) => {
        v.dispatch({ changes: { from: 0, to: v.state.doc.length, insert: t.replace("|", "") } });
        v.dispatch({ selection: { anchor: t.indexOf("|") } });
        v.focus();
      }, before);
      await page.waitForTimeout(20);
      await type(...keys);
      assert.equal(
        await (
          await view(page)
        ).evaluate((v) => {
          const t = v.state.doc.toString();
          const at = v.state.selection.main.head;
          return t.slice(0, at) + "|" + t.slice(at);
        }),
        want,
        `${before} then ${keys}`,
      );
    }
  });
  await t.test("it is drawn, not shown as signs, and nothing in it can run", async () => {
    await (
      await view(page)
    ).evaluate((v) => {
      v.dispatch({
        changes: {
          from: 0,
          to: v.state.doc.length,
          insert:
            "# Title\n\n**bold** and $x^2$ and [main.c](main.c)\n\n| a <img src=x onerror=alert(1)> |\n| - |\n| [x](javascript:alert(1)) |\n\n- [ ] do it\n\n```c\nint x;\n```\n\nend",
        },
        selection: { anchor: 0 },
      });
      v.dispatch({ selection: { anchor: v.state.doc.length } });
    });
    await page.waitForSelector(".tex-in .katex");
    assert.equal(await page.locator(".cm-line.h1").innerText(), "Title");
    assert.equal(await page.locator(".strong").innerText(), "bold");
    await page.waitForSelector(".cm-line.code [style*=color]");
    assert.equal(await page.locator(".table img, .table a[href^=javascript]").count(), 0);
    await page.locator('.check[role="checkbox"]').click();
    assert.match(await doc(), /- \[x\] do it/);
    await type("Control+Home");
    assert.equal(await page.locator(".cm-line.h1").innerText(), "# Title");
  });
  await t.test("a passage of code is added without moving the cursor, takes a thought, and leads back", async () => {
    await (await view(page)).evaluate((v) => v.dispatch({ changes: { from: 0, to: v.state.doc.length } }));
    await type("Escape", "Control+b");
    await page.locator(".row", { hasText: "main.c" }).dblclick();
    await page.locator(".view-line").nth(1).click();
    await type("Home", "Shift+ArrowDown", "Shift+ArrowDown", "Shift+ArrowDown", "Control+Shift+C");
    await page.waitForSelector(".toast input");
    assert.ok(await page.evaluate(() => document.activeElement!.closest(".monaco-editor")));
    await type("Alt+Enter", "*It doubles.", "Enter");
    const want = "```c\nint twice(int x) {\n    return 2 * x;\n}\n```\n[main.c:2–4](main.c#L2-L4)\n\nIt doubles.";
    await until("the capture on disk", () => read(w.file).trim() === want);
    assert.ok(await page.evaluate(() => document.activeElement!.closest(".monaco-editor")));
    await page.locator(".view-line").first().click();
    await type("Control+Home", "*// new\n", notes);
    await page.waitForSelector(".notes-editor.cm-focused");
    await page.locator(".chip", { hasText: "main.c" }).click();
    await until("the code, where it is now", () =>
      page.evaluate(() => document.querySelector(".monaco-editor .active-line-number")?.textContent === "6"),
    );
    await page.locator(".view-line").first().click();
    await type("Home", "Shift+End", "Control+Shift+C");
    await until("the second capture", () => read(w.file).includes("// new"));
    await page.locator(".toast button", { hasText: "Undo" }).last().click();
    await until("it to be taken back", () => read(w.file).trim() === want);
  });
  await t.test("two windows, another program and a dead connection: every word is kept", async () => {
    const two = await a.context.newPage();
    // Its files come late. By then somebody is writing here, and the code must not take the keyboard away.
    await d.api("PATCH", "/workspaces/" + w.id, { side: "code" });
    // That the notes are open here is written down a moment after they were opened.
    const open = async () => (await d.api("GET", "/workspaces/" + w.id)).data.sizes?.notes === 1;
    for (let i = 0; !(await open()); i++) {
      assert.ok(i < 200, "the desk knows that the notes are open");
      await page.waitForTimeout(25);
    }
    await two.route("**/tree", async (r) => {
      await new Promise((done) => setTimeout(done, 1500));
      await r.continue();
    });
    await two.goto(`${d.base}/#/w/${w.id}`);
    await two.waitForSelector(".notes-editor .cm-line");
    await until("the same notes", async () => (await doc(two)) === (await doc()));
    for (const p of [page, two])
      await (
        await view(p)
      ).evaluate((v) => {
        v.dispatch({ selection: { anchor: v.state.doc.length } });
        v.focus();
      });
    await two.keyboard.press("Control+Home");
    await two.keyboard.press("Enter");
    await two.keyboard.press("ArrowUp");
    await two.keyboard.type("From ");
    await two.waitForSelector(".view-line");
    await two.waitForTimeout(600);
    await two.keyboard.type("two.");
    await page.keyboard.type("From one.");
    await until(
      "both in both",
      async () => {
        const x = await doc();
        return x.includes("From one.") && x.includes("From two.") && x === (await doc(two)) && x === read(w.file);
      },
      undefined,
      async () => ({ one: await doc(), two: await doc(two), file: read(w.file) }),
    );
    await two.close();
    await page.route("**/file/notes.md*", (r) => r.abort());
    await page.keyboard.type(" Undelivered.");
    await page.waitForSelector(".paper .say:not(:empty)");
    writeFileSync(w.file, "Outside.\n\n" + read(w.file));
    await page.reload();
    await page.unroute("**/file/notes.md*");
    await until(
      "both on disk",
      () => read(w.file).startsWith("Outside.") && read(w.file).includes(" Undelivered."),
      9000,
    );
  });
  await t.test("a pasted picture is a file, and all notes lead to their place", async () => {
    await page.locator(".notes-editor .cm-content").click();
    await type("Control+End");
    await page.evaluate(async () => {
      const c = document.createElement("canvas");
      const b: Blob = await new Promise((r) => c.toBlob((x) => r(x!)));
      const t = new DataTransfer();
      t.items.add(new File([b], "image.png", { type: "image/png" }));
      document
        .querySelector(".cm-content")!
        .dispatchEvent(new ClipboardEvent("paste", { clipboardData: t, bubbles: true, cancelable: true }));
    });
    await until(
      "the picture",
      () =>
        /!\[\]\(notes\/[\d-]+\.png\)/.test(read(w.file)) &&
        readdirSync(join(d.home, "workspaces", w.id, "notes")).length === 1,
    );
    await type("Alt+Shift+N");
    await page.waitForSelector("section .block");
    await type("*undelivered");
    await until("one that matches", async () => (await page.locator("section").count()) === 1);
    await type("ArrowDown", "ArrowDown", "Enter");
    await page.waitForSelector(".notes-editor.cm-focused");
    assert.match(
      await (await view(page)).evaluate((v) => v.state.doc.lineAt(v.state.selection.main.head).text),
      /Undelivered/,
    );
  });
  assert.deepEqual(
    a.errors.filter((e) => !/ERR_FAILED|409|frame/.test(e)),
    [],
  );
});
test("in all notes a picture on a line of its own is one", { timeout: 40_000 * patience }, async () => {
  const w = await make("Pictures", "![First](pictures/a.svg)\n\nand ![second](pictures/b.svg)\n[main.c](main.c)\n");
  const text = '<svg xmlns="http://www.w3.org/2000/svg" width="9" height="9"/>';
  for (const f of ["a", "b"]) await d.api("PUT", `/workspaces/${w.id}/file/pictures/${f}.svg`, { text });
  const { browser, page, go } = await openApp(d);
  try {
    page.setDefaultTimeout(6000 * patience);
    await go("#/notes");
    const own = page.locator("section", { has: page.getByRole("button", { name: "Pictures", exact: true }) });
    const pictures = own.locator('.prose img[src*="pictures/"]');
    await pictures.nth(1).waitFor({ state: "attached" });
    assert.deepEqual(await pictures.evaluateAll((l) => l.map((e) => e.getAttribute("alt"))), ["First", "second"]);
    assert.equal(await own.locator(".prose .chip", { hasText: "main.c" }).count(), 1);
  } finally {
    await browser.close();
  }
});

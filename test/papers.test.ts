import assert from "node:assert/strict";
import { rmSync } from "node:fs";
import { createServer, type Server } from "node:http";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { fits } from "../server/modules/library/finding.ts";
import type { Box } from "../shared/cut.ts";
import { entryOf, joined, sentenceAt, type Paper } from "../shared/papers.ts";
import { type Desk, openApp, patience, shown, startDesk } from "./lib/desk.ts";
import { makePdf, type Leaf } from "./lib/pdf.ts";
import { scratch as folder } from "./lib/scratch.ts";

/* ── Papers of our own ──────────────────────────────────────────────────────────────────────────
   Set in Courier, where every letter is six points wide, so that a line can be made to end where its column does. */

type Lines = Leaf["lines"];
/** A line that fills its column: its first gaps are wider by what is missing. */
const full = (s: string, n: number) => {
  let more = n - s.length;
  return s.replace(/ /g, (gap) => (more-- > 0 ? "  " : gap));
};
const para = (x: number, y: number, n: number, ...lines: string[]): Lines =>
  lines.map((s, i) => [x, y - i * 12, 10, i === lines.length - 1 && s.endsWith(".") ? s : full(s, n), "F2"]);
const filler = [
  "Every request is rounded up and gets a word before it.",
  "The word says how large the block is and if it is free.",
  "Two free blocks that touch each other become one block.",
  "So a long program does not end with crumbs everywhere.",
];
const text = (y: number) => para(60, y, 58, ...filler);
const box = (x: number, y: number, w: number, h: number) => `0.2 g ${x} ${y} ${w} ${h} re f 0 g\n`;
const rule = (x: number, y: number, w: number) => `0.8 w ${x} ${y} m ${x + w} ${y} l S\n`;

/** One column, numbered references, and a link in the file only where the test says so. */
const numbered = makePdf(
  [
    {
      lines: [
        [60, 600, 20, "A Small Paper on Blocks", "F3"],
        [60, 566, 14, "1 Introduction", "F3"],
        ...para(
          60,
          540,
          58,
          "The free blocks are kept in a list, as shown in [1].",
          "Later work has made this faster [2, 3] and safer [4-6].",
          "Figure 1 shows the block and Table 1 what it costs now.",
          "The bound in Eq. (1) is proven in Section 2 with care.",
          "It holds by Theorem 1 for x[1] and for t = [1, 2] also.",
          "Figure 7 is not in this paper, and neither is [77] here.",
        ),
        ...text(440),
        ...text(380),
      ],
    },
    {
      paint: box(120, 400, 230, 110) + rule(100, 262, 260) + rule(100, 214, 260),
      lines: [
        ...text(600),
        [150, 380, 9, "Figure 1: A block, with its header before it."],
        ...text(345),
        [130, 272, 9, "Table 1. What it costs on two machines."],
        [110, 248, 9, "machine"],
        [220, 248, 9, "bytes"],
        [300, 248, 9, "ms"],
        [110, 234, 9, "old"],
        [220, 234, 9, "16"],
        [300, 234, 9, "4.1"],
        [110, 220, 9, "new"],
        [220, 220, 9, "8"],
        [300, 220, 9, "1.3"],
        ...text(185),
      ],
    },
    {
      lines: [
        [60, 600, 14, "2 The bound", "F3"],
        ...text(575),
        [200, 500, 10, "s = n + h", "F4"],
        [390, 500, 10, "(1)", "F2"],
        ...text(465),
        [60, 395, 10, "Theorem 1.", "F3"],
        [118, 395, 10, "Every block of n bytes needs at least n plus h of", "F4"],
        [60, 383, 10, "them, and no list of blocks can do with less.", "F4"],
        ...text(350),
      ],
    },
    {
      lines: [
        [60, 600, 14, "4 References", "F3"],
        ...(
          [
            [
              "[1] A. Example and B. Sample. Lists of free blocks in small",
              "machines. Journal of Storage, 4(2):11-19, 1987.",
            ],
            ["[2] Carla Writer. Faster lists for larger heaps. arXiv", "preprint arXiv:2101.00001, 2021."],
            ["[3] D. Nobody. A report that was never kept anywhere.", "Technical report, 1979."],
            ["[4] E. Printer. Heaps that are safe by themselves.", "In Proceedings of Heaps, pages 1-9, 2004."],
            [
              "[5] F. Careful. What becomes of a block that is freed",
              "twice. ACM Letters, 2009. doi:10.1145/12345.67890.",
            ],
            ["[6] G. Quiet. On memory that nobody asks for any more.", "In Proceedings of Heaps, pages 10-19, 2005."],
          ] as const
        ).flatMap(([a, b], i): Lines => [
          [60, 570 - i * 32, 10, a],
          [78, 558 - i * 32, 10, b],
        ]),
      ],
    },
  ],
  { title: "A Small Paper on Blocks" },
);

/** Names and years. The links of this file lead to the entry after the one that they mean, as those of many files do. */
const named = makePdf(
  [
    {
      lines: [
        [60, 600, 20, "Names Instead of Numbers", "F3"],
        ...para(
          60,
          560,
          58,
          "It was found long ago (Example and Sample, 1987) here.",
          "As Writer (2021) says, lists can be faster than that.",
          "Nobody has asked Printer et al. (2004) about it so far.",
        ),
        ...text(500),
        ...text(440),
      ],
      links: [
        [60 + 6 * 26, 560, 150, [2, 548]],
        [60 + 6 * 7, 548, 80, [2, 516]],
        [60 + 6 * 20, 536, 120, [2, 484]],
      ],
    },
    {
      lines: [
        [60, 600, 14, "References", "F3"],
        ...(
          [
            [
              "Example, A. and Sample, B. Lists of free blocks in small",
              "machines. Journal of Storage, 4(2):11-19, 1987.",
            ],
            ["Nobody, D. A report that was never kept anywhere.", "Technical report, 1979."],
            [
              "Printer, E., Plate, F., and Page, G. Heaps that are safe by",
              "themselves. In Proceedings of Heaps, 2004.",
            ],
            ["Writer, C. Faster lists for larger heaps. arXiv", "preprint arXiv:2101.00001, 2021."],
          ] as const
        ).flatMap(([a, b], i): Lines => [
          [60, 570 - i * 32, 10, a],
          [78, 558 - i * 32, 10, b],
        ]),
      ],
    },
  ],
  { title: "Names Instead of Numbers" },
);

/** Two columns: a figure over both of them, one within the left, and a caption that has lost its figure. */
const half = (x: number, y: number, k: number) =>
  Array.from({ length: k }, (_, i): Lines[number] => [
    x,
    y - i * 12,
    10,
    full(
      ["The block says how large it is", "and what stands right before it", "and so the list goes on and on"][i % 3],
      31,
    ),
    "F2",
  ]);
const columns = makePdf(
  [
    {
      paint: box(70, 520, 330, 80) + box(50, 290, 150, 90),
      lines: [
        [90, 500, 9, "Figure 1: A picture that is as wide as both of the columns are."],
        ...half(40, 470, 5),
        [45, 274, 9, "Figure 2: One in the left column."],
        ...half(40, 250, 8),
        ...half(246, 470, 26),
      ],
    },
    {
      lines: [
        ...para(
          40,
          600,
          31,
          "As Figure 1 shows and also",
          "as Figure 2 shows, and even",
          "Figure 3 which is not there",
        ),
        ...half(40, 564, 10),
        [45, 400, 9, "Figure 3: Its picture stands elsewhere."],
        ...half(40, 380, 10),
        ...half(246, 600, 30),
      ],
    },
  ],
  { title: "Two Columns" },
);
/** A page that is a picture, as a scanner leaves it. */
const scan = makePdf([{ lines: [], paint: box(60, 60, 340, 500) }], { title: "A Scan" });

/* ── A desk, and a web that answers as the three do ─────────────────────────────────────────── */

let d: Desk;
let web: Server;
const scratch = folder("ocsr-papers");
const asked: string[] = [];
let silent = false;
const send = async (pdf: Buffer) => {
  const r = await fetch(`${d.base}/api/library?name=a.pdf`, {
    method: "POST",
    headers: { Authorization: "Bearer " + d.key },
    body: new Uint8Array(pdf),
  });
  return ((await r.json()) as { id: string }).id;
};
const read = async (id: string): Promise<Paper> => (await d.api("GET", `/library/${id}/paper`)).data;
const cut = async (id: string, p: Paper, name: string): Promise<Box | null> =>
  (await d.api("GET", `/library/${id}/cut/${p.things.findIndex((t) => t.name === name)}`)).data.box;
/** What each of the words on a page points to, by name. The text is the one that the desk itself keeps of the page. */
const told = async (id: string, p: Paper, page: number) => {
  const out: [string, string][] = [];
  const { DatabaseSync } = await import("node:sqlite");
  const db = new DatabaseSync(join(scratch, "cache/library/index.db"), { readOnly: true });
  const { text } = db.prepare("select text from pages where book=? and page=?").get(id, page) as { text: string };
  db.close();
  for (const x of p.points[page] ?? [])
    out.push([
      text.slice(x.at, x.end).replace(/\s+/g, " "),
      x.cites
        ? x.cites.map((c) => p.entries[c].label ?? p.entries[c].authors?.split(",")[0]).join(" ")
        : p.things[x.thing!].name,
    ]);
  return out;
};
before(async () => {
  web = createServer((q, s) => {
    const u = decodeURIComponent(q.url!);
    asked.push(u);
    if (silent) return void s.writeHead(429).end();
    s.setHeader("Content-Type", u.startsWith("/export") ? "application/atom+xml" : "application/json");
    const atom = (...l: [string, string, string][]) =>
      `<feed>${l.map(([n, t, a]) => `<entry><id>http://arxiv.org/abs/${n}v2</id><title>${t}</title><author><name>${a}</name></author></entry>`).join("")}</feed>`;
    if (u.startsWith("/export.arxiv.org"))
      return void s.end(
        /safe by/.test(u)
          ? // The same words in other titles, and the same title by somebody else.
            atom(
              ["1111.00001", "Heaps that are safe by themselves and others", "E. Printer"],
              ["1111.00002", "Heaps that are safe by themselves", "Z. Stranger"],
              ["1111.00003", "Heaps That Are Safe  by Themselves", "Emil Printer"],
            )
          : atom(),
      );
    if (u.startsWith("/api.semanticscholar.org"))
      return void s.writeHead(/free blocks/.test(u) ? 200 : 404).end(
        JSON.stringify({
          data: [
            {
              title: "Lists of Free Blocks in Small Machines",
              authors: [{ name: "A. Example" }, { name: "B. Sample" }],
              externalIds: { DOI: "10.1000/blocks" },
            },
          ],
        }),
      );
    s.end(JSON.stringify({ message: { items: [{ title: ["Something else"], author: [], DOI: "10.1/x" }] } }));
  });
  await new Promise<void>((r) => web.listen(0, "127.0.0.1", r));
  const { port } = web.address() as { port: number };
  d = await startDesk({
    env: {
      HOME: scratch,
      OCSR_CACHE: join(scratch, "cache"),
      OCSR_ALLOW_PRIVATE: "1",
      OCSR_PAPERS: `http://127.0.0.1:${port}`,
    },
  });
});
after(async () => {
  web.close();
  await d.stop();
  rmSync(scratch, { recursive: true, force: true });
});

test("an entry is taken apart, whatever its style, and one that fits none stays whole", () => {
  const said = (s: string) => {
    const { authors, title, year } = entryOf(s);
    return [authors, title, year];
  };
  assert.deepEqual(
    said(
      "Jimmy Lei Ba, Jamie Ryan Kiros, and Geoffrey E Hinton. Layer normalization. arXiv preprint arXiv:1607.06450, 2016.",
    ),
    ["Jimmy Lei Ba, Jamie Ryan Kiros, and Geoffrey E Hinton", "Layer normalization", "2016"],
  );
  assert.deepEqual(
    said("Ba, J. L., Kiros, J. R., and Hinton, G. E. Layer normalization. arXiv preprint arXiv:1607.06450, 2016."),
    ["Ba, J. L., Kiros, J. R., and Hinton, G. E", "Layer normalization", "2016"],
  );
  assert.deepEqual(
    said(
      "Ashish Vaswani, Noam Shazeer, et al. 2017. Attention is all you need. In Advances in Neural Processing, pages 1-9.",
    ),
    ["Ashish Vaswani, Noam Shazeer, et al", "Attention is all you need", "2017"],
  );
  assert.deepEqual(said("K. He and X. Zhang, “Deep residual learning,” in Proc. CVPR, 2016, pp. 770–778."), [
    "K. He and X. Zhang",
    "Deep residual learning",
    "2016",
  ]);
  assert.equal(entryOf("J. Ba. Layer normalization. arXiv:1607.06450, 2016.").arxiv, "1607.06450");
  assert.equal(entryOf("S. Someone. A thing. doi:10.1145/3065386.").doi, "10.1145/3065386");
  assert.equal(entryOf("Personal communication").title, undefined);
  // A word that the end of a line has split is whole again, and an accent sits on its letter.
  assert.equal(joined(["Improving gene-", "ralization by G¨ulc¸ehre"]), "Improving generalization by Gülçehre");
  assert.equal(joined(["a state-of-the-", "art model"], "the state-of-the-art"), "a state-of-the-art model");
});

test("a sentence does not end at an abbreviation", () => {
  const t = "It works. As Fig. 3 shows, e.g. in [13], blocks (see Sec. 2) are small. Next one.";
  const at = t.indexOf("[13]");
  assert.equal(t.slice(...sentenceAt(t, at, at + 4)), "As Fig. 3 shows, e.g. in [13], blocks (see Sec. 2) are small.");
});

test("the words of a paper without a single link point to its references, figures, formulas and sections", async () => {
  const id = await send(numbered);
  const p = await read(id);
  assert.deepEqual(
    p.entries.map((e) => [e.label, e.title, e.year]),
    [
      ["1", "Lists of free blocks in small machines", "1987"],
      ["2", "Faster lists for larger heaps", "2021"],
      ["3", "A report that was never kept anywhere", "1979"],
      ["4", "Heaps that are safe by themselves", "2004"],
      ["5", "What becomes of a block that is freed twice", "2009"],
      ["6", "On memory that nobody asks for any more", "2005"],
    ],
  );
  assert.equal(p.entries[1].arxiv, "2101.00001");
  // Not to x[1], nor to an interval, nor to what is not there.
  assert.deepEqual(await told(id, p, 1), [
    ["[1]", "1"],
    ["[2, 3]", "2 3"],
    ["[4-6]", "4 5 6"],
    ["Figure 1", "Figure 1"],
    ["Table 1", "Table 1"],
    ["Eq. (1)", "Equation 1"],
    ["Section 2", "2 The bound"],
    ["Theorem 1", "Theorem 1"],
  ]);
  assert.deepEqual(await told(id, p, 2), [], "a caption does not point to itself");
  const of = (name: string) => p.things.find((t) => t.name === name)!;
  assert.equal(of("Figure 1").text, "A block, with its header before it.");
  assert.match(of("2 The bound").text!, /^Every request is rounded up and gets a word before it\./);
  const near = (a: number[], b: number[]) =>
    assert.ok(
      a.every((v, i) => Math.abs(v - b[i]) <= 3),
      `${a.map(Math.round)} is not ${b}`,
    );
  near((await cut(id, p, "Figure 1"))!, [120, 400, 350, 510]);
  near((await cut(id, p, "Table 1"))!, [100, 213, 360, 263]);
  // A formula comes with two lines on either side, a theorem to its end.
  const [, low, , top] = (await cut(id, p, "Equation 1"))!;
  assert.ok(low < 455 && low > 445 && top > 545 && top < 565, `${low} to ${top}`);
  near((await cut(id, p, "Theorem 1"))!, [60, 380, 408, 403]);
  assert.equal((await d.api("GET", `/library/${id}/cut/999`)).status, 404);
});

test("where the links of a file lead to the entry beside the one they mean, the names decide", async () => {
  const id = await send(named);
  const p = await read(id);
  assert.equal(p.entries.length, 4);
  assert.deepEqual(await told(id, p, 1), [
    ["Example and Sample, 1987", "Example"],
    ["Writer (2021)", "Writer"],
    ["Printer et al. (2004)", "Printer"],
  ]);
});

test("in two columns every caption gets its own figure, and one without a figure gets none", async () => {
  const id = await send(columns);
  const p = await read(id);
  const near = (a: Box | null, b: number[]) =>
    assert.ok(
      a?.every((v, i) => Math.abs(v - b[i]) <= 3),
      `${a?.map(Math.round)} is not ${b}`,
    );
  near(await cut(id, p, "Figure 1"), [70, 520, 400, 600]);
  near(await cut(id, p, "Figure 2"), [50, 290, 200, 380]);
  assert.equal(await cut(id, p, "Figure 3"), null);
});

test("pages that are pictures have nothing that points anywhere", async () => {
  assert.deepEqual(await read(await send(scan)), { entries: [], things: [], points: {} });
});

test("a cited paper is the one with this title by one of these people, or none", async () => {
  const e = { text: "E. Printer. Heaps that are safe by themselves. 2004", title: "Heaps that are safe by themselves" };
  assert.ok(fits(e, { title: "Heaps That Are Safe by Themselves.", authors: ["Emil Printer"] }));
  assert.ok(!fits(e, { title: "Heaps that are safe by themselves", authors: ["Z. Stranger"] }));
  assert.ok(!fits(e, { title: "Heaps that are safe", authors: ["Emil Printer"] }));
  const id = await send(numbered);
  const find = async (label: string) => (await d.api("POST", `/library/${id}/cited/${+label - 1}`)) as any;
  asked.length = 0;
  // What an entry says itself needs nobody.
  assert.equal((await find("2")).data.url, "https://arxiv.org/abs/2101.00001");
  assert.equal(asked.length, 0);
  const four = (await find("4")).data;
  assert.deepEqual([four.url, four.paper], ["https://arxiv.org/abs/1111.00003", true]);
  const one = (await find("1")).data;
  assert.deepEqual([one.url, one.paper], ["https://doi.org/10.1000/blocks", false], "only its publisher has it");
  assert.equal((await find("3")).data, null);
  const n = asked.length;
  await find("3");
  await find("4");
  assert.equal(asked.length, n, "each is asked for once");
  // Nothing but titles goes out.
  assert.ok(!asked.some((u) => /Small Paper|A Small/.test(u)));
  assert.deepEqual(
    (await d.api("GET", "/library/" + id)).data.cited.map((c: any) => c.entry),
    [3, 0, 1],
    "the latest first",
  );
  silent = true;
  const no = await find("6");
  assert.equal(no.status, 502);
  assert.equal(no.data.error, "Neither arXiv nor Semantic Scholar nor Crossref answers now.");
  silent = false;
  assert.equal((await find("6")).data, null, "and it is asked again when they do");
  // A paper that is on the shelf already is opened from there.
  const own = await send(makePdf([{ lines: text(500) }], { title: "On memory that nobody asks for any more" }));
  assert.equal((await find("6")).data.id, own);
  assert.equal((await d.api("POST", `/library/${id}/cited/99`)).status, 404);
});

test(
  "reading: a card beside the sentence, a figure kept in view, and the way back",
  { timeout: 60_000 * patience },
  async () => {
    const id = await send(numbered);
    await send(makePdf([{ lines: text(500) }], { title: "On memory that nobody asks for any more" }));
    const ws = (
      await d.api("POST", "/workspaces", {
        name: "Papers",
        sources: [{ id: "s", kind: "pdf", ref: id, title: "x", at: { page: 1 } }],
      })
    ).data.id;
    await d.api("PATCH", "/prefs", { ask: { using: "claude" } });
    const a = await openApp(d, { width: 1400, height: 860, theme: "dark" });
    const p = a.page;
    const card = p.locator(".card.there");
    const words = (s: string) => p.locator(`.spot[aria-label="${s}"] i`).first();
    /** The pointer goes there as a hand does, and comes to rest. */
    const rest = async (s: string) => {
      const b = (await words(s).boundingBox())!;
      await p.mouse.move(b.x - 30, b.y - 60);
      await p.mouse.move(b.x + b.width / 2, b.y + b.height / 2, { steps: 4 });
    };
    const gone = () => card.waitFor({ state: "detached" });
    try {
      await a.go("#/w/" + ws);
      await words("[1]").waitFor();
      // Who only passes by opens nothing.
      const b = (await words("[1]").boundingBox())!;
      for (let i = -4; i < 5; i++) {
        await p.mouse.move(b.x + i * 30, b.y + 5);
        await p.waitForTimeout(40);
      }
      await p.waitForTimeout(400);
      assert.equal(await card.count(), 0);
      // Nor do words that come to a pointer at rest, as when the page is scrolled.
      await p.mouse.move(b.x + 6, b.y + 6 - 100);
      await p.waitForTimeout(50);
      await p.locator(".reader .scroll").evaluate((e) => (e.scrollTop += 100));
      await p.waitForTimeout(450);
      assert.equal(await card.count(), 0);
      await p.locator(".reader .scroll").evaluate((e) => (e.scrollTop -= 100));
      await rest("[1]");
      await card.waitFor();
      assert.match(await card.innerText(), /Lists of free blocks in small machines\s+A\. Example and B\. Sample/);
      // It stays when the pointer goes over to it, and leaves the sentence free.
      const c = (await card.boundingBox())!;
      assert.ok(c.y >= b.y + b.height || c.y + c.height <= b.y, "beside the sentence");
      await p.mouse.move(c.x + 40, c.y + 20, { steps: 12 });
      await p.waitForTimeout(500);
      assert.equal(await card.count(), 1);
      await p.mouse.move(c.x + c.width / 2, c.y + c.height + 120, { steps: 4 });
      await gone();
      // Several at once, each with a button of its own. What nobody knows can be looked for.
      await words("[2, 3]").click();
      await card.waitFor();
      assert.equal(await card.getByRole("button", { name: "Open" }).count(), 2);
      await card.getByRole("button", { name: "Open" }).nth(1).click();
      await card.getByText("Not found on arXiv").waitFor();
      assert.equal(await card.getByRole("button", { name: "Search the web" }).count(), 1);
      await p.keyboard.press("Escape");
      await gone();
      // A figure, cut out of its page: the painted block fills the picture.
      await rest("Figure 1");
      await card.locator("canvas.drawn").waitFor();
      const ink = await p.evaluate(() => {
        const c = document.querySelector<HTMLCanvasElement>(".card canvas")!;
        const g = new OffscreenCanvas(c.width, c.height).getContext("2d")!;
        g.drawImage(c, 0, 0);
        const { data } = g.getImageData(0, 0, c.width, c.height);
        const at = 4 * ((c.height >> 1) * c.width + (c.width >> 1));
        let n = 0;
        for (let i = 0; i < data.length; i += 4) n += Math.abs(data[i] - data[at]) < 9 ? 1 : 0;
        return data[at] > 30 ? n / (data.length / 4) : -1;
      });
      assert.ok(ink > 0.9, `the block fills ${ink} of the picture`);
      await card.getByRole("button", { name: "Keep in view" }).click();
      const pin = p.locator(".pinned");
      await pin.locator("canvas.drawn").waitFor();
      const at = async () => (await pin.boundingBox())!;
      const was = await at();
      await p.mouse.move(was.x + 60, was.y + 14);
      await p.mouse.down();
      await p.mouse.move(was.x - 90, was.y + 214, { steps: 5 });
      await p.mouse.up();
      const moved = await at();
      assert.ok(Math.abs(moved.x - was.x + 150) < 4 && Math.abs(moved.y - was.y - 200) < 4, "it goes with the hand");
      await pin.focus();
      await p.keyboard.press("Shift+ArrowRight");
      await p.waitForFunction(
        (w) => document.querySelector(".pinned")!.getBoundingClientRect().width > w + 10,
        moved.width,
      );
      // By the keys alone: to the first words, on to the next, into the card, and there.
      await p.locator(".reader .scroll").focus();
      await p.keyboard.press("Tab");
      await card.waitFor();
      assert.match(await card.innerText(), /Lists of free blocks/);
      for (let i = 0; i < 6; i++) await p.keyboard.press("ArrowRight");
      await p.locator('.card.there[aria-label="2 The bound"]').waitFor();
      await p.keyboard.press("ArrowRight");
      await p.locator('.card.there[aria-label="Theorem 1"]').waitFor();
      await p.keyboard.press("Enter");
      await p.keyboard.press("Tab");
      assert.equal(await p.evaluate(() => document.activeElement!.textContent!.trim()), "Go there");
      await p.keyboard.press("Enter");
      const page = (n: string) =>
        p.waitForFunction((n) => document.querySelector<HTMLInputElement>(".reader .tools input")!.value === n, n);
      await page("3");
      await p.getByRole("button", { name: "Back to page 1" }).last().waitFor();
      await p.keyboard.press("Alt+ArrowLeft");
      await page("1");
      // In the bibliography an entry says where it is cited.
      await p.keyboard.press("End");
      await words("[2]").waitFor();
      await rest("[2]");
      await p.locator(".card .place", { hasText: "Later work has made this faster [2, 3]" }).click();
      await page("1");
      // Opened again, with the window much narrower, the figure is still there and in sight.
      await p.waitForTimeout(700);
      await p.setViewportSize({ width: 700, height: 700 });
      await p.reload();
      await pin.locator("canvas.drawn").waitFor();
      const [w, r] = await p.evaluate(() =>
        [".pinned", ".reader"].map((s) => document.querySelector(s)!.getBoundingClientRect().toJSON()),
      );
      assert.ok(w.left >= r.left && w.right <= r.right && w.bottom <= r.bottom, "inside the pane");
      await words("[1]").click();
      await card.waitFor();
      const n = (await card.boundingBox())!;
      assert.ok(n.x >= r.left && n.x + n.width <= r.right, "the card too");
      await p.keyboard.press("Escape");
      await pin.hover();
      await pin.getByRole("button", { name: "Close" }).click();
      await pin.waitFor({ state: "detached" });
      // Whoever helps is told the sentence, and what it cites.
      let told: any;
      await p.route("**/api/ask/*", (q) => {
        if (q.request().method() !== "POST") return q.fulfill({ json: [] });
        told = q.request().postDataJSON();
        return q.fulfill({ body: `{"text":"It was the first."}\n{"done":true}\n` });
      });
      await words("[1]").click();
      await card.getByRole("button", { name: "Why is this cited here?" }).click();
      await shown(p, p.getByText("It was the first."));
      assert.equal(told.question, "Why is this cited here?");
      assert.match(
        told.parts.find((x: any) => x.kind === "passage").text,
        /^The free blocks are kept in a list, as shown in \[1\]\.\n\n\[1\] A\. Example and B\. Sample\. Lists/,
      );
      await p.keyboard.press("Escape");
      // One that is on the shelf stands beside this one, and is remembered with it.
      await words("[4-6]").click();
      await card.getByRole("button", { name: "Open" }).nth(2).click();
      await p.getByRole("tab", { name: "On memory that nobody asks for any more", selected: true }).waitFor();
      await p.getByRole("tab", { name: "A Small Paper on Blocks" }).click();
      await p.getByRole("button", { name: "How it is shown" }).click();
      await p.getByRole("menuitem", { name: "Cited" }).click();
      await p.getByText("Opened from here").waitFor();
      assert.deepEqual(a.errors, []);
    } finally {
      await a.browser.close();
    }
  },
);

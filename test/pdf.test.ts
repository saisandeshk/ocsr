import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { createServer, type Server } from "node:http";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { download, isPrivate } from "../server/modules/library/download.ts";
import {
  cited,
  findSection,
  fullOutline,
  pdfAddress,
  splitHeading,
  titleMatch,
  type Heading,
  type Line,
} from "../shared/pdf.ts";
import { headingAt, textOf, Words } from "../client/src/features/pdf/text.ts";
import { type Desk, openApp, patience, startDesk } from "./lib/desk.ts";
import { scratch as folder } from "./lib/scratch.ts";

/* ── A small, real PDF: lines of text, links between pages, and a password if asked ───────────── */

type Leaf = {
  lines: [x: number, y: number, size: number, text: string, font?: "F1" | "F2" | "F3"][];
  links?: [x: number, y: number, w: number, to: number | string][];
  paint?: string;
};
const rc4 = (key: Buffer, data: Buffer) => {
  const s = Array.from({ length: 256 }, (_, i) => i);
  const out = Buffer.alloc(data.length);
  for (let i = 0, j = 0; i < 256; i++) {
    j = (j + s[i] + key[i % key.length]) & 255;
    [s[i], s[j]] = [s[j], s[i]];
  }
  for (let k = 0, i = 0, j = 0; k < data.length; k++) {
    i = (i + 1) & 255;
    j = (j + s[i]) & 255;
    [s[i], s[j]] = [s[j], s[i]];
    out[k] = data[k] ^ s[(s[i] + s[j]) & 255];
  }
  return out;
};
const md5 = (...b: Buffer[]) => createHash("md5").update(Buffer.concat(b)).digest();
function makePdf(pages: Leaf[], o: { title?: string; password?: string } = {}): Buffer {
  const pad = Buffer.from("28BF4E5E4E758A4164004E56FFFA01082E2E00B6D0683E802F0CA9FE6453697A", "hex");
  const id = md5(Buffer.from(JSON.stringify(pages)));
  const pw = Buffer.concat([Buffer.from(o.password || ""), pad]).subarray(0, 32);
  const owner = rc4(md5(pw).subarray(0, 5), pw);
  const rights = Buffer.from([252, 255, 255, 255]);
  const key = md5(pw, owner, rights, id).subarray(0, 5);
  const seal = (n: number, b: Buffer) =>
    o.password ? rc4(md5(key, Buffer.from([n & 255, n >> 8, 0, 0, 0])).subarray(0, 10), b) : b;
  const text = (n: number, s: string) => `<${seal(n, Buffer.from(s, "latin1")).toString("hex")}>`;
  const out: Buffer[] = [Buffer.from("%PDF-1.4\n%\xe2\xe3\n", "latin1")];
  const at: number[] = [];
  let size = out[0].length;
  const put = (n: number, ...body: (string | Buffer)[]) => {
    const b = Buffer.concat(
      [`${n} 0 obj\n`, ...body, "\nendobj\n"].map((x) => (typeof x === "string" ? Buffer.from(x, "latin1") : x)),
    );
    at[n] = size;
    out.push(b);
    size += b.length;
  };
  const page = (i: number) => 10 + i * 2;
  put(1, "<</Type/Catalog/Pages 2 0 R>>");
  put(2, `<</Type/Pages/Count ${pages.length}/Kids[${pages.map((_, i) => page(i) + " 0 R").join(" ")}]>>`);
  [
    ["Helvetica", 3],
    ["Courier", 4],
    ["Helvetica-Bold", 5],
  ].forEach(([f, n]) => put(n as number, `<</Type/Font/Subtype/Type1/BaseFont/${f}/Encoding/WinAnsiEncoding>>`));
  put(6, o.title ? `<</Title ${text(6, o.title)}>>` : "<<>>");
  if (o.password)
    put(7, `<</Filter/Standard/V 1/R 2/P -4/O<${owner.toString("hex")}>/U<${rc4(key, pad).toString("hex")}>>>`);
  pages.forEach((p, i) => {
    const body =
      (p.paint || "") +
      p.lines
        .map(([x, y, s, t, f = "F1"]) => `BT /${f} ${s} Tf ${x} ${y} Td (${t.replace(/[\\()]/g, "\\$&")}) Tj ET`)
        .join("\n");
    const n = page(i) + 1;
    const data = seal(n, Buffer.from(body, "latin1"));
    const links = (p.links || []).map(
      ([x, y, w, to]) =>
        `<</Type/Annot/Subtype/Link/Border[0 0 0]/Rect[${x} ${y - 3} ${x + w} ${y + 11}]${typeof to === "number" ? `/Dest[${page(to - 1)} 0 R/XYZ 0 700 0]` : `/A<</S/URI/URI ${text(page(i), to)}>>`}>>`,
    );
    put(
      page(i),
      `<</Type/Page/Parent 2 0 R/MediaBox[0 0 468 648]/Resources<</Font<</F1 3 0 R/F2 4 0 R/F3 5 0 R>>>>/Contents ${n} 0 R/Annots[${links.join("")}]>>`,
    );
    put(n, `<</Length ${data.length}>>stream\n`, data, "\nendstream");
  });
  const list = Object.keys(at).map(Number);
  const refs = list.map((n) => `${n} 1\n${String(at[n]).padStart(10, "0")} 00000 n \n`).join("");
  return Buffer.concat([
    ...out,
    Buffer.from(
      `xref\n0 1\n0000000000 65535 f \n${refs}trailer\n<</Size ${Math.max(...list) + 1}/Root 1 0 R/Info 6 0 R/ID[<${id.toString("hex")}><${id.toString("hex")}>]${o.password ? "/Encrypt 7 0 R" : ""}>>\nstartxref\n${size}\n%%EOF`,
    ),
  ]);
}
/** Twelve pages: a title, a list, and ten pages numbered 1 to 10. It has no outline, so its headings must be read from the pages. */
const heads: Record<number, string> = {
  3: "1 Blocks",
  4: "1.1 Headers",
  6: "1.2 Free lists",
  8: "2 Coalescing",
  9: "2.1 Boundary tags",
  11: "2.2 Splitting",
};
const words = "a block of memory carries its size in a word before it and every request is rounded up to that".split(
  " ",
);
const book = (name: string) =>
  makePdf(
    Array.from({ length: 12 }, (_, i): Leaf => {
      const n = i + 1;
      if (n === 1)
        return {
          lines: [
            [60, 420, 26, name, "F3"],
            [60, 380, 12, "Ada Example"],
          ],
        };
      const lines: Leaf["lines"] = heads[n] ? [[60, 570, 16, heads[n], "F3"]] : [];
      for (let k = 0; k < 14; k++)
        lines.push([
          60,
          530 - k * 14,
          10,
          Array.from({ length: 13 }, (_, j) => words[(n * 7 + k * 5 + j) % words.length]).join(" "),
        ]);
      if (n === 4)
        lines.push(
          [60, 320, 10, "A free list makes alloca-"],
          [60, 306, 10, "tion quick, as the \x93first fit\x94 rule shows."],
          [48, 270, 8, "1"],
          [60, 270, 9, "struct block {", "F2"],
          [48, 259, 8, "2"],
          [60, 259, 9, "    size_t size;", "F2"],
          [48, 248, 8, "3"],
          [60, 248, 9, "    char data[];", "F2"],
          [48, 237, 8, "4"],
          [60, 237, 9, "};", "F2"],
        );
      if (n > 2) lines.push([230, 30, 9, String(n - 2)]);
      return {
        lines,
        links:
          n === 3
            ? [
                [60, 530, 200, 9],
                [60, 516, 200, "https://example.com/more"],
              ]
            : undefined,
      };
    }),
    { title: name },
  );

/* ── A desk of its own: no books of the owner's, its own cache, files served from this machine ── */

let d: Desk;
let site: Server;
let web = "";
let asked: string[] = [];
const scratch = folder("ocsr-pdf");
const shelf = join(scratch, "Shelf/Systems");
const send = async (name: string, data: Buffer) => {
  const r = await fetch(`${d.base}/api/library?name=${encodeURIComponent(name)}`, {
    method: "POST",
    headers: { Authorization: "Bearer " + d.key },
    body: new Uint8Array(data),
  });
  return { status: r.status, data: (await r.json()) as any };
};
before(async () => {
  mkdirSync(shelf, { recursive: true });
  d = await startDesk({ env: { HOME: scratch, OCSR_CACHE: join(scratch, "cache"), OCSR_ALLOW_PRIVATE: "1" } });
  site = createServer((q, s) => {
    asked.push(q.url!);
    if (q.url === "/moved") return void s.writeHead(302, { Location: "/files/paper.pdf" }).end();
    if (q.url === "/files/paper.pdf")
      return void s.writeHead(200, { "Content-Type": "application/pdf" }).end(book("Fetched Paper"));
    if (q.url === "/about")
      return void s
        .writeHead(200, { "Content-Type": "text/html" })
        .end(`<meta name="citation_pdf_url" content="/files/paper.pdf"><h1>About</h1>`);
    s.writeHead(q.url === "/plain" ? 200 : 404, { "Content-Type": "text/html" }).end("<h1>Hello</h1>");
  });
  await new Promise<void>((r) => site.listen(0, "127.0.0.1", r));
  web = `http://127.0.0.1:${(site.address() as any).port}`;
});
after(async () => {
  site.close();
  await d.stop();
  rmSync(scratch, { recursive: true, force: true });
});

test("a dropped PDF stands on the shelf once, whatever its file is called", async () => {
  const pdf = book("The Little Allocator");
  const a = await send("alloc-final (3).pdf", pdf);
  assert.equal(a.status, 200);
  assert.equal(a.data.title, "The Little Allocator");
  assert.equal(a.data.pages, 12);
  assert.equal((await send("copy.pdf", pdf)).data.id, a.data.id);
  assert.deepEqual(readdirSync(join(d.home, "library")), ["The Little Allocator.pdf"]);
  assert.equal((await d.api("GET", "/library")).data.books.length, 1);
  const part = await fetch(`${d.base}/api/library/${a.data.id}/file`, {
    headers: { Authorization: "Bearer " + d.key, Range: "bytes=0-4" },
  });
  assert.equal(part.status, 206);
  assert.equal(await part.text(), "%PDF-");
  const no = await send("notes.txt", Buffer.from("just words"));
  assert.equal(no.status, 415);
  assert.equal(no.data.error, "notes.txt is not a PDF.");
  assert.equal(readdirSync(join(d.home, "library")).length, 1);
  const cover = await fetch(`${d.base}/api/library/${a.data.id}/page/1`, {
    headers: { Authorization: "Bearer " + d.key },
  });
  assert.equal(cover.headers.get("content-type"), "image/webp");
  assert.equal((await d.api("GET", `/library/${a.data.id}/page/99`)).status, 404);
});
test("a PDF that says nothing about itself is called what its first page says, not what its file was called", async () => {
  const pdf = makePdf([
    {
      lines: [
        [500, 700, 28, "4"],
        [200, 640, 20, "The Abstraction: The Process"],
        [60, 560, 10, "In this chapter we discuss it."],
      ],
    },
  ]);
  const a = (await send("cpu-intro.pdf", pdf)).data;
  assert.equal(a.title, "The Abstraction: The Process");
  assert.ok(existsSync(join(d.home, "library", "The Abstraction The Process.pdf")));
  await d.api("DELETE", `/library/${a.id}`);
  const handout = makePdf([
    {
      lines: [
        [220, 640, 17, "15-213, Fall 20xx"],
        [180, 618, 17, "Data Lab: Manipulating Bits"],
        [120, 596, 17, "Assigned: Aug. 30, Due: Wed., Sept. 12, 11:59PM"],
        [60, 500, 10, "The purpose of this assignment is to become more familiar with bits."],
      ],
    },
  ]);
  const b = (await send("datalab.pdf", handout)).data;
  assert.equal(b.title, "Data Lab: Manipulating Bits", "without its term and its date");
  await d.api("DELETE", `/library/${b.id}`);
});
test("a citation finds its section, its printed page and its words", async () => {
  const { id } = (await d.api("GET", "/library/match?title=" + encodeURIComponent("The Little Allocator"))).data;
  const place = async (q: string) => (await d.api("GET", `/library/${id}/place?${q}`)).data;
  assert.equal((await place("section=2.1")).page, 9);
  assert.equal((await place("section=Free+lists")).page, 6);
  assert.equal((await place("page=7")).page, 9);
  assert.match((await place("section=7.7")).error, /no section “7.7”/);
  const info = (await d.api("GET", "/library/" + id)).data;
  assert.deepEqual(
    info.outline.map((h: Heading) => h.no),
    ["1", "1.1", "1.2", "2", "2.1", "2.2"],
  );
  assert.equal(info.labels[2], "1");
  const { hits } = (
    await d.api("GET", `/library/${id}/find?q=${encodeURIComponent('allocation quick, as the "first fit"')}`)
  ).data;
  assert.equal(hits.length, 1);
  assert.equal(hits[0].page, 4);
  assert.equal(hits[0].line.slice(...hits[0].in), "alloca- tion quick, as the “first fit”");
  assert.ok(
    (await d.api("GET", "/library/inside?q=first+fit")).data.some(
      (h: any) => h.page === 4 && h.heading === "1.1 Headers",
    ),
  );
  assert.equal((await d.api("GET", "/library/search?q=boundary")).data.heads[0].heading.no, "2.1");
});
test("a link is downloaded once, and a page that holds no PDF says so", async () => {
  const get = (path: string) => d.api("POST", "/library/fetch", { url: web + path });
  const one = await get("/moved");
  assert.equal(one.data.title, "Fetched Paper");
  const n = asked.length;
  assert.equal((await get("/moved")).data.id, one.data.id);
  assert.equal(asked.length, n);
  assert.equal((await get("/about")).data.id, one.data.id);
  const no = await get("/plain");
  assert.equal(no.status, 415);
  assert.equal(no.data.error, "That address gives a web page, not a PDF.");
  assert.equal((await get("/gone.pdf")).data.error, "Nothing is at that address.");
  assert.ok(!readdirSync(join(d.home, "library")).some((f) => f.startsWith(".part")));
  // This process has no leave to open private addresses, as the real server never has.
  await assert.rejects(
    download(web + "/files/paper.pdf", join(scratch, "x.pdf"), () => {}),
    /inside a private network/,
  );
  await assert.rejects(
    download("http://localhost:1/x.pdf", join(scratch, "x.pdf"), () => {}),
    /inside a private network/,
  );
  assert.ok(!existsSync(join(scratch, "x.pdf")));
  for (const ip of [
    "127.0.0.1",
    "10.1.2.3",
    "169.254.169.254",
    "192.168.1.1",
    "::1",
    "::ffff:10.0.0.1",
    "fd00::1",
    "100.100.1.1",
  ])
    assert.ok(isPrivate(ip), ip);
  for (const ip of ["8.8.8.8", "151.101.1.42", "2606:4700::1111"]) assert.ok(!isPrivate(ip), ip);
});
test("a locked file asks for its password, and a damaged one is named as such", async () => {
  const locked = (
    await send(
      "secret.pdf",
      makePdf([{ lines: [[60, 500, 12, "Sealed words"]] }], { title: "Sealed", password: "open sesame" }),
    )
  ).data;
  assert.equal(locked.locked, true);
  assert.match(locked.bad, /locked with a password/);
  assert.equal((await d.api("POST", `/library/${locked.id}/key`, { password: "wrong" })).status, 403);
  assert.equal((await d.api("POST", `/library/${locked.id}/key`, { password: "open sesame" })).status, 200);
  assert.equal((await d.api("GET", "/library/" + locked.id)).data.title, "Sealed");
  assert.equal((await d.api("GET", `/library/${locked.id}/find?q=sealed`)).data.hits.length, 1);
  const bad = (await send("broken.pdf", Buffer.concat([Buffer.from("%PDF-1.7\n"), Buffer.alloc(4000, 7)]))).data;
  assert.match(bad.bad, /damaged/);
  assert.equal((await d.api("GET", "/library/" + bad.id)).status, 200);
});
test("marks outlive the file, and a folder of books is read where it is", async () => {
  const pdf = book("A Shelved Book");
  const { id } = (await send("s.pdf", pdf)).data;
  const mark = { kind: "mark", from: [4, 0], to: [4, 9], text: "x", made: 1 };
  await d.api("PUT", `/library/${id}/marks/m1`, mark);
  await d.api("PATCH", "/library/" + id, { at: { page: 5, y: 0.25 } });
  assert.equal((await d.api("DELETE", "/library/" + id)).status, 200);
  assert.equal((await d.api("GET", `/library/${id}/file`)).status, 404);
  writeFileSync(join(shelf, "other-name.pdf"), pdf);
  assert.match(
    (await d.api("PUT", "/library/folders", { folders: [join(scratch, "nowhere")] })).data.error,
    /no folder/,
  );
  const { books } = (await d.api("PUT", "/library/folders", { folders: [join(scratch, "Shelf")] })).data;
  const b = books.find((b: any) => b.id === id);
  assert.equal(b.shelf, "Systems");
  assert.equal(b.at.page, 5);
  assert.equal((await d.api("GET", "/library/" + id)).data.marks[0].id, "m1");
  assert.match((await d.api("DELETE", "/library/" + id)).data.error, /Remove it there/);
});
test("titles, headings and addresses are read as people write them", () => {
  const cs = { title: "Computer Systems: A Programmer’s Perspective", aka: ["CSAPP"] };
  const os = { title: "Operating Systems Three Easy Pieces" };
  for (const t of ["CSAPP", "CS:APP", "Computer Systems: A Programmer's Perspective, 3rd edition", "Computer Systems"])
    assert.ok(titleMatch(t, cs) >= 0.75, t);
  assert.ok(titleMatch("OSTEP", os) >= 0.75);
  for (const t of ["K&R", "Operating Systems", "Systems"]) assert.ok(titleMatch(t, cs) < 0.75, t);
  assert.ok(titleMatch("K&R", { title: "The C Programming Language" }) >= 0.75);
  assert.ok(titleMatch("K&R", { title: "C Programming: A Modern Approach" }) < 0.75);
  // A wrong book is worse than none: a title inside another, one that goes on, the same name by someone else.
  const no: [string, string][] = [
    ["Systems Performance", "AI Systems Performance Engineering"],
    ["Deep Learning", "Deep Learning with PyTorch, Second Edition"],
    ["Introduction to Linear Algebra", "Introduction to Applied Linear Algebra: Vectors, Matrices, and Least Squares"],
    ["Introduction to Machine Learning", "Introduction to Machine Learning Systems"],
    ["Introduction to Algorithms", "Algorithms"],
  ];
  for (const [t, title] of no) assert.ok(titleMatch(t, { title }) < 0.75, t);
  const yes: [string, string][] = [
    ["Hands-On Machine Learning", "Hands-On Machine Learning with Scikit-Learn and PyTorch"],
    ["Reinforcement Learning", "Reinforcement Learning An Introduction"],
    ["Designing Data-Intensive Applications: The Big Ideas", "Designing Data-Intensive Applications"],
    ["Deep Learning with PyTorch", "Deep Learning with PyTorch, Second Edition"],
  ];
  for (const [t, title] of yes) assert.ok(titleMatch(t, { title }) >= 0.75, t);
  assert.deepEqual(cited("§§7.1–7.3, p. 671"), { section: "7.1", page: "671" });
  assert.deepEqual(cited("Ch. 5"), { section: "5", page: undefined });
  assert.deepEqual(cited("Appendix B.2, pp. xii–xiv"), { section: "B.2", page: "xii" });
  assert.deepEqual(splitHeading("Chapter 6: The Memory Hierarchy"), { no: "6", title: "The Memory Hierarchy" });
  const o = [
    { no: "9", title: "Virtual Memory", page: 1, y: 0, depth: 0 },
    { no: "9.8", title: "Memory Mapping", page: 2, y: 0, depth: 1 },
  ];
  assert.equal(findSection(o, "§9.8")?.page, 2);
  assert.equal(findSection(o, "Memory Mapping")?.page, 2);
  assert.equal(findSection(o, "9.80"), undefined);
  const to = (s: string) => pdfAddress(new URL(s))?.url;
  assert.equal(to("https://arxiv.org/abs/1706.03762v5"), "https://arxiv.org/pdf/1706.03762v5");
  assert.equal(to("https://github.com/a/b/blob/main/x.pdf"), "https://github.com/a/b/raw/main/x.pdf");
  assert.equal(to("https://arxiv.org/list/cs.LG/recent"), undefined);
  assert.equal(to("https://example.com/100%"), undefined);
  assert.equal(pdfAddress(new URL("https://example.com/100%.pdf"))?.title, "100%");
});

test("headings get the numbers that the file's outline leaves out", () => {
  const h = (depth: number, page: number, title: string, no?: string): Heading => ({ depth, page, title, no, y: 0.1 });
  const line = (y: number, size: number, text: string): Line => ({
    text,
    at: 0,
    end: text.length,
    x: 60,
    x2: 400,
    y,
    size,
    font: size > 10 ? "bold" : "text",
    spans: [],
  });
  const body = Array.from({ length: 20 }, (_, i) => line(600 - i * 14, 10, "words of the page that go on to its end"));
  // 2.1 fills page 1. 2.2 opens page 2 at its very top, and runs on over page 3 as a running head in the same type.
  const pages = [
    [line(700, 10.4, "2.1 Blocks"), ...body],
    [line(700, 10.4, "2.2 Lists"), ...body],
    [line(700, 10.4, "2.2 Lists"), ...body],
    [line(700, 10.4, "2.3 Trees"), ...body],
  ];
  const read = fullOutline([], pages, (_, y) => 1 - y / 800);
  assert.deepEqual(
    read.map((x) => [x.no, x.page]),
    [
      ["2.1", 1],
      ["2.2", 2],
      ["2.3", 4],
    ],
  );
  const own = [h(0, 1, "Preface"), h(0, 2, "Memory"), h(1, 2, "Blocks"), h(1, 3, "Lists"), h(1, 4, "Trees", "6.3")];
  own.push(h(0, 5, "Files", "7"), h(1, 5, "Notes"), h(1, 6, "Pages", "7.1"));
  assert.deepEqual(
    fullOutline(own, [], () => 0).map((x) => x.no),
    [undefined, "6", "6.1", "6.2", "6.3", "7", undefined, "7.1"],
  );
});
test("a point beside a line belongs to it, and one under a short column to that column", () => {
  const page = (lines: [x: number, y: number, text: string][]) =>
    new Words(
      lines.map(([x, y, str]) => ({
        str,
        transform: [10, 0, 0, 10, x, y],
        width: str.length * 5,
        height: 10,
        fontName: "f",
        hasEOL: true,
      })),
    );
  const view = { width: 600, height: 800, convertToPdfPoint: (x: number, y: number) => [x, 800 - y] } as any;
  const long = "every request is rounded up to a multiple of eight";
  const said = (w: Words, x: number, y: number) => {
    const i = w.at(x / 600, (800 - y) / 800, view).at;
    const r = w.rows.find((r) => i >= r.line.at && i <= r.line.end)!;
    return [r.line.text.trim(), i === r.line.end ? "end" : i === r.line.at ? "start" : "in"].join(": ");
  };
  // One column: a short listing under a wide paragraph.
  const one = page([
    [60, 700, long],
    [60, 688, long],
    [60, 650, "int a;"],
    [60, 638, "int b;"],
    [60, 626, "}"],
    [60, 590, long],
  ]);
  assert.equal(said(one, 280, 640), "int b;: end");
  assert.equal(said(one, 300, 627), "}: end");
  assert.equal(said(one, 20, 640), "int b;: start");
  // Two columns under a title that stands over both; the right one ends early.
  const left = Array.from({ length: 20 }, (_, i): [number, number, string] => [
    60,
    680 - i * 12,
    `left ${i} of the first column`,
  ]);
  const right = Array.from({ length: 5 }, (_, i): [number, number, string] => [
    320,
    680 - i * 12,
    `right ${i} of the second column`,
  ]);
  const two = page([
    [60, 730, "A title that stands over both of the columns, from the left edge to the right one"],
    ...left,
    ...right,
  ]);
  assert.equal(said(two, 330, 560), "right 4 of the second column: end");
  assert.equal(said(two, 215, 560), "left 10 of the first column: end");
  assert.equal(said(two, 400, 657), "right 2 of the second column: in");
  assert.equal(
    textOf([{ page: 1, words: one, from: one.text.indexOf("int a"), to: one.text.indexOf("}") + 1 }]).text,
    "int a;\nint b;\n}",
  );
});

test("a heading is found as a line of its own, not in a caption or a sentence that names it", () => {
  const page = (...lines: string[]) =>
    new Words(
      lines.map((str, i) => ({
        str,
        transform: [10, 0, 0, 10, 60, 700 - i * 12],
        width: str.length * 5,
        height: 10,
        fontName: "f",
        hasEOL: true,
      })),
    );
  const w = page(
    "Figure 2: (left) Scaled Dot-Product Attention. (right) Multi-Head Attention",
    "consists of several attention layers running in parallel.",
    "3.2.1 Scaled Dot-Product Attention",
    "We call our particular attention so. Multi-Head Attention comes next.",
    "3.2.2   Multi\u2013Head Attention",
    "Instead of performing a single attention function",
    "3.2.3 Applications of Attention in our",
    "Model",
    "Summary",
  );
  const line = (h: { no?: string; title: string }) => {
    const at = headingAt(w, h);
    return at < 0 ? at : w.text.slice(at).split("\n")[0];
  };
  assert.equal(line({ no: "3.2.1", title: "Scaled Dot-Product Attention" }), "3.2.1 Scaled Dot-Product Attention");
  assert.match(String(line({ no: "3.2.2", title: "Multi-Head Attention" })), /^3\.2\.2/);
  assert.match(String(line({ title: "Applications of Attention in our Model" })), /^-1$/);
  assert.match(String(line({ no: "3.2.3", title: "Applications of Attention in our Model" })), /^3\.2\.3/);
  assert.equal(line({ title: "Summary" }), "Summary");
  // Not there: then nothing is cut away.
  assert.equal(line({ no: "3.2", title: "Attention" }), -1);
});

test("reading: the place, dark pages, find, copying, marks and jumps", { timeout: 60_000 * patience }, async () => {
  const id = (await d.api("GET", "/library/match?title=The+Little+Allocator")).data.id;
  const ws = (
    await d.api("POST", "/workspaces", {
      name: "Reading",
      sources: [{ id: "s", kind: "pdf", ref: id, title: "x", at: { section: "1.1" } }],
    })
  ).data.id;
  const a = await openApp(d, { width: 1300, height: 800, theme: "dark" });
  const p = a.page;
  try {
    await a.context.grantPermissions(["clipboard-read", "clipboard-write"]);
    const tools = p.locator(".reader .tools");
    const corner = () =>
      p.evaluate(() => {
        const c = document.querySelector<HTMLCanvasElement>(".page.drawn canvas")!;
        const g = new OffscreenCanvas(1, 1).getContext("2d")!;
        g.drawImage(c, -4, -4);
        return [...g.getImageData(0, 0, 1, 1).data].slice(0, 3);
      });
    const isColor = async (want: number[]) => {
      const got = await corner();
      assert.ok(
        got.every((v, i) => Math.abs(v - want[i]) <= 1),
        `the paper is ${got}, not ${want}`,
      );
    }; // reading a pixel back may round it
    await a.go("#/w/" + ws);
    await p.waitForSelector('.page.drawn[data-page="4"]');
    assert.match(await tools.innerText(), /1\.1\s*Headers/);
    assert.equal(await tools.locator("input").inputValue(), "2");
    assert.match(await tools.innerText(), /\(4 of 12\)/);
    await isColor([13, 13, 15]);
    assert.equal(await p.locator('[role="tab"][aria-selected="true"]').first().innerText(), "The Little Allocator");
    // Where a word stands on the screen, asked of find: it marks the current hit with a box around exactly those letters.
    const box = async (words: string) => {
      await p.keyboard.press("Control+f");
      await p.locator(".find input").fill(""); // what the search before this one found goes first
      await p.locator(".find input").fill(words);
      await p.waitForFunction(
        (w) =>
          /^\d+ of/.test(document.querySelector(".find .num")!.textContent!) &&
          document.querySelector(".hit.now") &&
          (document.querySelector(".find input") as HTMLInputElement).value === w,
        words,
      );
      await p.waitForTimeout(250);
      const b = (await p.locator(".hit.now").all()).map((l) => l.boundingBox());
      const all = (await Promise.all(b)).filter((x) => x!);
      await p.keyboard.press("Escape");
      return all.map((x) => ({ l: x!.x, r: x!.x + x!.width, y: x!.y + x!.height / 2 }));
    };
    const drag = async (x0: number, y0: number, x1: number, y1: number) => {
      await p.mouse.move(x0, y0);
      await p.mouse.down();
      await p.mouse.move((x0 + x1) / 2, (y0 + y1) / 2, { steps: 3 });
      await p.mouse.move(x1, y1, { steps: 3 });
      await p.mouse.up();
    };
    const copied = async () => {
      await p.keyboard.press("Control+c");
      await p.waitForTimeout(60);
      return p.evaluate(() => navigator.clipboard.readText());
    };
    const [free] = await box("A free list");
    const [shows] = await box("rule shows");
    await drag(free.l + 1, free.y, shows.r - 1, shows.y);
    assert.equal(await copied(), "A free list makes allocation quick, as the “first fit” rule shows");
    const [from] = await box("struct block");
    const [to] = await box("char data[]");
    await drag(from.l + 1, from.y, to.r + 90, to.y + 11);
    assert.equal(await copied(), "struct block {\n    size_t size;\n    char data[];\n};");
    await p.getByRole("button", { name: "Open in the editor" }).click();
    await p.waitForFunction(() =>
      document.querySelector(".monaco-editor .view-lines")?.textContent?.includes("size_t"),
    );
    assert.equal(
      (await d.api("GET", `/workspaces/${ws}/file/page-2.c`)).data.text,
      "struct block {\n    size_t size;\n    char data[];\n};\n",
    );
    await p.mouse.dblclick(free.l + 20, free.y);
    assert.equal(await copied(), "free");
    await p.keyboard.press("n");
    await p.waitForSelector(".pick textarea:focus");
    await p.keyboard.type("Ask about this");
    await p.keyboard.press("Escape");
    await p.waitForSelector(".pin");
    const { marks } = (await d.api("GET", "/library/" + id)).data;
    assert.equal(marks[0].text, "free");
    assert.equal(marks[0].note, "Ask about this");
    // Go to a page by its printed number, follow a link inside the book, and come back twice.
    await p.keyboard.press("Control+g");
    await p.keyboard.type("1\n");
    await p.waitForSelector('.page.drawn[data-page="3"] a');
    await p.locator('[data-page="3"] a').first().click();
    await p.waitForFunction(() => /2\.1\s*Boundary/.test(document.querySelector<HTMLElement>(".where")!.innerText));
    await p.keyboard.press("Alt+ArrowLeft");
    await p.keyboard.press("Alt+ArrowLeft");
    await p.waitForFunction(() => /1\.1\s*Headers/.test(document.querySelector<HTMLElement>(".where")!.innerText));
    await p.keyboard.press("Alt+ArrowRight");
    await p.waitForFunction(() => /1\s*Blocks/.test(document.querySelector<HTMLElement>(".where")!.innerText));
    // Another window opens the book where this one left it, on white paper in the light theme.
    await p.keyboard.press("End");
    await p.waitForTimeout(1300);
    await d.api("PATCH", "/prefs", { theme: "light" });
    await p.reload();
    await p.waitForSelector(".page.drawn");
    await p.waitForFunction(() => document.querySelector<HTMLInputElement>(".reader .tools input")?.value === "10");
    await isColor([255, 255, 255]);
    await p.setViewportSize({ width: 680, height: 700 });
    await p.waitForTimeout(400);
    const wide = await p.locator(".reader").evaluate((e) => [e.scrollWidth, e.clientWidth]);
    assert.ok(wide[0] <= wide[1], `${wide}`);
    await a.go("#/library");
    await p.waitForSelector(".going");
    assert.match(await p.locator(".going").first().innerText(), /The Little Allocator\s*Page 12 of 12, today/);
    assert.deepEqual(a.errors, []);
  } finally {
    await a.browser.close();
  }
});

// Reads PDFs in a process of its own (see readers.ts): a damaged file can hang or crash this one, and only this one.
import { createCanvas } from "@napi-rs/canvas";
import { createHash } from "node:crypto";
import { closeSync, openSync, readFileSync, readSync, renameSync, statSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import * as pdfjs from "pdfjs-dist/legacy/build/pdf.mjs";
import {
  destTop,
  fullOutline,
  goodAuthor,
  goodTitle,
  linesOf,
  type Needs,
  nameFrom,
  pageText,
  PIECE,
  plain,
  printedNumbers,
  splitHeading,
  type Heading,
  type Line,
  type TextItem,
} from "../../../shared/pdf.ts";
import { cutOut, inkOf, type Box, type Room } from "../../../shared/cut.ts";
import { readPaper, type Jump, type Leaf } from "../../../shared/papers.ts";

const lib = join(dirname(import.meta.resolve("pdfjs-dist/package.json").slice(7)), "/");
const kit = {
  cMapUrl: lib + "cmaps/",
  standardFontDataUrl: lib + "standard_fonts/",
  wasmUrl: lib + "wasm/",
  iccUrl: lib + "iccs/",
};
let held: { key: string; doc: pdfjs.PDFDocumentProxy } | undefined;
async function open(path: string, password?: string) {
  const key = path + "\0" + (password || "");
  if (held?.key === key) return held.doc;
  await held?.doc.loadingTask.destroy();
  held = undefined;
  const doc = await pdfjs.getDocument({
    data: new Uint8Array(readFileSync(path)),
    password,
    verbosity: 0,
    ...kit,
  }).promise;
  held = { key, doc };
  return doc;
}
const save = (file: string, data: string | Uint8Array) => {
  writeFileSync(file + ".new", data);
  renameSync(file + ".new", file);
};

async function outlineOf(doc: pdfjs.PDFDocumentProxy) {
  const out: Heading[] = [];
  const tree = await doc.getOutline().catch(() => null);
  const whole = new RegExp("^\\s*$");
  const walk = async (items: any[], depth: number) => {
    for (const i of items) {
      const dest = typeof i.dest === "string" ? await doc.getDestination(i.dest).catch(() => null) : i.dest;
      const title = String(i.title || "")
        .replace(/[\s\u0000-\u001f]+/g, " ")
        .replace(/^[\s–—-]{2,}/, "")
        .trim();
      let page = 0;
      let y = 0;
      if (dest)
        try {
          page = (typeof dest[0] === "object" ? await doc.getPageIndex(dest[0]) : dest[0]) + 1;
          const top = destTop(dest);
          if (top !== null) y = await down(doc, page, top);
        } catch {
          page = 0;
        }
      if (page && !whole.test(title)) out.push({ ...splitHeading(title), page, y, depth });
      await walk(i.items || [], depth + (page ? 1 : 0));
    }
  };
  await walk(tree || [], 0);
  return out;
}
async function down(doc: pdfjs.PDFDocumentProxy, page: number, y: number) {
  const v = (await doc.getPage(page)).getViewport({ scale: 1 });
  const [, top] = v.convertToViewportPoint(0, y);
  return +Math.max(0, Math.min(1, top / v.height)).toFixed(4);
}

/** A line that says only which term it was, or until when. */
const when =
  /^\s*(assigned|due|handed (in|out)|posted|(last )?(updated|revised))\b.*\d|\b(fall|autumn|winter|spring|summer)( (term|semester))?,? '?(19|20)?(\d\d|xx)\s*$/i;

/** What an archive prints on the margin. Some files are called that. */
const stamp = /^arXiv\W{0,2}\d{4}\W\d{4,5}/i;
/** The largest words on the first pages, and the names under them, for a file that does not say what it is called. */
async function titlePage(doc: pdfjs.PDFDocumentProxy): Promise<{ title?: string; by?: string }> {
  for (let n = 1; n <= Math.min(3, doc.numPages); n++) {
    // What runs up the margin is the stamp of an archive.
    const lines = linesOf(pageText((await (await doc.getPage(n)).getTextContent()).items as TextItem[])).filter(
      (l) => /\p{L}{2}/u.test(l.text) && Math.abs(l.spans[0].turn) < 0.1,
    );
    if (!lines.length) continue;
    const big = Math.max(...lines.map((l) => l.size));
    const at = lines.findIndex((l) => l.size === big);
    const head = [lines[at]];
    if (big < 14) continue;
    for (const l of lines.slice(at + 1, at + 4))
      if (l.size > big * 0.65 && head.at(-1)!.y - l.y < head.at(-1)!.size * 1.6) head.push(l);
      else break;
    // "15-213, Fall 2024 / Data Lab: Manipulating Bits / Assigned: Aug. 30, Due: Sept. 12": a handout is called what it is about.
    const about = head.filter((l) => !when.test(l.text));
    const named = about.length ? about : head;
    const title = named
      .map((l) => l.text.replace(/\s+/g, " ").trim())
      .reduce((a, b, i) => a + (named[i].size < named[i - 1].size * 0.9 && !/[:,–—-]$/.test(a) ? ": " : " ") + b);
    const under = lines.slice(at + head.length, at + head.length + 9);
    const names = under.filter(
      (l) =>
        /^\p{Lu}[\p{L}.’'-]*( \p{Lu}[\p{L}.’'-]*){1,3}$/u.test(l.text.trim()) &&
        !/universi|institut|college|press|edition|department|version|school|draft/i.test(l.text),
    );
    if (goodTitle(title) && title.length < 140)
      return {
        title,
        by:
          names
            .filter((l) => Math.abs(l.size - names[0].size) < 0.3)
            .slice(0, 4)
            .map((l) => l.text.trim())
            .join(", ") || undefined,
      };
  }
  return {};
}

const jobs: Record<string, (o: any) => Promise<unknown>> = {
  async hash({ path }) {
    const b = readFileSync(path);
    if (!b.subarray(0, 1024).includes("%PDF-")) throw new Error("This file is not a PDF.");
    return createHash("sha256").update(b).digest("hex").slice(0, 32);
  },

  /** What the library shows, and what the reader needs before the first page: names, sizes, page numbers, outline, cover.
   *  `name` is what the file was called where it came from, while it has no name here yet. */
  async card({ path, name, password, cover }) {
    const doc = await open(path, password);
    const info: any = (await doc.getMetadata().catch(() => null))?.info || {};
    const file = nameFrom(name ?? path);
    const said = goodTitle(info.Title);
    const sizes: [number, number, number][] = [];
    for (let n = 1; n <= doc.numPages; n++) {
      const v = (await doc.getPage(n)).getViewport({ scale: 1 });
      const w = +v.width.toFixed(2);
      const h = +v.height.toFixed(2);
      const last = sizes.at(-1);
      if (last && last[1] === w && last[2] === h) last[0]++;
      else sizes.push([1, w, h]);
    }
    const labels = await doc.getPageLabels().catch(() => null);
    const page = said ? {} : await titlePage(doc).catch(() => ({}) as { title?: string; by?: string });
    const bare = (s = "") => s.toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");
    // The name of a file has lost its punctuation; the title page still has it.
    const title =
      said ||
      (file.title.split(" ").length < 3 || stamp.test(file.title) || bare(page.title).includes(bare(file.title))
        ? page.title
        : "") ||
      file.title;
    // "Algorithms_Erickson.pdf", whose first page says only "Algorithms": the rest is the author.
    const by =
      goodAuthor(info.Author) ||
      file.by ||
      page.by ||
      (page.title && file.title.startsWith(page.title + " ") ? file.title.slice(page.title.length + 1) : undefined);
    await picture(doc, 1, 360, cover).catch(() => {});
    return {
      title: title.replace(/^([^-–:]{4,40}) [-–] (?=\p{Lu})/u, (all, who) =>
        by && who.toLowerCase().includes(by.toLowerCase().split(" ").pop()!) ? "" : all,
      ),
      by,
      aka: file.aka,
      pages: doc.numPages,
      sizes,
      labels: labels?.some((l, i) => l !== String(i + 1)) ? labels.map((l) => (l.length > 8 ? "" : l)) : undefined,
      outline: await outlineOf(doc),
    };
  },

  /** The words of every page, into the index, and what only the words can tell. */
  async text({ path, password, id, db, card }) {
    const doc = await open(path, password);
    const texts: string[] = [];
    const pages: Line[][] = [];
    const sides: [number, number][][] = [[], []];
    const views: pdfjs.PageViewport[] = [];
    for (let n = 1; n <= doc.numPages; n++) {
      const page = await doc.getPage(n);
      const v = page.getViewport({ scale: 1 });
      const said = pageText((await page.getTextContent().catch(() => ({ items: [] }))).items as TextItem[]);
      const lines = linesOf(said);
      views.push(v);
      texts.push(plain(said.text));
      pages.push(lines);
      page.cleanup();
      if (lines.length > 12 && !v.rotation) {
        const xs = lines
          .flatMap((l) => [
            v.convertToViewportPoint(l.x, 0)[0] / v.width,
            v.convertToViewportPoint(l.x2, 0)[0] / v.width,
          ])
          .filter((x) => x > 0 && x < 1)
          .sort((a, b) => a - b);
        sides[(n - 1) % 2].push([xs[0], xs.at(-1)!]);
      }
    }
    const edge = (l: [number, number][]): [number, number] => {
      const at = (k: 0 | 1, q: number) =>
        +l
          .map((x) => x[k])
          .sort((a, b) => a - b)
          [Math.floor(l.length * q)].toFixed(4);
      return [at(0, 0.08), at(1, 0.92)];
    };
    const wide = sides[0].length && sides[1].length ? ([edge(sides[0]), edge(sides[1])] as const) : undefined;
    const base = new DatabaseSync(db);
    base.exec("pragma busy_timeout=20000; pragma synchronous=off; begin immediate");
    const put = base.prepare("insert into pages (book, page, text) values (?,?,?)");
    base.prepare("delete from pages where book=?").run(id);
    texts.forEach((t, i) => t.trim() && put.run(id, i + 1, t));
    base.exec("commit");
    base.close();
    return {
      labels: card.labels || printedNumbers(pages),
      outline: fullOutline(card.outline, pages, (n, y) => {
        const v = views[n - 1];
        return +Math.max(0, Math.min(1, v.convertToViewportPoint(0, y)[1] / v.height)).toFixed(4);
      }),
      column: wide?.every(([a, b]) => b - a > 0.3) ? wide : undefined,
      blank: !texts.some((t) => t.trim()),
    };
  },

  /** Which pieces of the file a reader needs to open it, and which more to show this page. A reader far away would ask for one after
   *  another, because each says where the next one lies. */
  async needs({ path, password, page }): Promise<Needs> {
    const { size } = statSync(path);
    const range = new Noted(path, size);
    const task = pdfjs.getDocument({
      ...{ range, password, verbosity: 0, rangeChunkSize: PIECE, disableAutoFetch: true, disableStream: true },
      ...kit,
    });
    try {
      const doc = await task.promise;
      const open = range.take();
      const p = await doc.getPage(page);
      await p.getOperatorList();
      await p.getTextContent();
      await p.getAnnotations();
      return { size, open, page: range.take() };
    } finally {
      await task.destroy();
    }
  },

  /** What its words point to, for a reader who has it open. The text is read again: on the shelf nobody needs its links. */
  async paper({ path, password, outline }) {
    const doc = await open(path, password);
    const views: pdfjs.PageViewport[] = [];
    const leaves: Leaf[] = [];
    const places = new Map<unknown, Promise<Jump["to"]>>();
    const place = async (dest: unknown): Promise<Jump["to"]> => {
      const d: any = typeof dest === "string" ? await doc.getDestination(dest).catch(() => null) : dest;
      if (!Array.isArray(d)) return;
      const page = typeof d[0] === "object" ? await doc.getPageIndex(d[0]).catch(() => -1) : d[0];
      return { page: page + 1, x: d[1]?.name === "XYZ" && typeof d[2] === "number" ? d[2] : null, y: destTop(d) };
    };
    for (let n = 1; n <= doc.numPages; n++) {
      const page = await doc.getPage(n);
      const said = pageText((await page.getTextContent().catch(() => ({ items: [] }))).items as TextItem[]);
      const links: Jump[] = [];
      for (const a of (await page.getAnnotations().catch(() => [])) as any[]) {
        if (a.subtype !== "Link" || !(a.dest || a.url)) continue;
        const name = typeof a.dest === "string" ? a.dest : undefined;
        if (a.dest && !places.has(name ?? a.dest)) places.set(name ?? a.dest, place(a.dest));
        links.push({ box: a.rect, name, url: a.url, to: await places.get(name ?? a.dest) });
      }
      views.push(page.getViewport({ scale: 1 }));
      leaves.push({ text: said.text, lines: linesOf(said), links, view: page.view as Box });
      page.cleanup();
    }
    return readPaper(leaves, outline, (n, y) => views[n - 1].convertToPdfPoint(0, y * views[n - 1].height)[1]);
  },

  /** Where on a page the figures lie that have this much room. */
  async cut({ path, password, page: n, rooms }) {
    const page = await (await open(path, password)).getPage(n);
    if (page.rotate) return rooms.map(() => null); // its words run the other way
    const v = page.getViewport({ scale: 1 });
    const canvas = createCanvas(Math.ceil(v.width), Math.ceil(v.height));
    await page.render({ canvas: canvas as any, viewport: v }).promise;
    page.cleanup();
    const { data, width, height } = canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height);
    return cutOut(inkOf(data as Uint8ClampedArray, width, height, page.view[0], page.view[3]), rooms as Room[]);
  },

  async picture({ path, password, page, width, file }) {
    return picture(await open(path, password), page, width, file);
  },
};

/** Notes what is asked of the file, in pieces. */
class Noted extends pdfjs.PDFDataRangeTransport {
  asked = new Set<number>();
  private file: number;
  constructor(path: string, size: number) {
    super(size, null);
    this.file = openSync(path, "r");
  }
  override requestDataRange(from: number, to: number) {
    for (let i = Math.floor(from / PIECE); i * PIECE < to; i++) this.asked.add(i);
    const b = new Uint8Array(to - from);
    readSync(this.file, b, 0, b.length, from);
    setImmediate(() => this.onDataRange(from, b));
  }
  take() {
    const all = [...this.asked];
    this.asked.clear();
    return all;
  }
  override abort() {
    closeSync(this.file);
  }
}

/** A small picture of a page, and where its photographs are, so the reader can darken the paper and leave them alone. */
async function picture(doc: pdfjs.PDFDocumentProxy, n: number, width: number, file: string) {
  const page = await doc.getPage(n);
  const one = page.getViewport({ scale: 1 });
  const v = page.getViewport({ scale: width / Math.max(one.width, one.height * 0.6) });
  const canvas = createCanvas(Math.round(v.width), Math.round(v.height));
  await page.render({ canvas: canvas as any, viewport: v, recordImages: true }).promise;
  const images = Array.from((page as any).imageCoordinates || [], (x: number) => +x.toFixed(4));
  page.cleanup();
  save(file, await canvas.encode("webp", 82));
  save(file + ".json", JSON.stringify(images));
  return true;
}

process.on("message", async ({ job, ...o }: any) => {
  try {
    process.send!({ value: await jobs[job](o) });
  } catch (e: any) {
    const locked = e?.name === "PasswordException";
    process.send!({
      locked,
      error: locked
        ? "This PDF is locked with a password."
        : /^(InvalidPDF|UnknownError|FormatError|MissingPDF|XRef)/.test(e?.name || "")
          ? "This file is damaged and cannot be read."
          : e?.message || String(e),
    });
  }
});
process.on("disconnect", () => process.exit(0));

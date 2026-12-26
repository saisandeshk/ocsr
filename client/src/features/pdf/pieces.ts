// A book is far too large to be sent whole, and PDF.js asks for it piece by piece, because each says where the next one lies: a dozen
// ways to the machine and back before a page can be drawn. The machine has done that already (needs() in server/modules/library/read.ts),
// so for each page all of its pieces come in one answer, and what PDF.js asks for is here.
import { PDFDataRangeTransport } from "pdfjs-dist";
import { PIECE } from "../../../../shared/pdf";

export class Pieces extends PDFDataRangeTransport {
  private id: string;
  private size: number;
  private here = new Map<number, Uint8Array>();
  private pages = new Map<number, Promise<void>>();
  private stop = new AbortController();
  private constructor(id: string, size: number) {
    super(size, null);
    this.id = id;
    this.size = size;
  }
  /** With all that it takes to open the book, and to show this page. */
  static async open(id: string, page: number) {
    const { size, list, bytes } = await fetchOf(id, page, []);
    const p = new Pieces(id, size);
    p.keep(list, bytes);
    p.pages.set(page, Promise.resolve());
    return p;
  }
  private keep(list: number[], bytes: Uint8Array) {
    let at = 0;
    for (const i of list) {
      const b = bytes.subarray(at, at + Math.min(PIECE, this.size - i * PIECE));
      this.here.set(i, b);
      at += b.length;
    }
  }
  /** Gets all that a page needs. Where that fails PDF.js still asks for each piece. */
  want(page: number) {
    let p = this.pages.get(page);
    if (!p) {
      p = fetchOf(this.id, page, [...this.pages.keys()], this.stop.signal).then(
        ({ list, bytes }) => this.keep(list, bytes),
        () => void this.pages.delete(page),
      );
      this.pages.set(page, p);
    }
    return p;
  }
  override requestDataRange(from: number, to: number) {
    void this.get(from, to).then(
      (b) => this.onDataRange(from, b),
      () => {},
    );
  }
  private async get(from: number, to: number) {
    const out = new Uint8Array(to - from);
    for (let i = from / PIECE; i * PIECE < to; i++) {
      const b = this.here.get(i);
      if (!b) return this.fetch(from, to);
      out.set(b, i * PIECE - from);
    }
    // PDF.js keeps what it has once.
    for (let i = from / PIECE; i * PIECE < to; i++) this.here.delete(i);
    return out;
  }
  /** PDF.js cannot be told that a piece did not come, and would wait for it for good. So it is asked for until it does. */
  private async fetch(from: number, to: number) {
    const { signal } = this.stop;
    for (;;) {
      const r = await fetch(`/api/library/${this.id}/file`, {
        headers: { Range: `bytes=${from}-${to - 1}` },
        signal,
      }).catch(() => null);
      if (r?.status === 206) return new Uint8Array(await r.arrayBuffer());
      if (r || signal.aborted) throw new Error("There is no such piece");
      await new Promise((done) => setTimeout(done, 1500));
    }
  }
  override abort() {
    this.stop.abort();
    this.here.clear();
  }
}
async function fetchOf(id: string, page: number, had: number[], signal?: AbortSignal) {
  const r = await fetch(`/api/library/${id}/pieces/${page}${had.length ? "?had=" + had.join() : ""}`, { signal });
  if (!r.ok) throw new Error("No pieces");
  const b = await r.arrayBuffer();
  const long = new DataView(b).getUint32(0, true);
  const { size, list } = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, long)));
  return { size: size as number, list: list as number[], bytes: new Uint8Array(b, 4 + long) };
}

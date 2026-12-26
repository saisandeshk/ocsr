// PDF.js, and the way from a page of a file to a picture on the screen: parsed in one worker, drawn in a second, darkened in a third.
import * as pdfjs from "pdfjs-dist";
import type { PDFDocumentLoadingTask, PDFPageProxy, RenderTask } from "pdfjs-dist";
import parser from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import renderer from "./renderer.worker.ts?worker&url";
import { PIECE } from "../../../../shared/pdf";
import { darken } from "./dark";
import type { Pieces } from "./pieces";

pdfjs.GlobalWorkerOptions.workerSrc = parser;
pdfjs.GlobalWorkerOptions.rendererSrc = renderer;
const kit = (kind: string) => `${location.origin}/api/library/pdfjs/${kind}/`;
/** Opens a book of the library. Only the pieces of the file that a page needs are fetched, all together when `range` knows them. */
export const openFile = (id: string, password?: string, range?: Pieces): PDFDocumentLoadingTask =>
  pdfjs.getDocument({
    ...(range ? { range, rangeChunkSize: PIECE } : { url: `/api/library/${id}/file`, rangeChunkSize: 1 << 16 }),
    password,
    disableAutoFetch: true,
    disableStream: true,
    verbosity: 0,
    cMapUrl: kit("cmaps"),
    standardFontDataUrl: kit("standard_fonts"),
    wasmUrl: kit("wasm"),
    iccUrl: kit("iccs"),
  });

/** One stretch of a page, in device pixels from its corner. */
export type Area = { x: number; y: number; w: number; h: number };
const pictures = new WeakMap<PDFPageProxy, { turn: number; images: number[] }>();
export async function draw(
  page: PDFPageProxy,
  o: { scale: number; turn: number; dark: boolean; w: number; h: number; area?: Area },
  signal: AbortSignal,
): Promise<ImageBitmap> {
  const a = o.area || { x: 0, y: 0, w: o.w, h: o.h };
  const canvas = new OffscreenCanvas(a.w, a.h);
  const viewport = page.getViewport({
    scale: o.scale,
    rotation: (page.rotate + o.turn) % 360,
    offsetX: -a.x,
    offsetY: -a.y,
  });
  const known = pictures.get(page);
  const look = !o.area && known?.turn !== o.turn;
  if (look) page.imageCoordinates = null as any;
  const task: RenderTask = page.render({
    canvas: canvas as unknown as HTMLCanvasElement,
    viewport,
    recordImages: look,
  });
  const stop = () => task.cancel();
  signal.throwIfAborted();
  signal.addEventListener("abort", stop);
  try {
    await task.promise;
  } finally {
    signal.removeEventListener("abort", stop);
  }
  signal.throwIfAborted();
  if (look) pictures.set(page, { turn: o.turn, images: Array.from(page.imageCoordinates || []) });
  const bitmap = canvas.transferToImageBitmap();
  if (!o.dark) return bitmap;
  const images = pictures.get(page)?.images || [];
  return darken(
    bitmap,
    o.area ? images.map((v, i) => (i % 2 ? (v * o.h - a.y) / a.h : (v * o.w - a.x) / a.w)) : images,
  );
}

/** Pages are drawn nearest first, two at a time. A page that has scrolled away gives up its place. */
type Turn = { rank: () => number; go: () => void };
const line: Turn[] = [];
let busy = 0;
const step = () => {
  while (busy < 2 && line.length) {
    line.sort((a, b) => a.rank() - b.rank());
    busy++;
    line.shift()!.go();
  }
};
export async function inTurn<T>(rank: () => number, signal: AbortSignal, work: () => Promise<T>): Promise<T> {
  await new Promise<void>((go, no) => {
    const t = { rank, go };
    line.push(t);
    signal.addEventListener(
      "abort",
      () => {
        const i = line.indexOf(t);
        if (i >= 0) {
          line.splice(i, 1);
          no(signal.reason);
        }
      },
      { once: true },
    );
    queueMicrotask(step);
  });
  try {
    signal.throwIfAborted();
    return await work();
  } finally {
    busy--;
    step();
  }
}

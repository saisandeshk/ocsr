// Turns the picture of a printed page into one of ours, in a worker (recolor.worker.ts says how).
import Recolor from "./recolor.worker.ts?worker";
const hex = (name: string) => {
  const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return [1, 3, 5].map((i) => parseInt(v.slice(i, i + 2), 16) / 255);
};
let worker: Worker | null = null;
let next = 1;
const waiting = new Map<number, (page: ImageBitmap | null) => void>();
/** The server's picture of a page, for thumbnails and for the moment before a book is open. */
export async function pictureOf(
  id: string,
  n: number,
  dark: boolean,
  signal: AbortSignal,
  w = 0,
): Promise<ImageBitmap> {
  if (dark) ready();
  const res = await fetch(`/api/library/${id}/page/${n}${w ? "?w=" + w : ""}`, { signal });
  if (!res.ok) throw new Error("No picture.");
  const b = await createImageBitmap(await res.blob());
  const out = dark ? await darken(b, JSON.parse(res.headers.get("X-Images") || "[]")) : b;
  if (signal.aborted) out.close();
  signal.throwIfAborted();
  return out;
}
/** The worker takes a moment to start; it can do so while the picture is on its way. */
export function ready() {
  worker ??= Object.assign(new Recolor(), {
    onmessage: (e: MessageEvent) => {
      waiting.get(e.data.n)?.(e.data.page);
      waiting.delete(e.data.n);
    },
  });
  return worker;
}
/** Takes the picture over. `images`: six numbers for each image on the page, three of its corners as fractions. */
export async function darken(page: ImageBitmap, images: ArrayLike<number>, least = 20): Promise<ImageBitmap> {
  // Ink a little softer than the interface's own: a page is a great deal of text.
  const n = next++;
  const ink = hex("--ink");
  const soft = hex("--ink-2");
  const done = new Promise<ImageBitmap | null>((f) => waiting.set(n, f));
  ready().postMessage(
    {
      n,
      page,
      images: Array.from(images),
      least,
      surface: hex("--surface"),
      ink: ink.map((v, i) => (v + soft[i]) / 2),
    },
    [page],
  );
  const out = await done;
  if (!out) throw new Error("This page could not be darkened.");
  return out;
}

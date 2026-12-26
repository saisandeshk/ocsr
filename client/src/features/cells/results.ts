// What is shared by everything that shows results: in the editor, and on a page that is only read.
import type { Call, Data, Output, Ref, Shown } from "../../../../shared/cells";
import { emit } from "../../core/events.svelte";
import { plain } from "./ansi";
import type { Controls } from "./widgets/controls.svelte";

/** Where results are shown, and what can be done with them there. */
export type Host = {
  /** Whose they are, for the notes: the file, and the page it came from. */ from: {
    title: string;
    ref?: string;
    url?: string;
  };
  /** The code they come from. */ program?: () => string;
  /** Those of the file. */ controls?: Controls;
  /** Goes to the line of a call; without it calls are only words. */ open?: (c: Call) => void;
  /** How a cell is called, and the line in the file, when it still stands there. */ place?: (
    c: Call,
  ) => { name: string; line: number } | null;
  /** Opens a table that lives in the session. */ table?: (id: string, about: string) => void;
  /** Adds a module that is missing and runs the cell again. */ add?: (module: string) => Promise<unknown>;
  /** Writes a line above the others of its cell, for the reader to look at and run. */ write?: (line: string) => void;
  /** Asks about what went wrong. */ ask?: () => void;
  /** The wheel over a frame that has no use for it. */ scroll?: (dx: number, dy: number) => void;
};

export const urlOf = (r: Ref) => `/api/cells/data/${r.ref}`;
const texts = new Map<string, string>();
const coming = new Map<string, Promise<string>>();
/** What is long comes on its own. Undefined while it is on the way. */
export const textNow = (d: string | Ref) => (typeof d === "string" ? d : texts.get(d.ref));
export function textOf(d: string | Ref): Promise<string> {
  const now = textNow(d);
  if (now !== undefined) return Promise.resolve(now);
  const r = d as Ref;
  let p = coming.get(r.ref);
  if (!p)
    coming.set(
      r.ref,
      (p = fetch(urlOf(r))
        .then(async (x) => {
          if (!x.ok) throw new Error((await x.json().catch(() => null))?.error ?? "This result did not arrive.");
          if (texts.size > 60) texts.clear();
          const t = await x.text();
          texts.set(r.ref, t);
          return t;
        })
        .finally(() => coming.delete(r.ref))),
    );
  return p;
}

/** The kinds that can be shown, the richest first. */
const kinds = [
  "text/html",
  "text/markdown",
  "image/svg+xml",
  "text/latex",
  "image/png",
  "image/jpeg",
  "image/gif",
  "image/webp",
  "image/bmp",
  "video/mp4",
  "video/webm",
  "audio/wav",
  "audio/mpeg",
  "application/json",
  "text/plain",
];
export const kindOf = (d: Data) => kinds.find((k) => d[k] !== undefined);
export const pictureOf = (o: Output) =>
  o.t === "show" && !o.live ? kinds.slice(4, 9).find((k) => typeof o.data[k] === "object") : undefined;

/** A result as plain words. */
export async function wordsOf(o: Output): Promise<string> {
  if (o.t === "text") return o.lines.map(plain).join("\n").replace(/\n+$/, "");
  if (o.t === "error")
    return o.text ? plain(o.text) : o.wrong.map((w) => [w.name, w.text].filter(Boolean).join(": ")).join("\n");
  const d = o.data["text/plain"] ?? o.data["text/markdown"] ?? o.data["text/latex"] ?? o.data["text/html"];
  return d === undefined ? "" : plain(await textOf(d));
}
export async function copy(o: Output) {
  const p = pictureOf(o) === "image/png" && ((o as Shown).data["image/png"] as Ref);
  // The browser wants to be given the promise at once, while the click still counts.
  const item: Record<string, Promise<Blob>> = p
    ? { "image/png": fetch(urlOf(p)).then((r) => r.blob()) }
    : { "text/plain": wordsOf(o).then((t) => new Blob([t], { type: "text/plain" })) };
  await navigator.clipboard.write([new ClipboardItem(item)]);
}
export async function keep(o: Output, from: Host["from"]) {
  const k = pictureOf(o);
  const what = { kind: "output" as const, title: from.title, ref: from.ref, url: from.url };
  if (!k) return emit("capture", { ...what, text: (await wordsOf(o)).split("\n").slice(0, 200).join("\n") });
  const r = await fetch(urlOf((o as Shown).data[k] as Ref));
  emit("capture", { ...what, image: URL.createObjectURL(await r.blob()) });
}

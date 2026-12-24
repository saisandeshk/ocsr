// Opening a book from anywhere in the app, by its id or by the title a lesson cites.
import { cited, type Book } from "../../../../shared/pdf";
import type { Source, Workspace } from "../../../../shared/types";
import { api } from "../../core/api";
import { desk } from "../../core/desk.svelte";
import { emit, on } from "../../core/events.svelte";
import { go } from "../../core/router.svelte";
import { toast } from "../../core/toast.svelte";

/** Where in a book: a page of the file, a page by its printed number, a section ("9.8"), or words to look for (near `page`, if given). */
export type At = { page?: number; printed?: string | number; section?: string; find?: string; y?: number };

/** Opens in the workspace you are in, in the one named, or (null) in a new one. */
export async function openPdf(b: Pick<Book, "id" | "title" | "by" | "url">, at?: At, where?: string | null) {
  const s: Omit<Source, "id"> = { kind: "pdf", ref: b.id, title: b.title, by: b.by, url: b.url, at };
  if (desk.ws && (where === undefined || where === desk.ws.id)) return void desk.add(s);
  if (where) {
    const stop = on("desk", (e) => {
      stop();
      if (e.id === where) desk.add(s);
    });
    return go("/w/" + where);
  }
  const w = await api.post<Workspace>("/workspaces", {
    name: b.title.replace(/[:,(].*$/, "").trim() || b.title,
    sources: [{ ...s, id: crypto.randomUUID().slice(0, 8) }],
  });
  go("/w/" + w.id);
}

/** For citations: openBook("Computer Systems: A Programmer's Perspective", { section: "9.8" }), or the place as the citation has it:
 *  openBook("CS:APP", "§9.8, p. 858"). `page` is the number printed in the book. Says so when the book is not here. */
export async function openBook(
  title: string,
  at: string | { section?: string; page?: string | number; find?: string; by?: string } = {},
): Promise<boolean> {
  const { by, page, ...rest } = typeof at === "string" ? { ...cited(at), by: undefined } : at;
  const b = await api.get<Book | null>(
    `/library/match?title=${encodeURIComponent(title)}${by ? `&by=${encodeURIComponent(by)}` : ""}`,
  );
  if (!b) {
    toast(`“${title}” is not in your library.`, { action: { label: "Open the library", run: () => go("/library") } });
    return false;
  }
  await openPdf(b, { ...rest, ...(page !== undefined ? { printed: page } : {}) });
  return true;
}

export const isPdfFile = (f: File) => f.type === "application/pdf" || /\.pdf$/i.test(f.name);
/** Puts files on your own shelf. What is not a PDF is refused with a sentence; the rest still goes in. */
export async function addFiles(files: Iterable<File>): Promise<Book[]> {
  const out: Book[] = [];
  for (const f of files) {
    emit("library-adding", { name: f.name });
    try {
      if (!isPdfFile(f)) throw new Error(`${f.name} is not a PDF.`);
      out.push(await api.post<Book>(`/library?name=${encodeURIComponent(f.name)}`, f));
    } catch (e: any) {
      toast(e.message, { kind: "bad" });
    }
  }
  emit("library-adding", {});
  return out;
}

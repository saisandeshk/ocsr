// PDFs and books: the reader, the library, and the ways into both.
import { BookText, Library, TextSearch } from "@lucide/svelte";
import { pdfAddress, type Book, type Heading } from "../../../../shared/pdf";
import type { Source } from "../../../../shared/types";
import { api } from "../../core/api";
import { command } from "../../core/commands.svelte";
import { registerFinder, registerScreen, registerSource } from "../../core/registry";
import { go } from "../../core/router.svelte";
import { listen } from "./dropping.svelte";
import { openPdf } from "./open";
export { openBook } from "./open";

const asked = new Map<string, Promise<boolean>>();
/** Most PDFs give themselves away by their address. Addresses that look like a file without saying which are asked what they hold. */
async function claim(url: URL): Promise<Partial<Source> | undefined> {
  const page = Number(/[#&]page=(\d+)/.exec(url.hash)?.[1]) || undefined;
  const at = page ? { page } : undefined;
  const known = pdfAddress(url);
  if (known) return { title: known.title, url: known.url.replace("//arxiv.org/pdf/", "//arxiv.org/abs/"), at };
  if (
    !/pdf|download|attachment|bitstream|viewcontent|\/files?\/|\/papers?\//i.test(url.pathname + url.search) ||
    /^(127\.|localhost$)/.test(url.hostname)
  )
    return;
  const key = url.origin + url.pathname + url.search;
  let is = asked.get(key);
  if (!is) {
    is = api.get<{ pdf: boolean }>("/library/is-pdf?url=" + encodeURIComponent(key)).then(
      (r) => r.pdf,
      () => (asked.delete(key), false),
    );
    asked.set(key, is);
  }
  if (await is)
    return { title: decodeURIComponent(url.pathname.split("/").filter(Boolean).pop() || url.hostname), url: key, at };
}
registerSource({ kind: "pdf", label: "PDF", icon: BookText, load: () => import("./Reader.svelte"), claim });
registerScreen({ view: "library", title: () => "Library", load: () => import("./Library.svelte") });
registerFinder({
  id: "library",
  heading: "Books",
  order: 40,
  find: async (q, signal) => {
    const { books, heads } = await api.get<{
      books: { score: number; book: Book }[];
      heads: { score: number; id: string; title: string; heading: Heading }[];
    }>("/library/search?q=" + encodeURIComponent(q), { signal });
    return [
      ...books
        .filter((b) => !b.book.bad)
        .map(({ score, book }) => ({
          title: book.title,
          note: book.by,
          icon: BookText,
          score,
          run: () => void openPdf(book),
        })),
      ...heads.map(({ score, id, title, heading: h }) => ({
        title: (h.no ? h.no + " " : "") + h.title,
        note: title,
        icon: TextSearch,
        score,
        run: () => void openPdf({ id, title }, { page: h.page, y: h.y }),
      })),
    ];
  },
});
command({
  id: "go.library",
  title: "Open the library",
  group: "Go",
  keys: "Alt+B",
  icon: Library,
  run: () => go("/library"),
});
listen();

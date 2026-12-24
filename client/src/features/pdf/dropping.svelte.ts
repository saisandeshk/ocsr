// PDF files dropped anywhere on the window. A part of the app that wants files itself takes the event first.
import { mount } from "svelte";
import { desk } from "../../core/desk.svelte";
import { route } from "../../core/router.svelte";
import { fail, toast } from "../../core/toast.svelte";
import Drop from "./Drop.svelte";
import { addFiles, openPdf } from "./open";

export const drop = $state({ over: false });
let made = false;
let quiet = 0;
const files = (e: DragEvent) =>
  [...(e.dataTransfer?.items || [])].filter((i) => i.kind === "file" && (i.type === "application/pdf" || !i.type))
    .length > 0;
export function listen() {
  addEventListener("dragover", (e) => {
    if (e.defaultPrevented || !files(e)) {
      drop.over = false;
      return;
    }
    e.preventDefault();
    e.dataTransfer!.dropEffect = "copy";
    if (!made) {
      made = true;
      mount(Drop, { target: document.body });
    }
    drop.over = true;
    clearTimeout(quiet);
    quiet = window.setTimeout(() => (drop.over = false), 400);
  });
  addEventListener("drop", async (e) => {
    drop.over = false;
    if (e.defaultPrevented || !files(e)) return;
    e.preventDefault();
    const list = [...e.dataTransfer!.files];
    const here = !!desk.ws;
    if (!list.length) return;
    try {
      const books = await addFiles(list);
      if (!books.length) return;
      if (here && desk.ws) for (const b of books) await openPdf(b);
      else
        toast(books.length === 1 ? `Added ${books[0].title}` : `Added ${books.length} PDFs`, {
          kind: "ok",
          action:
            books.length === 1 && route.view !== "library"
              ? { label: "Open", run: () => void openPdf(books[0]).catch(fail) }
              : undefined,
        });
    } catch (x) {
      fail(x);
    }
  });
}

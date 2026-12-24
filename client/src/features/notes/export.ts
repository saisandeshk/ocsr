// Taking notes out: as Markdown for other programs, and on paper (or as a PDF, which the browser's print window makes).
import { exported } from "../../../../shared/notes";
import { api } from "../../core/api";
import { fail, toast } from "../../core/toast.svelte";
import { colorsReady, paint } from "./color";
import { html } from "./markdown";
import { mathReady } from "./math";
import { loaded } from "./notes.svelte";
import paper from "./print.css?inline";

type Whose = { id: string; name: string };
/** The notes as they are on disk, after what is on the screen has been saved. */
async function read(w: Whose) {
  await loaded?.save();
  const { text } = await api.get<{ text: string }>(`/workspaces/${w.id}/file/notes.md?new=1`);
  if (!text.trim()) throw new Error("There are no notes here yet.");
  return text;
}

export async function copy(w: Whose) {
  try {
    await navigator.clipboard.writeText(exported(await read(w)));
    toast("Copied the notes as Markdown");
  } catch (e) {
    fail(e);
  }
}
export async function download(w: Whose) {
  try {
    await read(w);
    const a = document.createElement("a");
    a.href = `/api/notes/${w.id}/export`;
    a.download = "";
    a.click();
  } catch (e) {
    fail(e);
  }
}

/** A page of its own in a hidden frame, always in the light theme, with the app's own type. */
export async function sheet(w: Whose) {
  const text = await read(w);
  const box = document.createElement("article");
  box.className = "prose";
  box.innerHTML = html(text, w.id);
  await Promise.all([mathReady(), new Promise((r) => setTimeout(r))]);
  box.innerHTML = html(text, w.id);
  paint(box);
  await colorsReady();
  paint(box);
  // Links into the desk mean nothing on paper: their words stay.
  for (const a of box.querySelectorAll("a"))
    if (!/^(https?|mailto):/i.test(a.getAttribute("href") || "")) a.removeAttribute("href");
  const titled = box.querySelector("h1");
  const f = document.createElement("iframe");
  f.className = "print-sheet";
  f.setAttribute("aria-hidden", "true");
  f.tabIndex = -1;
  f.style.cssText = "position:fixed;width:0;height:0;border:0;visibility:hidden";
  document.body.append(f);
  const d = f.contentDocument!;
  d.open();
  d.write("<!doctype html><html lang=en data-theme=light><head><meta charset=utf-8></head><body></body></html>");
  d.close();
  d.title = w.name;
  await Promise.all(
    [...document.querySelectorAll<HTMLElement>('link[rel="stylesheet"], style')].map(
      (s) =>
        new Promise<void>((done) => {
          const c = s.cloneNode(true) as HTMLLinkElement;
          if (c.tagName === "LINK") {
            c.href = (s as HTMLLinkElement).href;
            c.onload = c.onerror = () => done();
          }
          d.head.append(c);
          if (c.tagName !== "LINK") done();
        }),
    ),
  );
  const own = d.createElement("style");
  own.textContent = paper;
  d.head.append(own);
  if (!titled) {
    const h = d.createElement("h1");
    h.textContent = w.name;
    box.prepend(h);
  }
  d.body.append(box);
  await Promise.all([d.fonts.ready, ...[...d.images].map((i) => i.decode().catch(() => {}))]);
  await d.fonts.ready;
  return f;
}
export async function print(w: Whose) {
  try {
    const f = await sheet(w);
    f.contentWindow!.addEventListener("afterprint", () => setTimeout(() => f.remove(), 500));
    f.contentWindow!.focus();
    f.contentWindow!.print();
  } catch (e) {
    fail(e);
  }
}

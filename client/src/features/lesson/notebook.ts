// A notebook from the web, as a page to read: its cells become the HTML the reader shows, with the outline beside it. What
// strangers wrote is cleaned on the way (../cells/prose.ts); what the cells gave is drawn where `data-given` stands.
import type { Doc, NotebookCell, TocItem } from "../../../../shared/types";
import { notebookAt } from "../../../../shared/notebooks";
import { esc } from "../notes/icons";
import { mathReady, tex } from "../notes/math";
import { html, seed, slug } from "../cells/prose";
import { dialectOf } from "./dialects";

/** Buttons that lead to other places where the notebook can be opened. It is open here. */
const badge =
  /colab-badge|colab_logo|\/badge[-_/.s]|badge\.svg|img\.shields\.io|open-in-kaggle|open_in_|\/buttons\/|GitHub-Mark|download_logo|jupyter_badge|deepnote\.com/i;
const plain = (s: string) => s.replace(/\s+/g, " ").trim().toLowerCase();

export async function dress(d: Doc): Promise<Doc> {
  const book = d.notebook!;
  seed(book.colors);
  const dialect = await dialectOf(d.ref);
  if (book.cells.some((c) => c.kind === "text" && /\$|\\begin\{|\\\(|\\\[/.test(c.source))) {
    tex("x", false);
    await mathReady();
  }
  const { origin, pathname } = new URL(book.page);
  const from = (href: string, base: string) => {
    try {
      // "/tree/main/x" in a text on GitHub means its own site; "x.png" the folder the notebook is in.
      return new URL(href, base).href;
    } catch {
      return "";
    }
  };
  const read = (c: NotebookCell) => {
    const picture = (href: string) => {
      const own = /^attachment:(.+)/i.exec(href)?.[1];
      if (own) return c.files?.[decodeURIComponent(own)] ? "/api/cells/data/" + c.files[decodeURIComponent(own)] : "";
      return /^(data|blob):/i.test(href) ? href : from(href, book.raw);
    };
    // In a document of its own nothing is fetched yet.
    return new DOMParser().parseFromString(html(dialect?.(c.source) ?? c.source, picture), "text/html").body;
  };
  const texts = new Map(book.cells.filter((c) => c.kind === "text").map((c) => [c, read(c)]));

  for (const b of texts.values()) for (const t of b.querySelectorAll(".tfo-notebook-buttons")) t.remove();

  /* The outline. Some use "#" for every section, some begin with "###": the largest there is opens a section. */
  const all = [...texts.values()].flatMap((b) => [...b.querySelectorAll<HTMLElement>("h1, h2, h3, h4, h5, h6")]);
  const first = all.find((h) => plain(h.textContent!) === plain(d.title));
  if (first && all.indexOf(first) < 2) {
    all.splice(all.indexOf(first), 1);
    first.remove();
  }
  const level = (h: HTMLElement) => Number(h.tagName[1]);
  const top = Math.min(6, ...all.map(level));
  const toc: TocItem[] = [];
  const names = new Map<string, string>();
  const used = new Set<string>();
  for (const h of all) {
    const title = h
      .textContent!.replace(/\s+/g, " ")
      .trim()
      .replace(/^Sidebar: /, "");
    if (!title || /^end sidebar$/i.test(title)) {
      h.remove();
      continue;
    }
    if (/^copyright\b/i.test(title)) {
      const p = h.ownerDocument.createElement("p");
      p.className = "fine";
      p.append(...h.childNodes);
      h.replaceWith(p);
      continue;
    }
    const s = slug(title) || "section";
    let id = s;
    for (let n = 2; used.has(id); n++) id = `${s}-${n}`;
    used.add(id);
    if (!names.has(s)) names.set(s, id);
    const depth = Math.min(3, level(h) - top + 1);
    const now = h.ownerDocument.createElement("h" + (depth + 1));
    now.id = id;
    now.append(...h.childNodes);
    // A heading that is a link to itself, or all bold, is a heading.
    h.replaceWith(now);
    if (depth < 3) toc.push({ id, title, depth });
  }

  for (const b of texts.values()) {
    for (const i of b.querySelectorAll("img")) {
      if (!badge.test(i.getAttribute("src") ?? "")) continue;
      let gone: Element = i;
      while (
        gone.parentElement !== b &&
        !plain(gone.parentElement!.textContent!) &&
        !gone.parentElement!.querySelector("img:not(:scope > *)")
      )
        gone = gone.parentElement!;
      gone.remove();
    }
    for (const a of b.querySelectorAll("a[href]")) {
      const href = a.getAttribute("href")!;
      if (href[0] === "#") {
        const id = names.get(slug(decodeURIComponent(href.slice(1)).replace(/-/g, " ")));
        if (!id) {
          a.replaceWith(...a.childNodes);
          continue;
        }
        a.className = "ref";
        (a as HTMLElement).dataset.ref = `${d.ref}#${id}`;
        a.removeAttribute("href");
        continue;
      }
      const to = from(href, /^\//.test(href) ? origin : origin + pathname);
      const other = to && notebookAt(to);
      if (other) {
        a.className = "ref";
        (a as HTMLElement).dataset.ref = other.ref + (new URL(to).hash.startsWith("#scrollTo") ? "" : new URL(to).hash);
        a.removeAttribute("href");
      } else {
        a.className = "ext";
        a.setAttribute("href", to);
        a.removeAttribute("target");
      }
      if (!plain(a.textContent!) && !a.querySelector("img, svg, video")) a.remove();
    }
    // A picture that stands alone is a figure: it can be looked at closely.
    for (const i of b.querySelectorAll("img")) {
      i.loading = "lazy";
      i.referrerPolicy = "no-referrer"; // some sites give their pictures to their own pages only
      const p = i.closest("p, center, div");
      if (!p || plain(p.textContent!) || p.querySelectorAll("img").length > 1 || i.closest("td, th, figure")) continue;
      const f = b.ownerDocument.createElement("figure");
      f.className = "fig";
      p.replaceWith(f);
      f.append(i);
    }
    for (const pre of b.querySelectorAll("pre")) {
      if (pre.closest(".code")) continue;
      const box = b.ownerDocument.createElement("div");
      box.className = "code bare";
      pre.replaceWith(box);
      pre.className = "code-text";
      box.append(pre);
    }
    for (const m of b.querySelectorAll(".math")) m.className = "math-block";
    for (const m of b.querySelectorAll("[data-tex]:not(.math-block)")) m.className = "math";
    for (const e of b.querySelectorAll("p, center, td, tr, table, .table"))
      if (!plain(e.textContent!) && !e.querySelector("img, video, audio, svg, hr, input")) e.remove();
  }

  const out = book.cells.map((c) => {
    if (c.kind === "text") return texts.get(c)!.innerHTML.trim();
    if (c.kind === "raw" || (!c.source.trim() && !c.outputs)) return "";
    const lines = c.source.trimEnd().split("\n").length;
    const code = `<pre class="code-text"><code>${c.html ?? esc(c.source)}</code></pre>`;
    // Folded code is called what its author called it, or what its first line says about it.
    const title = /^#\s*(?:@title\s*)?(?!hide)(.*?)\s*(?:\{.*)?$/.exec(c.source.split("\n")[0])?.[1];
    const given = c.outputs ? `<div class="given" data-given="${c.id}"></div>` : "";
    return `<div class="code cell" data-cell="${c.id}" data-lines="${lines}">${
      c.hidden
        ? `<details class="fold"><summary>${esc(title?.split(/[:.] /)[0].slice(0, 60) || "Code")}</summary>${code}</details>`
        : code
    }${given}</div>`;
  });
  return { ...d, toc, html: out.filter(Boolean).join("\n") };
}

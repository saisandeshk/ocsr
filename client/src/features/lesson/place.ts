// Where a reader is in a document: the heading above, how many blocks after it, and how far into that block (less than 0:
// above it, as at the top of a page).
// It stays right when the pane gets another width, the text another size, or the lesson is edited a little.
export type Place = { a?: string; n?: number; f?: number };
const BLOCKS = "h1, h2, h3, p, li, tr, .fig, .code, .math-block, .diagram";
const skip = (e: Element) => !(e as HTMLElement).offsetParent;

export function placeOf(view: HTMLElement, body: HTMLElement): Place {
  const top = view.getBoundingClientRect().top + 8;
  let a = "";
  let n = 0;
  for (const e of body.querySelectorAll<HTMLElement>(BLOCKS)) {
    if (skip(e)) continue;
    if (/^H[23]$/.test(e.tagName) && e.id) {
      const r = e.getBoundingClientRect();
      if (r.bottom > top) return { a, n: n + 1, f: (top - r.top) / r.height };
      a = e.id;
      n = 0;
      continue;
    }
    n++;
    const r = e.getBoundingClientRect();
    if (r.bottom > top) return { a, n, f: (top - r.top) / (r.height || 1) };
  }
  return { a, n, f: 1 };
}
export function goTo(view: HTMLElement, body: HTMLElement, p: Place, smooth = false): HTMLElement | null {
  const start = p.a ? body.querySelector<HTMLElement>(`[id="${CSS.escape(p.a)}"]`) : null;
  if (p.a && !start) return null;
  let e: HTMLElement | null = start;
  for (let d = start?.closest("details"); d; d = d.parentElement?.closest("details")) d.open = true;
  if (p.n) {
    const all = [...body.querySelectorAll<HTMLElement>(BLOCKS)].filter((x) => !skip(x));
    const i = start ? all.indexOf(start) : -1;
    e = all[Math.min(all.length - 1, i + p.n)] ?? e;
  }
  if (!e) return (view.scrollTo({ top: 0 }), null);
  const r = e.getBoundingClientRect();
  const v = view.getBoundingClientRect();
  const top = view.scrollTop + r.top - v.top + (p.f ? p.f * r.height - 8 : p.n ? -8 : -26);
  view.scrollTo({
    top,
    behavior: smooth && !matchMedia("(prefers-reduced-motion: reduce)").matches ? "smooth" : "instant",
  });
  return e;
}
/** Points at something for a moment. */
export const flash = (e: Element | null) => {
  if (!e) return;
  e.classList.remove("flash");
  void (e as HTMLElement).offsetWidth;
  e.classList.add("flash");
  setTimeout(() => e.classList.remove("flash"), 1700);
};

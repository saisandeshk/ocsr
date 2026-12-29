// Turns the server's HTML into a page you can work with: tools on the code, grades under the answers, a cover on what is to be predicted.
import { mount, unmount, type Component } from "svelte";
import type { Doc } from "../../../../shared/types";
import { finished } from "../../../../shared/progress";
import { progress } from "../../core/atlas.svelte";
import { prefs } from "../../core/prefs.svelte";
import Cell from "./Cell.svelte";
import Grade from "./Grade.svelte";
import Guess from "./Guess.svelte";
import type { Lab } from "./lab.svelte";
import type { Copy } from "./copy.svelte";
import Given from "./Given.svelte";
import Result from "./Result.svelte";
import Step from "./Step.svelte";
import Stepper from "./Stepper.svelte";

const LONG = 40;
export function alive(body: HTMLElement, d: Doc, lab: Lab, copy?: Copy): () => void {
  const made: Record<string, any>[] = [];
  const cells = new Map(d.cells.map((c) => [c.id, c]));
  const put = <P extends Record<string, any>>(C: Component<P>, target: Element, props: P, anchor?: Node) => {
    const m = mount(C, { target, props, anchor });
    made.push(m);
    return m;
  };
  const spot = (before: Element) => {
    const s = document.createElement("div");
    s.dataset.ours = "";
    before.before(s);
    return s;
  };

  // Programs whose output you are asked to predict: always, or those that come right after a "Pause and predict".
  const covered = new Set<Element>();
  const when = prefs.predict ?? "asked";
  if (when === "always") body.querySelectorAll(".code .out").forEach((o) => covered.add(o));
  else if (when === "asked")
    for (const p of body.querySelectorAll(".box-predict")) {
      let e = p.nextElementSibling;
      for (let n = 0; e && n < 4; n++, e = e.nextElementSibling) {
        if (e.matches("h2, h3, .step")) break;
        const o = e.querySelector(":scope > .out");
        if (e.matches(".code") && o) {
          covered.add(o);
          break;
        }
      }
    }

  for (const el of body.querySelectorAll<HTMLElement>(".code[data-cell]")) {
    const cell = cells.get(el.dataset.cell!);
    const bar = el.querySelector(".code-bar");
    if (!cell || !bar) continue;
    put(Cell, bar, { cell, lab });
    const out = el.querySelector<HTMLElement>(":scope > .out");
    const top = out?.querySelector(".out-bar");
    if (out && top && lab.runs(cell)) put(Result, top, { cell, lab });
    if (out && covered.has(out)) {
      const pre = out.querySelector<HTMLElement>("pre")!;
      pre.hidden = true;
      put(Guess, out, { truth: cell.output ?? pre.textContent ?? "", onshow: () => (pre.hidden = false) }, pre);
    }
    const lines = Number(el.dataset.lines) || 0;
    if (lines > LONG) {
      const b = document.createElement("button");
      b.className = "more";
      b.dataset.ours = "";
      b.textContent = `Show all ${lines} lines`;
      b.onclick = () => {
        el.classList.remove("folded");
        b.remove();
      };
      el.classList.add("folded");
      el.querySelector(".code-text")!.after(b);
    }
  }
  if (copy)
    for (const el of body.querySelectorAll<HTMLElement>(".code.cell")) {
      const cell = d.notebook!.cells.find((c) => c.id === el.dataset.cell)!;
      put(Step, el, { cell, copy, runs: d.notebook!.lang === "python" }, el.firstChild!);
      const given = el.querySelector(".given");
      if (given) put(Given, given, { cell, doc: d });
    }
  for (const list of body.querySelectorAll<HTMLElement>("ol.trace"))
    if (list.children.length > 2) put(Stepper, spot(list), { list });
  // An answer that has been opened can be graded. The row is made then: a lesson may have forty.
  const opened = (e: Event) => {
    const x = e.target as HTMLElement;
    const q = x.closest<HTMLElement>(".q[id]");
    if (!(x instanceof HTMLDetailsElement) || !x.open || !x.matches(".answer") || !q || q.dataset.graded) return;
    q.dataset.graded = "1";
    put(Grade, x, { id: `${d.ref}#${q.id}`, ref: d.ref });
  };
  body.addEventListener("toggle", opened, true);
  // What is wider than the page can be moved sideways with the arrow keys as well: it is reached with Tab, as long as it is too wide.
  const names: [string, string][] = [
    [".code-text", "Program"],
    [".out pre", "Output"],
    [".table", "Table"],
    [".math-block", "Formula"],
    [".diagram", "Diagram"],
  ];
  const wide = new ResizeObserver((l) => {
    for (const { target: e } of l) {
      const over = e.scrollWidth > e.clientWidth + 1;
      if (over === e.hasAttribute("tabindex")) continue;
      if (over) {
        e.setAttribute("tabindex", "0");
        e.setAttribute("role", "region");
        e.setAttribute("aria-label", `${names.find(([s]) => e.matches(s))![1]}, wider than the page`);
      } else for (const a of ["tabindex", "role", "aria-label"]) e.removeAttribute(a);
    }
  });
  for (const e of body.querySelectorAll(names.map(([s]) => s).join())) wide.observe(e);
  for (const li of body.querySelectorAll<HTMLElement>(".needs li, .steps li")) {
    const ref = li.querySelector<HTMLElement>("a.ref")?.dataset.ref?.split("#")[0];
    if (ref) li.classList.toggle("known", finished(progress.marks[ref]));
  }
  return () => {
    body.removeEventListener("toggle", opened, true);
    wide.disconnect();
    for (const m of made) void unmount(m);
  };
}

/** Copied formulas come out as TeX, and our own buttons not at all. */
export function copied(e: ClipboardEvent) {
  const s = getSelection();
  if (!s?.rangeCount || s.isCollapsed) return;
  const part = s.getRangeAt(0).cloneContents();
  if (!part.querySelector(".katex, .code, [data-ours]")) return;
  for (const x of part.querySelectorAll("[data-ours], .code-bar, .out-bar")) x.remove();
  for (const x of part.querySelectorAll<HTMLElement>(".math-block"))
    x.replaceChildren(document.createTextNode(`$$${x.dataset.tex}$$`));
  for (const x of part.querySelectorAll<HTMLElement>(".math"))
    x.replaceChildren(document.createTextNode(`$${x.dataset.tex}$`));
  if (part.querySelector(".katex")) return;
  const holder = document.createElement("div");
  holder.style.cssText = "position:fixed;left:-9999px;white-space:pre-wrap";
  holder.append(part);
  document.body.append(holder);
  e.clipboardData!.setData("text/plain", holder.innerText.replace(/\n{3,}/g, "\n\n"));
  e.clipboardData!.setData("text/html", holder.innerHTML);
  holder.remove();
  e.preventDefault();
}

<script lang="ts">
  // HTML a library made, cleaned, behind a wall for styles: its rules stay inside, the page's stay out. Tables look like the desk's.
  import DOMPurify from "dompurify";
  import { openLink } from "../../core/desk.svelte";
  import { look } from "../../core/prefs.svelte";
  import { fail } from "../../core/toast.svelte";
  import css from "./table.css?raw";
  import { own } from "./wheel";
  let { text, counted }: { text: string; /** Its size is said elsewhere. */ counted?: boolean } = $props();
  const number = /^\s*(?:[-+]?(?:\d[\d,_]*\.?\d*|\.\d+)(?:e[-+]?\d+)?%?|nan|[-+]?inf|<NA>|NaT|None|\.\.\.|…|)\s*$/i;
  /** Columns of words begin at the left. pandas sets everything as if it were a number. */
  function align(t: HTMLTableElement) {
    if (t.querySelector("[colspan], [rowspan]")) return;
    const rows = [...t.rows];
    const body = rows.filter((r) => r.querySelector("td")).slice(0, 60);
    const wide = Math.max(0, ...rows.slice(0, 2).map((r) => r.cells.length));
    for (let c = 0; c < wide; c++) {
      const cells = body.map((r) => r.cells[c]).filter((x) => x?.tagName === "TD");
      if (!cells.length || cells.every((x) => number.test(x.textContent!))) continue;
      for (const r of rows) r.cells[c]?.classList.add("words");
    }
  }
  /** Where a style colored only the ground, the words get what can be read on it. */
  function legible(root: ShadowRoot) {
    const base = getComputedStyle(root.host).color;
    for (const x of [...root.querySelectorAll<HTMLElement>("td, th, mark, span")].slice(0, 1500)) {
      x.style.removeProperty("--on");
      const s = getComputedStyle(x);
      const m = /^rgba?\((\d+), (\d+), (\d+)(?:, ([\d.]+))?\)$/.exec(s.backgroundColor);
      if (!m || Number(m[4] ?? 1) < 0.6 || (x.style.color && !x.classList.contains("on")) || s.color !== base) continue;
      x.classList.add("on");
      x.style.color = 0.3 * +m[1] + 0.59 * +m[2] + 0.11 * +m[3] > 140 ? "#18181b" : "#fafafa";
    }
  }
  function fill(host: HTMLElement) {
    const root = host.shadowRoot ?? host.attachShadow({ mode: "open" });
    // Styles go around the cleaning, which would drop a sheet for a tag in one of its comments. As a sheet's text they
    // can do nothing but style, and only what is in here.
    const raw = new DOMParser().parseFromString(text, "text/html");
    const sheets = [...raw.querySelectorAll("style")].map((s) => (s.remove(), s.textContent!));
    const clean = DOMPurify.sanitize(raw.body, {
      RETURN_DOM_FRAGMENT: true,
      FORBID_TAGS: ["form", "button", "select", "textarea"],
      ADD_TAGS: ["use"],
    })!;
    for (const x of clean.querySelectorAll('[class*="colab-df-buttons"], .colab-df-convert')) x.remove();
    if (counted) for (const x of clean.querySelectorAll(".dataframe + p")) x.remove();
    const style = document.createElement("style");
    style.textContent = [css, ...sheets].join("\n");
    root.replaceChildren(style, clean);
    root.querySelectorAll("table").forEach(align);
    $effect(() => {
      look.dark;
      for (const x of root.querySelectorAll<HTMLElement>(".on")) x.style.color = "";
      legible(root);
    });
    const click = (e: Event) => {
      const a = (e.target as HTMLElement).closest?.("a");
      const href = a?.getAttribute("href");
      if (!href) return;
      e.preventDefault();
      if (/^https?:/.test(href)) void openLink(href).catch(fail);
    };
    root.addEventListener("click", click);
    return () => root.removeEventListener("click", click);
  }
</script>

<div {@attach own}><span {@attach fill}></span></div>

<style>
  div {
    max-height: 560px;
    overflow: auto;
    contain: layout paint;
  }
  span {
    display: block;
  }
</style>

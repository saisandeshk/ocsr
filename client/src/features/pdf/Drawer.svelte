<script lang="ts" module>
  export type Shelf = "contents" | "pages" | "marks" | "cited" | "found";
</script>

<script lang="ts">
  // Beside the pages: the contents (following where you are), small pictures of the pages, your marks, the papers that this
  // one cites, and what find has found.
  import { ArrowUpRight, ChevronRight, Copy, Milestone, Trash2, X } from "@lucide/svelte";
  import type { Highlight } from "../../../../shared/pdf";
  import { roadmap } from "../../core/atlas.svelte";
  import { fail, toast } from "../../core/toast.svelte";
  import { arrows } from "../../ui/strip";
  import Button from "../../ui/Button.svelte";
  import { tip } from "../../ui/tip";
  import { followBook, through } from "../course/course.svelte";
  import { openRoute } from "../route/route.svelte";
  import { NOWHERE } from "./pointing.svelte";
  import type { Reading } from "./reading.svelte";
  import Rows from "./Rows.svelte";
  import Thumb from "./Thumb.svelte";
  let {
    r,
    shelf = $bindable(),
    onpick,
    onclose,
  }: {
    r: Reading;
    shelf: Shelf;
    /** Something was chosen: a drawer that covers the page gets out of the way. */ onpick: () => void;
    onclose: () => void;
  } = $props();
  const outline = $derived(r.info?.outline || []);
  void roadmap.load();
  /** The route that leads through this book, if somebody follows it. */
  const route = $derived(through(r.id));
  const tabs = $derived([
    ["contents", "Contents"],
    ["pages", "Pages"],
    ["marks", "Marks"],
    ...(r.pointing.paper?.entries.length ? [["cited", "Cited"]] : []),
    ...(r.find.open ? [["found", "Found"]] : []),
  ] as [Shelf, string][]);

  let filter = $state("");
  let turned = $state<Record<number, boolean>>({});
  /** The headings above the one you are in. */
  const trail = $derived.by(() => {
    const s = new Set<number>();
    let d = Infinity;
    for (let i = r.heading; i >= 0 && d > 0; i--)
      if (outline[i].depth < d) {
        s.add(i);
        d = outline[i].depth;
      }
    return s;
  });
  const shown = $derived.by(() => {
    const q = filter.trim().toLowerCase().split(/\s+/).filter(Boolean);
    if (q.length)
      return outline
        .map((h, i) => ({ h, i, kids: false, open: false, depth: 0 }))
        .filter(({ h }) => {
          const t = `${h.no || ""} ${h.title}`.toLowerCase();
          return q.every((w) => t.includes(w));
        });
    const out: { h: (typeof outline)[0]; i: number; kids: boolean; open: boolean; depth: number }[] = [];
    let hide = Infinity;
    outline.forEach((h, i) => {
      if (h.depth > hide) return;
      hide = Infinity;
      const kids = (outline[i + 1]?.depth ?? 0) > h.depth;
      const open = kids && (turned[i] ?? (trail.has(i) || outline.length < 26));
      out.push({ h, i, kids, open, depth: h.depth });
      if (kids && !open) hide = h.depth;
    });
    return out;
  });
  const now = $derived(shown.findLastIndex((x) => trail.has(x.i)));

  const COLS = 2;
  const tile = $derived.by(() => {
    const s = [...(r.info?.sizes || [[1, 3, 4]])].sort((a, b) => b[0] - a[0])[0];
    return Math.min(170, Math.round((r.turn % 180 ? s[1] / s[2] : s[2] / s[1]) * 108));
  });
  const leaves = $derived(
    Array.from({ length: Math.ceil((r.info?.pages || 0) / COLS) }, (_, i) =>
      Array.from({ length: COLS }, (_, k) => i * COLS + k + 1).filter((n) => n <= r.info!.pages),
    ),
  );

  const entries = $derived(r.pointing.paper?.entries ?? []);
  const opened = $derived(r.info?.cited ?? []);
  let busy = $state(-1);
  async function get(i: number) {
    busy = i;
    try {
      const c = await r.pointing.find(i);
      if (c) r.pointing.bring(c);
      else toast(NOWHERE, { action: { label: "Search the web", run: () => r.pointing.search(entries[i]) } });
    } catch (e) {
      fail(e);
    } finally {
      busy = -1;
    }
  }
  const markdown = (m: Highlight) =>
    `> ${m.text.replace(/\n+/g, "\n> ")}\n>\n> p. ${r.label(m.from[0])}${m.kind === "question" ? " (question)" : ""}${m.note ? `\n\n${m.note}` : ""}`;
  async function copyAll() {
    await navigator.clipboard.writeText(`# ${r.info!.title}\n\n${r.marks.map(markdown).join("\n\n")}\n`);
    toast(`Copied ${r.marks.length} ${r.marks.length === 1 ? "mark" : "marks"} as Markdown`, { kind: "ok" });
  }
</script>

<aside aria-label="About this book">
  <header>
    <div class="shelves" role="tablist" aria-label="About this book" {@attach arrows}>
      {#each tabs as [id, name]}<button
          role="tab"
          tabindex={shelf === id ? 0 : -1}
          aria-selected={shelf === id}
          onclick={() => (shelf = id)}
        >
          {name}{#if id === "marks" && r.marks.length}<span class="num">{r.marks.length}</span>{/if}
        </button>{/each}
    </div>
    <span class="gap"></span><Button look="quiet" size="s" icon={X} label="Close" onclick={onclose} />
  </header>
  {#if shelf === "contents"}
    {#if outline.length}
      {#if outline.length > 20}<input
          type="search"
          bind:value={filter}
          placeholder="Find a heading"
          aria-label="Find a heading"
          spellcheck="false"
          onkeydown={(e) => {
            if (e.key === "Escape" && filter) {
              e.stopPropagation();
              filter = "";
            }
            if (e.key === "Enter" && shown[0]) {
              r.jump({ ...shown[0].h, at: undefined, mark: true });
              onpick();
            }
          }}
        />{/if}
      {#if outline.length > 3 && !filter && roadmap.own}<button
          class="follow"
          onclick={() => (route ? void openRoute(route) : followBook(r.id))}
        >
          <Milestone size={14} strokeWidth={1.75} /><span class="cut">
            {route ? "Your route through it" : "Follow it, chapter by chapter"}
          </span>
        </button>{/if}
      <Rows items={shown} height={28} at={filter ? -1 : now} label="Contents">
        {#snippet row(x)}
          <div
            class={["head", { now: x.i === r.heading, top: x.depth === 0 }]}
            style:padding-left={x.depth * 13 + "px"}
          >
            {#if x.kids}<button
                class="fold"
                aria-label={x.open ? "Close" : "Open"}
                aria-expanded={x.open}
                onclick={() => (turned[x.i] = !x.open)}
              >
                <ChevronRight size={12} />
              </button>{:else}<span class="fold"></span>{/if}
            <button
              class="go"
              aria-current={x.i === r.heading ? "true" : undefined}
              onclick={() => {
                r.jump({ page: x.h.page, y: x.h.y, mark: true });
                onpick();
              }}
              {@attach tip(x.h.title.length + x.depth * 2 > 30 ? x.h.title : "")}
            >
              {#if x.h.no}<b class="num">{x.h.no}</b>{/if}<span class="cut">{x.h.title}</span><span class="num at">
                {r.label(x.h.page)}
              </span>
            </button>
          </div>{/snippet}
      </Rows>
      {#if filter && !shown.length}<p class="none">
          No heading says that. Find in the book looks through every page.
        </p>{/if}
    {:else}<p class="none">
        {r.info?.read === false
          ? "Reading the headings…"
          : "This file has no contents, and no headings that could be made out."}
      </p>{/if}
  {:else if shelf === "pages"}
    <Rows items={leaves} height={tile + 30} at={Math.floor((r.here.page - 1) / COLS)} label="Pages" pad={10}>
      {#snippet row(two)}<div class="leaves">
          {#each two as n (n)}<button
              class={["leaf", { now: n === r.here.page }]}
              aria-label={`Page ${r.label(n)}`}
              onclick={() => {
                r.jump({ page: n });
                onpick();
              }}
            >
              <span class="face" style:height={tile + "px"}><Thumb id={r.id} {n} dark={r.dark} /></span><span
                class="num"
              >
                {r.label(n)}
              </span>
            </button>{/each}
        </div>{/snippet}
    </Rows>
  {:else if shelf === "marks"}
    {#if r.marks.length}<ul>
        {#each r.marks as m (m.id)}<li class={m.kind}>
            <button
              class="mark"
              onclick={() => {
                r.jump({ page: m.from[0], at: m.from[1], end: m.to[0] === m.from[0] ? m.to[1] : 1e9 });
                onpick();
              }}
            >
              <span class="said">{m.text}</span>{#if m.note}<span class="note">{m.note}</span>{/if}<span class="num">
                {m.kind === "question" ? "Question · " : ""}p. {r.label(m.from[0])}
              </span>
            </button><span class="drop">
              <Button look="quiet" size="s" icon={Trash2} label="Remove" onclick={() => r.unmark(m)} />
            </span>
          </li>{/each}
      </ul>
      <footer><Button look="quiet" size="s" icon={Copy} onclick={copyAll}>Copy all as Markdown</Button></footer>
    {:else}<p class="none">
        Select text on a page to highlight it, mark it as a question or write a note. It is kept here.
      </p>{/if}
  {:else if shelf === "cited"}
    <div class="cited">
      {#if opened.length}<h4 class="label">Opened from here</h4>
        <ul>
          {#each opened as c (c.entry)}<li>
              <button class="paper" onclick={() => r.pointing.bring(c)}>
                <span class="name">{c.title}</span>{#if c.by}<span class="num">{c.by}</span>{/if}
              </button>
            </li>{/each}
        </ul>
        <h4 class="label">All of them</h4>{/if}
      <ul>
        {#each entries as e, i}<li>
            <button
              class="paper"
              onclick={() => {
                r.jump({ page: e.page, at: e.at, end: e.end });
                onpick();
              }}
            >
              <span class="name">{e.title ?? e.text}</span>{#if e.title}<span class="num cut">
                  {[e.label && `[${e.label}]`, e.authors?.split(/,| and /)[0], e.year].filter(Boolean).join(" ")}
                </span>{/if}
            </button><span class="drop">
              <Button look="quiet" size="s" icon={ArrowUpRight} label="Open" busy={busy === i} onclick={() => get(i)} />
            </span>
          </li>{/each}
      </ul>
    </div>
  {:else if r.find.hits.length}
    <Rows items={r.find.hits} height={50} at={r.find.i} label="Found">
      {#snippet row(h, i)}<button
          class={["hit", { now: i === r.find.i }]}
          onclick={() => {
            r.pickHit(i);
            onpick();
          }}
        >
          <span class="said">
            {h.line.slice(0, h.in[0])}<b>{h.line.slice(h.in[0], h.in[1])}</b>{h.line.slice(h.in[1])}
          </span><span class="num at">{r.label(h.page)}</span>
        </button>{/snippet}
    </Rows>
  {:else}<p class="none">
      {r.find.busy ? "Looking…" : r.find.q ? "Nothing found." : "What you look for with find is listed here."}
    </p>{/if}
</aside>

<style>
  aside {
    display: flex;
    flex-direction: column;
    height: 100%;
    min-width: 0;
    background: var(--bg);
  }
  header {
    display: flex;
    align-items: center;
    flex: none;
    height: var(--h-tool);
    padding: 0 4px 0 6px;
    border-bottom: 1px solid var(--line);
  }
  .shelves {
    display: flex;
    height: 100%;
  }
  .gap {
    flex: 1;
  }
  header [role="tab"] {
    position: relative;
    height: 100%;
    padding: 0 7px;
    color: var(--ink-4);
    font: 450 12px/1 var(--sans);
    white-space: nowrap;
  }
  header [role="tab"]:hover {
    color: var(--ink-2);
  }
  header [aria-selected="true"] {
    color: var(--ink);
  }
  header [aria-selected="true"]::after {
    content: "";
    position: absolute;
    left: 7px;
    right: 7px;
    bottom: -1px;
    height: 2px;
    border-radius: 2px 2px 0 0;
    background: var(--path);
  }
  header .num {
    margin-left: 5px;
  }
  input {
    flex: none;
    height: 28px;
    margin: 8px 8px 2px;
    padding: 0 9px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-2);
    background: var(--surface);
    color: var(--ink);
    font: 400 12.5px var(--sans);
    outline: none;
  }
  input:focus {
    border-color: var(--path-line);
  }
  .head {
    position: relative;
    display: flex;
    align-items: center;
    height: 28px;
    margin: 0 6px 0 2px;
    border-radius: var(--r-2);
    color: var(--ink-3);
    font: 400 12.5px/1 var(--sans);
  }
  .head:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .top {
    color: var(--ink-2);
  }
  .head.now {
    color: var(--ink);
    background: var(--path-soft);
  }
  .head.now::before,
  .hit.now::before {
    content: "";
    position: absolute;
    left: 0;
    top: 6px;
    bottom: 6px;
    width: 2px;
    border-radius: 2px;
    background: var(--path);
  }
  .fold {
    display: grid;
    place-items: center;
    flex: none;
    width: 20px;
    height: 100%;
    color: var(--ink-4);
  }
  .fold:hover {
    color: var(--ink);
  }
  .fold :global(svg) {
    transition: transform var(--fast);
  }
  .fold[aria-expanded="true"] :global(svg) {
    transform: rotate(90deg);
  }
  .go {
    display: flex;
    align-items: baseline;
    gap: 7px;
    flex: 1;
    min-width: 0;
    height: 100%;
    line-height: 28px;
  }
  .go .cut {
    flex: 1;
  }
  .go b {
    font-weight: 450;
  }
  .at {
    padding: 0 7px 0 4px;
    font-size: 11px;
  }
  .leaves {
    display: grid;
    grid-template-columns: repeat(2, 108px);
    justify-content: center;
    gap: 16px;
  }
  .leaf {
    display: grid;
    justify-items: center;
    align-content: start;
    gap: 5px;
  }
  .face {
    width: 108px;
    overflow: hidden;
    border-radius: 2px;
    background: var(--surface);
    box-shadow: 0 0 0 1px var(--line-2);
  }
  .leaf:hover .face {
    box-shadow: 0 0 0 1px var(--line-3);
  }
  .leaf.now .face {
    box-shadow: 0 0 0 2px var(--path);
  }
  .leaf .num {
    font-size: 11px;
  }
  .leaf.now .num {
    color: var(--ink);
  }
  ul {
    flex: 1;
    min-height: 0;
    overflow: auto;
    padding: 8px 8px 16px;
    display: grid;
    align-content: start;
    gap: 2px;
  }
  li {
    position: relative;
    border-radius: var(--r-2);
  }
  li:hover {
    background: var(--hover);
  }
  .cited {
    flex: 1;
    min-height: 0;
    overflow: auto;
    padding-bottom: 12px;
  }
  .cited ul {
    overflow: visible;
    padding: 6px 8px;
  }
  .cited li {
    content-visibility: auto;
    contain-intrinsic-height: auto 50px;
  }
  .cited li::before {
    content: none;
  }
  .label {
    padding: 14px 16px 0;
  }
  .paper {
    display: grid;
    gap: 3px;
    width: 100%;
    padding: 6px 8px 7px;
  }
  .paper .num {
    font-size: 11px;
  }
  .name {
    display: -webkit-box;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    overflow: hidden;
    color: var(--ink-2);
    font: 400 12.5px/1.45 var(--sans);
    overflow-wrap: anywhere;
  }
  .paper:hover .name {
    color: var(--ink);
  }
  .mark {
    display: grid;
    gap: 5px;
    width: 100%;
    padding: 8px 10px 9px 13px;
  }
  li::before {
    content: "";
    position: absolute;
    left: 4px;
    top: 10px;
    bottom: 10px;
    width: 2px;
    border-radius: 2px;
    background: var(--path);
  }
  li.question::before {
    background: var(--warn);
  }
  .said {
    display: -webkit-box;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 3;
    line-clamp: 3;
    overflow: hidden;
    color: var(--ink-2);
    font: 400 12.5px/1.45 var(--sans);
    overflow-wrap: anywhere;
  }
  .note {
    color: var(--ink);
    font: 400 12.5px/1.45 var(--sans);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .mark .num {
    font-size: 11px;
  }
  .drop {
    position: absolute;
    top: 4px;
    right: 4px;
    opacity: 0;
    background: var(--hover);
    border-radius: var(--r-2);
  }
  li:hover .drop,
  .drop:focus-within {
    opacity: 1;
  }
  .hit {
    position: relative;
    display: flex;
    align-items: flex-start;
    gap: 6px;
    width: calc(100% - 12px);
    height: 48px;
    margin: 0 6px;
    padding: 6px 2px 0 9px;
    border-radius: var(--r-2);
  }
  .hit:hover {
    background: var(--hover);
  }
  .hit.now {
    background: var(--path-soft);
  }
  .hit .said {
    flex: 1;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    color: var(--ink-3);
  }
  .hit b {
    color: var(--ink);
    font-weight: 600;
  }
  .hit .at {
    padding-top: 2px;
  }
  footer {
    flex: none;
    padding: 5px 6px;
    border-top: 1px solid var(--line);
  }
  .follow {
    display: flex;
    align-items: center;
    gap: 9px;
    flex: none;
    height: 32px;
    margin: 6px 8px 2px;
    padding: 0 9px;
    border-radius: var(--r-2);
    color: var(--ink-2);
    font: 500 13px/1 var(--sans);
  }
  .follow:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .follow :global(svg) {
    flex: none;
    color: var(--path);
  }
  .none {
    padding: 18px 16px;
    color: var(--ink-4);
  }
</style>

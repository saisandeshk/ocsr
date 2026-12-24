<script lang="ts">
  // Everything you wrote down, in every workspace. Type to search, arrow keys to move, Enter to open a note in its place.
  import { Copy, Download, Ellipsis, Printer, Search } from "@lucide/svelte";
  import type { NoteGroup } from "../../../../shared/notes";
  import { api } from "../../core/api";
  import { on } from "../../core/events.svelte";
  import { route, go } from "../../core/router.svelte";
  import Button from "../../ui/Button.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { onColor, paint } from "./color";
  import { openNote } from "./found";
  import { iconOf } from "./icons";
  import { html } from "./markdown";
  import { onMath } from "./math";
  import { loaded } from "./notes.svelte";
  import { visit } from "./place";
  import "./prose.css";
  const kinds: [string, string][] = [
    ["lesson", "Lessons"],
    ["video", "Videos"],
    ["site", "Websites"],
    ["pdf", "PDFs"],
    ["exercise", "Exercises"],
    ["problem", "Problems"],
    ["topic", "Topics"],
    ["code", "Code"],
  ];
  let q = $state(route.query.get("q") || "");
  let kind = $state(route.query.get("kind") || "");
  let groups = $state.raw<NoteGroup[] | null>(null);
  let counts = $state.raw<Record<string, number>>({});
  let full = $state<Record<string, boolean>>({});
  let failed = $state("");
  let show = $state(20);
  let drawn = $state(0);
  let box: HTMLInputElement;
  let main: HTMLElement;
  const shown = $derived((groups || []).slice(0, show));
  const words = $derived(q.toLowerCase().split(/\s+/).filter(Boolean));
  async function load(quiet = false) {
    const text = q.trim();
    const of = kind;
    try {
      await loaded?.save();
      const r = await api.get<{ groups: NoteGroup[]; counts: Record<string, number> }>(
        `/notes?counts=1&q=${encodeURIComponent(text)}&kind=${of}`,
      );
      if (text !== q.trim() || of !== kind) return;
      for (const g of r.groups) if (quiet && full[g.id]) g.blocks = (await all(g.id))?.blocks || g.blocks;
      groups = r.groups;
      counts = r.counts;
      failed = "";
    } catch (e: any) {
      failed = e.message;
    }
  }
  const all = async (id: string) =>
    (await api.get<NoteGroup[]>(`/notes?workspace=${id}&q=${encodeURIComponent(q.trim())}&kind=${kind}`))[0];
  async function more(g: NoteGroup) {
    full[g.id] = true;
    const x = await all(g.id).catch(() => null);
    if (x) groups = groups!.map((y) => (y.id === g.id ? x : y));
  }
  $effect(() => {
    q;
    kind;
    full = {};
    show = 20;
    go(
      `/notes${q.trim() || kind ? "?" + new URLSearchParams({ ...(q.trim() ? { q: q.trim() } : {}), ...(kind ? { kind } : {}) }) : ""}`,
      { replace: true, still: true },
    );
    const t = setTimeout(load, groups ? 60 : 0);
    return () => clearTimeout(t);
  });
  $effect(() => {
    const again = () => drawn++;
    const off = [
      onColor(again),
      onMath(again),
      on("files", (e) => {
        if (e.paths.includes("notes.md")) void load(true);
      }),
      on("reconnected", () => void load(true)),
      on("workspaces", () => void load(true)),
    ];
    return () => off.forEach((f) => f());
  });

  const ago = (at: number) => {
    const d = (Date.now() - at) / 86_400_000;
    const day = new Date(at);
    return d < 1 && day.getDate() === new Date().getDate()
      ? "Today"
      : d < 2
        ? "Yesterday"
        : day.toLocaleDateString("en-GB", { day: "numeric", month: "short", ...(d > 300 ? { year: "numeric" } : {}) });
  };
  /** Fills a block and marks the words that were searched for. */
  const fill = (text: string, id: string) => (node: HTMLElement) => {
    drawn;
    node.innerHTML = html(text, id);
    paint(node);
    for (const i of node.querySelectorAll("img"))
      i.onerror = () => i.replaceWith(`${i.alt || "A picture"} is not there`);
    if (!words.length) return;
    const walk = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
    const hits: [Text, number, number][] = [];
    for (let t = walk.nextNode() as Text | null; t; t = walk.nextNode() as Text | null) {
      if (t.parentElement!.closest(".katex")) continue;
      const low = t.data.toLowerCase();
      for (const w of words)
        for (let i = low.indexOf(w); i >= 0; i = low.indexOf(w, i + w.length)) hits.push([t, i, i + w.length]);
    }
    const ranges = hits.map(([t, a, b]) => {
      const r = new Range();
      r.setStart(t, a);
      r.setEnd(t, b);
      return r;
    });
    const mark = (CSS.highlights.get("found") || CSS.highlights.set("found", new Highlight()).get("found"))!;
    ranges.forEach((r) => mark.add(r));
    return () => ranges.forEach((r) => mark.delete(r));
  };
  function click(e: MouseEvent, g: NoteGroup, line: number) {
    const a = (e.target as HTMLElement).closest("a");
    if (a) {
      e.preventDefault();
      void visit(a.getAttribute("href")!, {
        workspace: g.id,
        title: a.querySelector("span")?.textContent || a.textContent!.trim(),
        quote: a.closest("blockquote")?.textContent?.replace(a.textContent!, "").trim(),
      });
    } else if (!getSelection()?.toString()) void openNote(g.id, line);
  }
  function key(e: KeyboardEvent) {
    const list = [...main.querySelectorAll<HTMLElement>("[data-stop]")];
    const i = list.indexOf(document.activeElement as HTMLElement);
    const to = (n: number) => {
      e.preventDefault();
      if (n < 0) {
        box.focus();
        main.scrollTo({ top: 0 });
      } else {
        list[n]?.focus({ preventScroll: true });
        list[n]?.scrollIntoView({ block: "nearest" });
      }
    };
    if (e.key === "ArrowDown") to(i + 1);
    else if (e.key === "ArrowUp" && i >= 0) to(i - 1);
    else if (e.key === "Escape") {
      if (i >= 0) to(-1);
      else if (q) q = "";
      else if (kind) kind = "";
      else history.back();
    } else if (i >= 0 && e.key.length === 1 && !e.ctrlKey && !e.altKey && !e.metaKey && e.key !== " ") box.focus();
    else return;
  }
  const items = (g: NoteGroup) => (): Item[] => [
    { label: "Copy as Markdown", icon: Copy, run: async () => (await import("./export")).copy(g) },
    { label: "Download as Markdown", icon: Download, run: async () => (await import("./export")).download(g) },
    { label: "Print, or save as PDF", icon: Printer, run: async () => (await import("./export")).print(g) },
  ];
  const sentinel = (node: HTMLElement) => {
    const o = new IntersectionObserver(
      (e) => {
        if (e[0].isIntersecting) show += 20;
      },
      { root: main, rootMargin: "800px" },
    );
    o.observe(node);
    return () => o.disconnect();
  };
</script>

<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<main bind:this={main} onkeydown={key}>
  <div class="page">
    <div class="top">
      <label>
        <Search size={16} strokeWidth={1.75} /><!-- svelte-ignore a11y_autofocus --><input
          autofocus
          bind:this={box}
          bind:value={q}
          placeholder="Search all your notes"
          aria-label="Search all your notes"
          spellcheck="false"
          autocomplete="off"
        />
      </label>
      {#if Object.keys(counts).length}<div class="kinds" role="group" aria-label="Where it came from">
          <button aria-pressed={!kind} onclick={() => (kind = "")}>
            Everything
          </button>{#each kinds.filter(([k]) => counts[k] || k === kind) as [k, name]}{const Icon = $derived(
              iconOf(k),
            )}<button aria-pressed={kind === k} onclick={() => (kind = kind === k ? "" : k)}>
              <Icon size={13} strokeWidth={1.75} />{name}<span class="num">{counts[k] || 0}</span>
            </button>{/each}
        </div>{/if}
    </div>
    {#if failed}<div class="state">
        <h2>Your notes did not load</h2>
        <p>{failed}</p>
        <Button onclick={() => load()}>Try again</Button>
      </div>
    {:else if groups && !groups.length}<div class="state">
        {#if q.trim() || kind}<h2>Nothing matches</h2>
          <p>
            {q.trim()
              ? `No note has “${q.trim()}”${kind ? " in what came from there" : ""}.`
              : "Nothing was noted from there yet."}
          </p>
          <Button
            onclick={() => {
              q = "";
              kind = "";
              box.focus();
            }}
          >
            Show everything
          </Button>
        {:else}<h2>No notes yet</h2>
          <p>
            Open a workspace and press Ctrl Shift N to write. Or select something in a lesson, a video or a page and add
            it: each note remembers where it came from.
          </p>
          <Button onclick={() => go("/")}>Go to the desk</Button>{/if}
      </div>{/if}
    {#each failed ? [] : shown as g (g.id)}
      <section data-path={g.path || "none"}>
        <header>
          <button class="name" data-stop onclick={() => openNote(g.id)}><span class="cut">{g.name}</span></button><span
            class="when num"
          >
            {ago(g.at)}
          </span><Menu items={items(g)} align="end" width={210}>
            {#snippet button({ toggle, open })}<Button
                look="quiet"
                size="s"
                icon={Ellipsis}
                label="Take these notes out"
                pressed={open}
                onclick={toggle}
              />{/snippet}
          </Menu>
        </header>
        {#each g.blocks as b (b.line)}<div
            class="block prose"
            data-stop
            role="link"
            tabindex="-1"
            aria-label="Open in {g.name}"
            onclick={(e) => click(e, g, b.line)}
            onkeydown={(e) => {
              if (e.key === "Enter" && e.target === e.currentTarget) void openNote(g.id, b.line);
            }}
            {@attach fill(b.text, g.id)}
          ></div>{/each}
        {#if g.total > g.blocks.length}<button class="more" data-stop onclick={() => more(g)}>
            {g.total - g.blocks.length} more
          </button>{/if}
      </section>
    {/each}
    {#if groups && groups.length > show}<div {@attach sentinel}></div>{/if}
  </div>
</main>

<style>
  main {
    height: 100%;
    overflow: auto;
    scrollbar-gutter: stable;
    background: var(--surface);
    container-type: inline-size;
    scroll-padding: 120px 0 40px;
  }
  .page {
    width: min(780px, 100%);
    margin: 0 auto;
    padding: 0 32px 80px;
  }
  .top {
    position: sticky;
    top: 0;
    z-index: 3;
    margin: 0 -14px;
    padding: 28px 14px 12px;
    background: linear-gradient(var(--surface) calc(100% - 10px), transparent);
  }
  label {
    display: flex;
    align-items: center;
    gap: 11px;
    height: 44px;
    padding: 0 14px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-3);
    background: var(--bg);
    color: var(--ink-4);
    transition: border-color var(--fast);
  }
  label:focus-within {
    border-color: var(--path-mid);
  }
  input {
    flex: 1;
    min-width: 0;
    height: 100%;
    border: 0;
    outline: none;
    background: none;
    color: var(--ink);
    font: 400 15px var(--sans);
  }
  input::placeholder {
    color: var(--ink-4);
  }
  .kinds {
    display: flex;
    gap: 2px;
    margin-top: 10px;
    overflow-x: auto;
    scrollbar-width: none;
  }
  .kinds button {
    display: flex;
    align-items: center;
    gap: 6px;
    flex: none;
    height: 26px;
    padding: 0 9px;
    border-radius: var(--r-2);
    color: var(--ink-3);
    font: 450 12.5px/1 var(--sans);
    transition:
      background var(--fast),
      color var(--fast);
  }
  .kinds button:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .kinds [aria-pressed="true"] {
    background: var(--press);
    color: var(--ink);
  }
  section {
    padding: 22px 0 6px;
  }
  header {
    display: flex;
    align-items: center;
    gap: 8px;
    height: 34px;
    margin-bottom: 4px;
  }
  .name {
    display: flex;
    align-items: center;
    min-width: 0;
    padding: 4px 8px 4px 0;
    border-radius: var(--r-2);
    color: var(--ink);
    font: 600 15px/1.4 var(--sans);
    letter-spacing: -0.012em;
  }
  .name::before {
    content: "";
    flex: none;
    width: 3px;
    height: 15px;
    margin-right: 11px;
    border-radius: 2px;
    background: var(--path);
  }
  .name:hover {
    text-decoration: underline;
    text-decoration-color: var(--line-3);
    text-underline-offset: 4px;
  }
  .when {
    margin-left: auto;
    white-space: nowrap;
  }
  .block {
    position: relative;
    margin: 0 -14px;
    padding: 9px 14px;
    border-radius: var(--r-3);
    font-size: 14.5px;
    line-height: 1.62;
    cursor: pointer;
    transition: background var(--fast);
    content-visibility: auto;
    contain-intrinsic-size: auto 60px;
  }
  .block:hover {
    background: var(--bg);
  }
  .block:focus-visible {
    outline: 2px solid var(--path);
    outline-offset: -2px;
    background: var(--bg);
  }
  .more {
    height: 28px;
    margin: 4px 0 0 -8px;
    padding: 0 8px;
    border-radius: var(--r-2);
    color: var(--ink-3);
    font: 450 12.5px/1 var(--sans);
  }
  .more:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .state {
    display: grid;
    justify-items: center;
    gap: 8px;
    padding: 12vh 16px 0;
    text-align: center;
    color: var(--ink-3);
  }
  .state h2 {
    font-size: 15px;
  }
  .state p {
    max-width: 430px;
    margin-bottom: 8px;
    text-wrap: pretty;
  }
  :global(::highlight(found)) {
    background: color-mix(in srgb, var(--warn) 30%, transparent);
  }
  @container (max-width: 560px) {
    .page {
      padding: 0 18px 60px;
    }
    .top {
      padding-top: 16px;
    }
  }
</style>

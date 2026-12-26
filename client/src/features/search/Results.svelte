<script lang="ts">
  // Everything that was found, with the passage, and the document itself beside the list. Arrow keys move, Enter opens.
  import { ArrowRight, Search } from "@lucide/svelte";
  import { pieces, type Found, type Passage, type SearchAnswer } from "../../../../shared/search";
  import { on } from "../../core/events.svelte";
  import { go, route } from "../../core/router.svelte";
  import { fail } from "../../core/toast.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import Split from "../../ui/Split.svelte";
  import Glance from "./Glance.svelte";
  import { ask, icons, lineOf, names, openHit } from "./open";
  let q = $state(route.query.get("q") ?? "");
  let kind = $state(route.query.get("kind") ?? "");
  let answer = $state.raw<SearchAnswer>();
  let at = $state(0);
  let sub = $state(-1);
  let width = $state(0);
  let list = $state<HTMLElement>();
  let box: HTMLInputElement;
  let share = $state(0.44);
  let turn = 0;
  const shown = $derived((answer?.hits ?? []).filter((h) => !kind || h.kind === kind));
  const here = $derived<Found | undefined>(shown[Math.min(at, shown.length - 1)]);
  const pass = $derived<Passage | undefined>(sub >= 0 ? here?.more[sub] : here);
  const doc = $derived(here && ["lesson", "exercise", "problem", "word"].includes(here.kind) ? here.ref : "");
  const words = $derived(
    (answer?.instead ?? q)
      .replace(/"/g, " ")
      .split(/\s+/)
      .filter((w) => w.length > 2 || /\d/.test(w)),
  );
  $effect(() => {
    const text = q.trim();
    const n = ++turn;
    if (!text) {
      answer = undefined;
      return;
    }
    const t = setTimeout(
      async () => {
        try {
          const a = await ask(text, { limit: 120 });
          if (n !== turn) return;
          answer = a;
          at = 0;
          sub = -1;
          list?.scrollTo({ top: 0 });
          go("/search?q=" + encodeURIComponent(text) + (kind ? "&kind=" + kind : ""), { replace: true, still: true });
        } catch (e) {
          if (n === turn) fail(e);
        }
      },
      answer ? 90 : 0,
    );
    return () => {
      clearTimeout(t);
      turn++; // an answer that comes when the reader has gone elsewhere does not call them back
    };
  });
  // Someone searched again from the palette.
  $effect(() => {
    const from = route.query.get("q") ?? "";
    if (route.view === "search" && from && from !== q.trim() && document.activeElement !== box) q = from;
  });
  $effect(() =>
    on("search", (e) => {
      if (e.ready && q.trim())
        void ask(q.trim() + " ", { limit: 120 }).then(
          (a) => (answer = a),
          () => {},
        );
    }),
  );
  const wide = $derived(width >= 900);
  const open = (h?: Found, p?: Passage) => {
    if (h) void openHit(h, p).catch(fail);
  };
  function move(d: number) {
    const h = here;
    if (!h) return;
    if (d > 0 && sub < Math.min(3, h.more.length) - 1 && sub >= 0) sub++;
    else if (d < 0 && sub > 0) sub--;
    else {
      at = Math.max(0, Math.min(shown.length - 1, at + d));
      sub = -1;
    }
    requestAnimationFrame(() => list?.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: "nearest" }));
  }
  function key(e: KeyboardEvent) {
    if (e.key === "ArrowDown") move(1);
    else if (e.key === "ArrowUp") move(-1);
    else if (e.key === "ArrowRight" && e.target !== box && here?.more.length) sub = Math.max(0, sub);
    else if (e.key === "ArrowLeft" && e.target !== box) sub = -1;
    else if (e.key === "Enter") open(here, pass);
    else return;
    e.preventDefault();
  }
</script>

{#snippet text(p: Passage)}{#each pieces(p.text) as [t, on]}{#if on}<b>{t}</b>{:else}{t}{/if}{/each}{/snippet}
{#snippet left()}<div class="left">
    <label>
      <Search size={18} strokeWidth={1.75} /><!-- svelte-ignore a11y_autofocus --><input
        bind:this={box}
        autofocus
        bind:value={q}
        placeholder="Search everything you can learn from"
        aria-label="Search"
        spellcheck="false"
        autocomplete="off"
        role="combobox"
        aria-expanded="true"
        aria-controls="results"
      />
    </label>
    {#if answer?.counts}<div class="kinds" role="group" aria-label="Show only">
        {#each Object.entries(names).filter(([k]) => answer!.counts![k]) as [k, n]}<button
            aria-pressed={kind === k}
            onclick={() => {
              kind = kind === k ? "" : k;
              at = 0;
              sub = -1;
            }}
          >
            {n}<small>{answer.counts[k]}</small>
          </button>{/each}
      </div>{/if}
    {#if answer?.instead}<p class="say">Nobody wrote “{q.trim()}”. These are for <b>{answer.instead}</b>.</p>{/if}
    <div id="results" role="listbox" tabindex="-1" aria-label="Results" bind:this={list}>
      {#each shown as h, i (h.kind + h.ref + h.anchor)}{const Icon = $derived(icons[h.kind])}
        <div class={["hit", { on: i === at }]} data-path={lineOf(h)}>
          <button
            class="main"
            role="option"
            aria-selected={i === at && sub < 0}
            tabindex="-1"
            onclick={() => {
              if ((i === at && sub < 0) || !wide || !["lesson", "exercise", "problem", "word"].includes(h.kind))
                open(h);
              at = i;
              sub = -1;
            }}
            ondblclick={() => open(h)}
          >
            <Icon size={15} strokeWidth={1.75} /><span class="title">
              {#if h.no && h.kind === "lesson"}<span class="num">{h.no}</span>{/if}<span>
                {h.title}
              </span>{#if h.kind !== "word" && h.head && h.kind !== "resource"}<span class="head">{h.head}</span>{/if}
            </span><span class="passage">{@render text(h)}</span><small>
              {h.kind === "word" || h.kind === "topic"
                ? h.of !== h.title
                  ? h.of
                  : ""
                : h.kind === "resource"
                  ? `For ${h.of ?? ""}`
                  : [h.course, h.part].filter(Boolean).join(" · ")}
            </small>
          </button>
          {#if i === at && h.more.length}{#each h.more.slice(0, 3) as p, k}<button
                class="more"
                role="option"
                aria-selected={sub === k}
                tabindex="-1"
                onclick={() => {
                  if (sub === k || !wide) open(h, p);
                  sub = k;
                }}
                ondblclick={() => open(h, p)}
              >
                <b>{p.head || h.title}</b> <span>{@render text(p)}</span>
              </button>{/each}{/if}
        </div>
      {:else}{#if answer && q.trim()}{#if answer.building}<Blank page title="Not found yet">
              Your library is still being read, {answer.building.done.toLocaleString("en")} of {answer.building.total.toLocaleString(
                "en",
              )} so far.
            </Blank>{:else}<Blank page title="Nothing matches “{q.trim()}”">
              Fewer words find more. Every word has to be in the same passage.
            </Blank>{/if}{:else if !q.trim()}<Blank page title="Search your library">
            Every lesson, word, exercise, problem, book and video of your roadmap. Quotes keep words together, as in
            "page fault".
          </Blank>{/if}{/each}
    </div>
  </div>{/snippet}
{#snippet right()}<div class="right">
    {#if doc && pass}<div class="bar">
        <span class="cut">{here!.of && here!.kind === "word" ? here!.of : here!.title}</span><Button
          look="path"
          size="s"
          icon={ArrowRight}
          onclick={() => open(here, pass)}
        >
          Open
        </Button>
      </div>
      <div class="doc"><Glance ref={doc} anchor={pass.anchor} {words} /></div>{:else if here}<div class="other">
        <h2>{here.title}</h2>
        <p>{@render text(here)}</p>
        <Button look="path" icon={ArrowRight} onclick={() => open(here)}>Open</Button>
      </div>{/if}
  </div>{/snippet}
<svelte:window
  onkeydown={(e) => {
    if (
      !e.defaultPrevented &&
      !e.ctrlKey &&
      !e.metaKey &&
      !e.altKey &&
      !(e.target as HTMLElement).closest?.("dialog, [popover]")
    )
      key(e);
  }}
/>
<div class="search" bind:clientWidth={width}>
  <Split
    a={left}
    b={right}
    show={wide && here ? "both" : "a"}
    at={share}
    min={360}
    minB={380}
    label="Resize the results"
    onchange={(v) => (share = v)}
  />
</div>

<style>
  .search {
    height: 100%;
  }
  .left {
    display: flex;
    flex-direction: column;
    height: 100%;
    min-width: 0;
  }
  label {
    display: flex;
    align-items: center;
    gap: 13px;
    flex: none;
    height: 60px;
    padding: 0 22px;
    border-bottom: 1px solid var(--line);
    color: var(--ink-4);
  }
  input {
    flex: 1;
    min-width: 0;
    height: 100%;
    border: 0;
    background: none;
    outline: none;
    color: var(--ink);
    font: 400 18px var(--sans);
    letter-spacing: -0.014em;
  }
  .kinds {
    display: flex;
    flex: none;
    flex-wrap: wrap;
    gap: 2px;
    padding: 8px 16px;
    border-bottom: 1px solid var(--line);
  }
  .kinds button {
    display: flex;
    align-items: center;
    gap: 6px;
    height: 26px;
    padding: 0 8px;
    border-radius: var(--r-2);
    color: var(--ink-3);
    font: 450 12.5px/1 var(--sans);
  }
  .kinds button:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .kinds [aria-pressed="true"] {
    background: var(--press);
    color: var(--ink);
  }
  .kinds small {
    color: var(--ink-4);
    font: 400 11px/1 var(--mono);
  }
  .say {
    flex: none;
    padding: 10px 22px 0;
    color: var(--ink-3);
  }
  .say b {
    color: var(--ink);
    font-weight: 600;
  }
  #results {
    flex: 1;
    min-height: 0;
    overflow: auto;
    padding: 8px 10px 40px;
    outline: none;
  }
  .hit {
    border-radius: var(--r-3);
  }
  .hit button {
    width: 100%;
    text-align: left;
  }
  .main {
    display: grid;
    grid-template-columns: 15px minmax(0, 1fr);
    gap: 2px 12px;
    padding: 11px 12px;
    border-radius: var(--r-3);
    color: var(--ink-3);
  }
  .main :global(svg) {
    margin-top: 3px;
    color: var(--ink-4);
  }
  .hit.on .main :global(svg) {
    color: var(--path);
  }
  .main:hover,
  .more:hover {
    background: var(--hover);
  }
  [aria-selected="true"],
  [aria-selected="true"]:hover {
    background: var(--press) !important;
  }
  .title {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 0 8px;
    color: var(--ink);
    font: 550 14.5px/1.45 var(--sans);
    letter-spacing: -0.01em;
  }
  .head {
    color: var(--ink-3);
    font-weight: 400;
    font-size: 13.5px;
  }
  .head::before {
    content: "/";
    margin-right: 8px;
    color: var(--line-3);
  }
  .passage {
    grid-column: 2;
    display: -webkit-box;
    overflow: hidden;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 3;
    line-clamp: 3;
    font: 400 13px/1.55 var(--sans);
  }
  .passage b,
  .more span b {
    color: var(--ink);
    font-weight: 600;
  }
  .main small {
    grid-column: 2;
    margin-top: 2px;
    color: var(--ink-4);
    font: 400 12px/1.4 var(--sans);
  }
  .more {
    display: -webkit-box;
    overflow: hidden;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    padding: 6px 12px 6px 39px;
    border-radius: var(--r-3);
    color: var(--ink-3);
    font: 400 12.5px/1.5 var(--sans);
  }
  .more > b {
    margin-right: 5px;
    color: var(--ink-2);
    font-weight: 550;
  }

  .right {
    display: flex;
    flex-direction: column;
    height: 100%;
    min-width: 0;
    background: var(--surface);
  }
  .bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex: none;
    height: 60px;
    padding: 0 16px 0 36px;
    border-bottom: 1px solid var(--line);
    color: var(--ink-3);
  }
  .doc {
    flex: 1;
    min-height: 0;
  }
  .other {
    display: grid;
    justify-items: start;
    gap: 14px;
    max-width: 520px;
    padding: 90px 36px;
  }
  h2 {
    font: 650 22px/1.25 var(--sans);
  }
  .other p {
    color: var(--ink-2);
    font: var(--t-read);
  }
</style>

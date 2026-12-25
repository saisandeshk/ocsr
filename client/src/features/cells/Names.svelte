<script lang="ts">
  // What the session knows by name: type, size, and a short look at the value. Tables and arrays open beside the file.
  import { Table2 } from "@lucide/svelte";
  import Blank from "../../ui/Blank.svelte";
  import { front } from "./front.svelte";
  import { openTable } from "./table";
  let { active }: { active: boolean } = $props();
  const book = $derived(front.book);
  let find = $state("");
  // Python is only asked while somebody looks.
  $effect(() => {
    const b = book;
    if (!active || !b) return;
    b.watchNames(true);
    return () => b.watchNames(false);
  });
  const list = $derived(
    (book?.names ?? []).filter((n) => !find || (n.name + " " + n.type).toLowerCase().includes(find.toLowerCase())),
  );
</script>

{#snippet row(n: import("../../../../shared/cells").Named)}<b class="cut">{n.name}</b><span class="cut type">
    {n.type}
  </span><span class="size num">{n.size ?? ""}</span><span class="cut value">{n.value ?? ""}</span>{/snippet}
{#if !book}<Blank>Names of a Python session are listed here, while a file with cells is in front.</Blank>
{:else if !book.names.length}<Blank>
    {book.session.phase === "none" || book.session.phase === "ended"
      ? "Run a cell, and what it makes is listed here."
      : "Nothing has a name yet."}
  </Blank>
{:else}
  <div class="names">
    {#if book.names.length > 12}<input
        class="field"
        placeholder="Find a name"
        aria-label="Find a name"
        bind:value={find}
      />{/if}
    {#each list as n (n.name)}{#if n.table}<button
          class="row"
          onclick={() => openTable(book.path, "=" + n.name, n.name)}
          aria-label="Open {n.name} as a table"
        >
          {@render row(n)}<Table2 size={13} strokeWidth={1.75} />
        </button>{:else}<div class="row">{@render row(n)}</div>{/if}{:else}<Blank>No name matches.</Blank>{/each}
  </div>
{/if}

<style>
  .names {
    height: 100%;
    overflow: auto;
    padding: 4px 0 12px;
  }
  input {
    width: calc(100% - 24px);
    max-width: 320px;
    height: 28px;
    margin: 4px 12px 6px;
  }
  .row {
    display: grid;
    grid-template-columns: minmax(80px, 1.1fr) minmax(70px, 0.9fr) minmax(50px, 0.7fr) minmax(0, 3fr) 16px;
    align-items: center;
    gap: 14px;
    width: 100%;
    min-height: 26px;
    padding: 0 14px;
    font: 400 12.5px/1.4 var(--mono);
    color: var(--ink-3);
  }
  button:hover {
    background: var(--hover);
  }
  button:focus-visible {
    outline-offset: -2px;
  }
  b {
    color: var(--ink);
    font-weight: 500;
  }
  .type {
    color: var(--s-type);
  }
  .size {
    font-size: 12px;
  }
  .value {
    color: var(--ink-2);
  }
  .row :global(svg) {
    color: var(--ink-4);
  }
  @container (max-width: 460px) {
    .row {
      grid-template-columns: minmax(70px, 1fr) minmax(60px, 0.8fr) minmax(0, 1.8fr);
    }
    .size,
    .row :global(svg) {
      display: none;
    }
  }
</style>

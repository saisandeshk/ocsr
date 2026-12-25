<script lang="ts">
  // Controls beside or under each other. Under each other, their names make one column and what is moved another.
  import { partOf } from "../../../../../shared/cells";
  import Control, { type View } from "./Control.svelte";
  import { layoutOf, list, part, text, tone } from "./face";
  let { c, host }: View = $props();
  const kind = $derived(text(c._model_name).replace(/(Box)?Model$/, "") || "Box");
  const own = $derived(part(host, c, "layout"));
  /** The author has an order in mind. */
  const free = $derived(["display", "flex_flow", "align_items", "justify_content"].some((k) => own[k]));
  const paint = $derived(tone(c.box_style));
  const children = $derived(list(c.children).flatMap((x) => partOf(x) ?? []));
</script>

<div class={["many", kind, { free, paint }]} style="{paint ? `--tone:${paint};` : ''}{layoutOf(host, c)}">
  {#each children as x, i (x + i)}<Control id={x} {host} />{/each}
</div>

<style>
  .many {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-start;
    gap: 6px 16px;
    min-width: 0;
    max-width: 100%;
  }
  .V {
    display: grid;
    grid-template-columns: fit-content(38%) minmax(0, 1fr);
    gap: 4px 0;
  }
  .V > :global(*) {
    grid-column: 1 / -1;
  }
  .V.free {
    display: flex;
    flex-flow: column nowrap;
    align-items: stretch;
    gap: 4px;
  }
  .Grid {
    display: grid;
    gap: 6px;
    overflow-x: auto;
  }
  /* In a row a slider is not longer than need be, and not shorter than one can move it in. */
  .H > :global(.row),
  .Box > :global(.row) {
    grid-template-columns: fit-content(140px) minmax(0, 1fr);
  }
  .H > :global(.row.long),
  .Box > :global(.row.long) {
    flex: 0 1 340px;
    min-width: min(220px, 100%);
  }
  .paint {
    padding: 8px 12px;
    border: 1px solid color-mix(in srgb, var(--tone) 45%, transparent);
    border-radius: var(--r-2);
    background: color-mix(in srgb, var(--tone) 9%, transparent);
  }
</style>

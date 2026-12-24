<script lang="ts" generics="T">
  // A long list of equal rows, of which only those in sight exist. `at` is kept in view when it changes, unless the pointer is on the list.
  import { untrack, type Snippet } from "svelte";
  let {
    items,
    height,
    row,
    at = -1,
    label,
    pad = 6,
  }: { items: T[]; height: number; row: Snippet<[T, number]>; at?: number; label: string; pad?: number } = $props();
  let el: HTMLElement;
  let top = $state(0);
  let h = $state(0);
  let over = false;
  const from = $derived(Math.max(0, Math.floor((top - pad) / height) - 3));
  const to = $derived(Math.min(items.length, Math.ceil((top + h) / height) + 3));
  export function reveal(i: number, middle = false) {
    if (i < 0 || !el) return;
    const y = i * height + pad;
    if (y < el.scrollTop + height || y + height * 2 > el.scrollTop + el.clientHeight)
      el.scrollTop = middle
        ? y - el.clientHeight / 2 + height / 2
        : y < el.scrollTop + height
          ? y - height * 1.5
          : y + height * 2.5 - el.clientHeight;
    top = el.scrollTop;
  }
  let first = true;
  $effect(() => {
    const i = at;
    if (h)
      untrack(() => {
        if (first || !over) reveal(i, first);
        first = false;
      });
  });
</script>

<!-- svelte-ignore a11y_no_static_element_interactions -->
<div
  bind:this={el}
  bind:clientHeight={h}
  class="rows"
  aria-label={label}
  role="list"
  onscroll={() => (top = el.scrollTop)}
  onpointerenter={() => (over = true)}
  onpointerleave={() => (over = false)}
>
  <div class="all" style:height={items.length * height + pad * 2 + "px"}>
    <div style:transform={`translateY(${from * height + pad}px)`}>
      {#each items.slice(from, to) as x, i (from + i)}<div class="row" role="listitem" style:height={height + "px"}>
          {@render row(x, from + i)}
        </div>{/each}
    </div>
  </div>
</div>

<style>
  .rows {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    overflow-x: hidden;
  }
  .all {
    position: relative;
    overflow: hidden;
  }
</style>

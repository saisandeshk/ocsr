<script lang="ts">
  // A text cell nobody writes in, as it reads. Its source is folded away under it.
  import { Ellipsis, PencilLine } from "@lucide/svelte";
  import Button from "../../ui/Button.svelte";
  import type { Book, Cell } from "./book.svelte";
  import Prose from "./Prose.svelte";
  import type { Stage } from "./stage.svelte";
  let { cell, book, stage }: { cell: Cell; book: Book; stage: Stage } = $props();
  const at = $derived(stage.here === cell);
  // A click chooses the cell, unless it ended the marking of some words.
  const click = () => getSelection()?.isCollapsed && stage.go(cell);
</script>

<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
<div class={["rest", { at }]} onclick={click} ondblclick={() => stage.show(cell, cell.at.from)}>
  {#if cell.source.trim()}<Prose
      text={book.words?.(cell.source) ?? cell.source}
      picture={(h) => stage.picture(h, cell)}
      follow={(h) => stage.follow(h)}
    />{:else}<p>Nothing is written here. Press Enter to begin.</p>{/if}
  <span class="acts">
    <Button
      look="quiet"
      size="s"
      icon={PencilLine}
      label="Write in it"
      keys="Enter"
      onclick={() => stage.show(cell, cell.at.from)}
    /><Button
      look="quiet"
      size="s"
      icon={Ellipsis}
      label="What to do with this cell"
      onclick={(e: MouseEvent) => stage.more(cell, e.currentTarget as HTMLElement)}
    />
  </span>
</div>

<style>
  .rest {
    position: relative;
    min-height: 40px;
    padding: 12px 16px 12px 0;
  }
  p {
    color: var(--ink-4);
  }
  .acts {
    position: absolute;
    top: 6px;
    right: 6px;
    display: flex;
    border-radius: var(--r-2);
    background: var(--bg);
    opacity: 0;
    transition: opacity var(--fast);
  }
  .rest:hover .acts,
  .at .acts,
  .acts:focus-within {
    opacity: 1;
  }
</style>

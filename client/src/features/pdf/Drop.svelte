<script lang="ts">
  // Shown while a file is held over the window: letting go puts it in your library.
  import { BookOpenText } from "@lucide/svelte";
  import { desk } from "../../core/desk.svelte";
  import { drop } from "./dropping.svelte";
</script>

{#if drop.over}<div class="drop">
    <div class="sheet">
      <BookOpenText size={20} strokeWidth={1.75} /><b>
        {desk.ws ? "Drop to read it here" : "Drop to add it to your library"}
      </b>
    </div>
  </div>{/if}

<style>
  .drop {
    position: fixed;
    inset: 0;
    z-index: 60;
    display: grid;
    place-items: center;
    background: var(--veil);
    pointer-events: none;
  }
  .drop::before {
    content: "";
    position: absolute;
    inset: 10px;
    border: 1.5px dashed var(--path);
    border-radius: var(--r-4);
  }
  .sheet {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 16px 22px;
    color: var(--path);
  }
  b {
    color: var(--ink);
    font: 550 14px/1.4 var(--sans);
  }
</style>

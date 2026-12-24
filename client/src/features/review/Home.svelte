<script lang="ts">
  // On the desk: how many questions are waiting. Offered, never pushed; nothing is shown when there is nothing.
  import { ArrowRight } from "@lucide/svelte";
  import { go } from "../../core/router.svelte";
  import { review } from "./review.svelte";
  const n = $derived(review.waiting);
</script>

<button class="due" onclick={() => go("/review")}>
  <b>{n}</b><span>{n === 1 ? "question is" : "questions are"} about to fade</span><ArrowRight size={15} />
</button>

<style>
  .due {
    display: flex;
    align-items: center;
    gap: 9px;
    width: 100%;
    height: 44px;
    padding: 0 4px;
    border: solid var(--line);
    border-width: 1px 0;
    color: var(--ink-3);
    font: 400 14px/1 var(--sans);
  }
  .due:hover {
    color: var(--ink);
  }
  b {
    color: var(--ink);
    font-weight: 600;
  }
  .due :global(svg) {
    margin-left: auto;
    color: var(--ink-4);
  }
</style>

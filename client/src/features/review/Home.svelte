<script lang="ts">
  // On the desk: how many questions are waiting. Offered, never pushed; nothing is shown when there is nothing.
  import { GalleryVerticalEnd } from "@lucide/svelte";
  import { go } from "../../core/router.svelte";
  import { review } from "./review.svelte";
  const n = $derived(review.waiting);
</script>

<button class="entry" data-quick onclick={() => go("/review")}>
  <GalleryVerticalEnd size={16} strokeWidth={1.75} /><span class="cut">
    <b>{n} {n === 1 ? "question" : "questions"}</b>
    from what you have learned
  </span><small>Review</small>
</button>

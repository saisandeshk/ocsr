<script lang="ts">
  // After an answer: how well did you know it? The reviews bring it back when it is about to fade.
  import { emit } from "../../core/events.svelte";
  import { tip } from "../../ui/tip";
  let { id, ref }: { id: string; ref: string } = $props(); let grade = $state(0);
  const names = ["Missed", "Hard", "Good", "Easy"], when = ["It comes back tomorrow", "Soon", "In a few days", "Much later"];
  export function give(n: number) { grade = n; emit("graded", { id, ref, grade: n }); }
</script>
<div class="grade" data-ours role="group" aria-label="How well did you know it?"><span>{grade ? "It will come back when you need it" : "Did you know it?"}</span>{#each names as n, i}<button aria-pressed={grade === i + 1} onclick={() => give(i + 1)} {@attach tip(when[i], String(i + 1))}>{n}</button>{/each}</div>
<style>
  .grade { display: flex; flex-wrap: wrap; align-items: center; gap: 2px; margin: .8em 0 0 -1px; } span { margin-right: 9px; color: var(--ink-4); font: 400 12.5px/1.4 var(--sans); } button { height: 25px; padding: 0 9px; border-radius: var(--r-2); color: var(--ink-3); font: var(--t-control); } button:hover { background: var(--hover); color: var(--ink); } button[aria-pressed="true"] { background: var(--path-soft); color: var(--ink); }
</style>

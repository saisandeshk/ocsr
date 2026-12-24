<script lang="ts">
  // The terminals of the workspace, one in front. All of them stay drawn, so changing between them is immediate.
  import { onMount } from "svelte";
  import Shell from "./Shell.svelte";
  import { terminals } from "./terminals.svelte";
  let { active }: { active: boolean } = $props();
  onMount(() => void terminals.load(true));
  let was = false;
  $effect(() => {
    if (active && !was && !terminals.list.length) void terminals.load(true);
    else if (active && !was && terminals.asked) requestAnimationFrame(() => terminals.screen?.focus());
    was = active;
  });
</script>

<div class="all">
  {#each terminals.list as t (t.id)}<Shell
      id={t.id}
      name={t.name}
      active={active && t.id === terminals.shown?.id}
    />{/each}
</div>

<style>
  .all {
    position: relative;
    height: 100%;
  }
</style>

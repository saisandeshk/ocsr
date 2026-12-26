<script lang="ts">
  // A sentence about a mistake. What stands between backticks is code.
  let { text }: { text: string } = $props();
</script>

{#each text.split("`") as t, i}{#if i % 2}<code>{t}</code>{:else}{t}{/if}{/each}

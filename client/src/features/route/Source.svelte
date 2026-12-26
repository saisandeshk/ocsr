<script lang="ts">
  // A route as a tab on the reading side.
  import type { Source } from "../../../../shared/types";
  import { loadProgress, roadmap } from "../../core/atlas.svelte";
  import { desk } from "../../core/desk.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import Route from "./Route.svelte";
  import { routeOf } from "./route.svelte";
  let { source, active }: { source: Source; active: boolean } = $props();
  // svelte-ignore state_referenced_locally
  const id = source.id;
  let page = $state<HTMLElement>();
  void roadmap.load();
  void loadProgress();
  const r = $derived(routeOf(source.ref));
  $effect(() => {
    if (active && page && desk.takes(id)) page.focus({ preventScroll: true });
  });
</script>

{#if r}<Route route={r} bind:page />{:else if roadmap.error}<Blank alert title="The roadmap did not load">
    {roadmap.error}{#snippet action()}<Button onclick={() => void roadmap.load()}>Try again</Button>{/snippet}
  </Blank>{:else if roadmap.atlas}<Blank>This route is no longer here.</Blank>{/if}

<script lang="ts">
  // "#/route/<id>": a route on its own.
  import { loadProgress, roadmap } from "../../core/atlas.svelte";
  import { go, route } from "../../core/router.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import Route from "./Route.svelte";
  import { routeOf } from "./route.svelte";
  void roadmap.load();
  void loadProgress();
  const r = $derived(routeOf(route.id));
  let page = $state<HTMLElement>();
  // So that Space and the arrows turn its pages at once.
  $effect(() => page?.focus({ preventScroll: true }));
</script>

{#if r}{#key r.id}<Route route={r} bind:page />{/key}
{:else if roadmap.error}<Blank page alert title="The roadmap did not load">
    {roadmap.error}{#snippet action()}<Button onclick={() => void roadmap.load()}>Try again</Button>{/snippet}
  </Blank>
{:else if roadmap.atlas}<Blank page title="No such route">
    It may have been renamed. All of them are where you choose a goal.{#snippet action()}<Button
        onclick={() => go("/map?goal")}
      >
        Choose a goal
      </Button>{/snippet}
  </Blank>{/if}

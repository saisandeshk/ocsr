<script lang="ts">
  // In a lesson, where the stretch of the route ends. What follows is there for whoever wants to know more, and for a second visit.
  import { ArrowRight, Check } from "@lucide/svelte";
  import Button from "../../ui/Button.svelte";
  import { goOn, isDone, type Place } from "./route.svelte";
  let { place: p }: { place: Place } = $props();
  const did = $derived(isDone(p.at));
</script>

<aside data-path={p.route.path} aria-label="Your route goes on from here">
  <p>Your route needs no more of this lesson. The rest is for whoever wants to know more, or for a second visit.</p>
  <Button look={did ? "line" : "path"} icon={did ? undefined : Check} onclick={() => goOn(p)}>
    {did ? "Go on" : "Done, go on"}{#if did}<ArrowRight size={14} strokeWidth={1.75} />{/if}
  </Button>
</aside>

<style>
  aside {
    display: flex;
    align-items: center;
    gap: 14px 24px;
    flex-wrap: wrap;
    margin: 44px 0 52px;
    padding: 15px 16px 15px 18px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-3);
    box-shadow: inset 2px 0 var(--path);
  }
  aside > p {
    flex: 1 1 260px;
    margin: 0 !important; /* not that of a paragraph of the lesson */
    color: var(--ink-2);
    font: 400 14px/1.55 var(--sans);
    text-wrap: pretty;
  }
</style>

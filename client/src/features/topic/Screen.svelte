<script lang="ts">
  // "#/topic/<id>": a topic on its own.
  import { loadProgress, roadmap } from "../../core/atlas.svelte";
  import { go, route } from "../../core/router.svelte";
  import Button from "../../ui/Button.svelte";
  import Topic from "./Topic.svelte";
  void roadmap.load();
  void loadProgress();
  const topic = $derived(roadmap.topic(route.id));
  let page = $state<HTMLElement>();
  // So that Space and the arrows turn its pages at once.
  $effect(() => page?.focus({ preventScroll: true }));
</script>

{#if topic}{#key topic.id}<Topic {topic} line={topic.paths[0]} bind:page />{/key}
{:else if roadmap.atlas || roadmap.error}<div class="none">
    <h1>{roadmap.error ? "The roadmap is not here yet" : "No such topic"}</h1>
    <p>{roadmap.error || "It may have been renamed. The map has all of them."}</p>
    {#if roadmap.error}<Button onclick={() => void roadmap.load()}>Try again</Button>{:else}<Button
        onclick={() => go("/map")}
      >
        Open the map
      </Button>{/if}
  </div>{/if}

<style>
  .none {
    display: grid;
    place-content: center;
    justify-items: center;
    gap: 8px;
    height: 100%;
    text-align: center;
  }
  h1 {
    font-size: 17px;
  }
  p {
    max-width: 46ch;
    text-wrap: balance;
    margin-bottom: 8px;
    color: var(--ink-3);
  }
</style>

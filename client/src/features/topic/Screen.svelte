<script lang="ts">
  // "#/topic/<id>": a topic on its own.
  import { loadProgress, roadmap } from "../../core/atlas.svelte";
  import { go, route } from "../../core/router.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import Topic from "./Topic.svelte";
  void roadmap.load();
  void loadProgress();
  const topic = $derived(roadmap.topic(route.id));
</script>

{#if topic}{#key topic.id}<Topic {topic} line={topic.paths[0]} />{/key}
{:else if roadmap.error}<Blank page alert title="The roadmap did not load">
    {roadmap.error}{#snippet action()}<Button onclick={() => void roadmap.load()}>Try again</Button>{/snippet}
  </Blank>
{:else if roadmap.atlas}<Blank page title="No such topic">
    It may have been renamed. The map has all of them.{#snippet action()}<Button onclick={() => go("/map")}>
        Open the map
      </Button>{/snippet}
  </Blank>{/if}

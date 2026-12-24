<script lang="ts">
  // A topic as a tab on the reading side.
  import type { Source } from "../../../../shared/types";
  import { loadProgress, roadmap } from "../../core/atlas.svelte";
  import { desk } from "../../core/desk.svelte";
  import Topic from "./Topic.svelte";
  let { source, active }: { source: Source; active: boolean } = $props();
  // svelte-ignore state_referenced_locally
  const id = source.id;
  let page = $state<HTMLElement>();
  void roadmap.load();
  void loadProgress();
  const topic = $derived(roadmap.topic(source.ref));
  $effect(() => {
    if (active && page && desk.takes(id)) page.focus({ preventScroll: true });
  });
</script>

{#if topic}<Topic
    {topic}
    line={desk.ws?.path ?? topic.paths[0]}
    bind:page
  />{:else if roadmap.atlas || roadmap.error}<p>
    <span>{roadmap.error || "This topic is no longer on the roadmap."}</span>
  </p>{/if}

<style>
  p {
    display: grid;
    place-content: center;
    height: 100%;
    padding: 24px;
    color: var(--ink-3);
    text-align: center;
  }
  span {
    max-width: 46ch;
    text-wrap: balance;
  }
</style>

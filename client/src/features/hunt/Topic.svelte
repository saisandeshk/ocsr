<script lang="ts">
  // On a station's page: how many programs with a mistake belong to it, and the next of them.
  import { ChevronRight } from "@lucide/svelte";
  import type { HuntTopic } from "../../../../shared/hunts";
  import { langName } from "../../../../shared/syntax";
  import type { Topic } from "../../../../shared/types";
  import { api } from "../../core/api";
  import { on } from "../../core/events.svelte";
  import { openHunt } from "./hunts.svelte";
  let { topic }: { topic: Topic } = $props();
  let h = $state.raw<HuntTopic | null>(null);
  const load = () => {
    const { id } = topic;
    void api.get<HuntTopic>("/hunts/topic/" + id).then(
      (x) => {
        if (topic.id === id) h = x;
      },
      () => {},
    );
  };
  $effect(() => {
    void topic.id;
    load();
  });
  $effect(() =>
    on("progress", ({ marks }) => {
      if (Object.keys(marks).some((r) => r.startsWith("hunt/"))) load();
    }),
  );
</script>

{#if h?.all}<section aria-label="Find the mistake">
    <h2>Find the mistake</h2>
    <p>
      {h.all === 1 ? "A solution" : `${h.all} solutions`} from this station, right but for one place{h.found
        ? `. You have found ${h.found === 1 ? "one" : h.found} of them`
        : ""}.
    </p>
    {#if h.next}<button onclick={() => openHunt(h!.next!.id, topic)}>
        <span class="cut">{h.next.state === "begun" ? "Go on with" : "Next"}: <b>{h.next.title}</b></span><small>
          {langName[h.next.lang]}
        </small><ChevronRight size={14} />
      </button>{/if}
  </section>{/if}

<style>
  section {
    margin-top: 34px;
  }
  h2 {
    margin-bottom: 4px;
    font: 600 17px/1.3 var(--sans);
    letter-spacing: -0.015em;
  }
  p {
    margin-bottom: 10px;
    color: var(--ink-3);
    font: 400 14px/1.5 var(--sans);
  }
  button {
    display: flex;
    align-items: center;
    gap: 8px;
    width: 100%;
    height: 42px;
    border: solid var(--line);
    border-width: 1px 0;
    color: var(--ink-2);
    font: 400 14px/1.4 var(--sans);
  }
  button > :global(svg) {
    flex: none;
    color: var(--ink-4);
  }
  button:hover,
  button:hover > :global(svg) {
    color: var(--ink);
  }
  b {
    color: var(--ink);
    font-weight: 500;
  }
  small {
    flex: none;
    margin-left: auto;
    color: var(--ink-4);
    font-size: 12.5px;
  }
</style>

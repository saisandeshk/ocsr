<script lang="ts">
  // A sentence of a route: names of files and programs in it as code, addresses as links, and [a station](#its-id) of the map too.
  import { roadmap } from "../../core/atlas.svelte";
  import { desk, openLink } from "../../core/desk.svelte";
  import { go } from "../../core/router.svelte";
  import { fail } from "../../core/toast.svelte";
  import { pieces, type Piece } from "../topic/prose";
  let {
    text,
    plain = false,
  }: {
    text: string;
    /** Without links: it stands inside a button. */ plain?: boolean;
  } = $props();
  const parts = $derived(
    text.split(/(\[[^\]]+\]\(#[\w-]+\))/).flatMap((x): (Piece & { station?: string })[] => {
      const [, name, station] = /^\[([^\]]+)\]\(#([\w-]+)\)$/.exec(x) ?? [];
      return station ? [{ text: name, station }] : pieces(x);
    }),
  );
  const see = (id: string) =>
    desk.ws ? desk.add({ kind: "topic", ref: id, title: roadmap.topic(id)?.title ?? id }) : go("/topic/" + id);
</script>

{#each parts as x, i (i)}{#if x.code}<code>{x.text}</code>{:else if x.station && !plain}<a
      href="#/topic/{x.station}"
      onclick={(e) => {
        if (e.ctrlKey || e.metaKey || e.shiftKey) return;
        e.preventDefault();
        see(x.station!);
      }}
    >
      {x.text}
    </a>{:else if x.url && !plain}<a
      href={x.url}
      target="_blank"
      rel="noopener"
      onclick={(e) => {
        if (e.ctrlKey || e.metaKey || e.shiftKey) return;
        e.preventDefault();
        void openLink(x.url!).catch(fail);
      }}
    >
      {x.text}
    </a>{:else}{x.text}{/if}{/each}

<style>
  code {
    font-size: 0.9em;
  }
  a {
    color: inherit;
    text-decoration: underline;
    text-decoration-color: var(--ink-4);
    text-underline-offset: 3px;
  }
  a:hover {
    text-decoration-color: currentColor;
  }
</style>

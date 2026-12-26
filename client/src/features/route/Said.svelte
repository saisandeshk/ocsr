<script lang="ts">
  // A sentence of a route, with the names of files and programs in it as code, and addresses as links.
  import { openLink } from "../../core/desk.svelte";
  import { fail } from "../../core/toast.svelte";
  import { pieces } from "../topic/prose";
  let { text }: { text: string } = $props();
</script>

{#each pieces(text) as x, i (i)}{#if x.url}<a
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
    </a>{:else if x.code}<code>{x.text}</code>{:else}{x.text}{/if}{/each}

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
</style>

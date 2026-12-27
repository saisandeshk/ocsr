<script lang="ts">
  // Over the tests that fail: what the one beside you has to say about it.
  import { Hand } from "@lucide/svelte";
  import { desk } from "../../core/desk.svelte";
  import { told } from "../notes/markdown";
  import { beside } from "./beside.svelte";
  let { path }: { path: string } = $props();
  const s = $derived(beside.said?.path === path ? beside.said : null);
</script>

{#if s}<div class="beside" role="status">
    <Hand size={15} strokeWidth={1.75} />{#if s.text}<div
        {@attach (node: HTMLElement) => {
          node.innerHTML = told(s!.text, desk.ws!.id);
        }}
      ></div>{:else}<p>Looking at it</p>{/if}
  </div>{/if}

<style>
  .beside {
    display: flex;
    gap: 9px;
    padding: 10px 16px 11px 13px;
    border-bottom: 1px solid var(--line);
    color: var(--ink);
    font: 400 13.5px/1.55 var(--sans);
  }
  .beside > :global(svg) {
    flex: none;
    margin-top: 3px;
    color: var(--path);
  }
  .beside :global(code) {
    padding: 0.1em 0.32em;
    border-radius: 4px;
    background: var(--hover);
    font: 0.9em/1.4 var(--mono);
  }
  .beside :global(p + p) {
    margin-top: 0.5em;
  }
  p {
    color: var(--ink-4);
    animation: breathe 1.2s var(--ease) infinite alternate;
  }
  @keyframes breathe {
    from {
      opacity: 0.45;
    }
  }
</style>

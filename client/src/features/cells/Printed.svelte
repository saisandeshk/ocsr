<script lang="ts">
  // Printed text. What is long gets a box of its own, which stays at its end while more comes.
  import type { Text } from "../../../../shared/cells";
  import { openLink } from "../../core/desk.svelte";
  import { fail } from "../../core/toast.svelte";
  import { pieces } from "./ansi";
  import { own } from "./wheel";
  let { o }: { o: Text } = $props();
  const MOST = 24;
  let all = $state(false);
  let box = $state<HTMLElement>();
  let ends = true;
  const down = () => void (box && ends && (box.scrollTop = box.scrollHeight));
  const long = $derived(o.lines.length > MOST + 4);
  $effect(() => {
    o;
    down();
  });
  // Where nobody sees it yet, it has no end to be at.
  const size = (n: HTMLElement) => {
    const sizes = new ResizeObserver(down);
    sizes.observe(n);
    return () => sizes.disconnect();
  };
</script>

{#snippet line(l: string)}<div>
    {#each pieces(l) as p}{#if p.href}<a
          href={p.href}
          style={p.css}
          onclick={(e) => {
            e.preventDefault();
            void openLink(p.href!).catch(fail);
          }}
        >
          {p.text}
        </a>{:else if p.css}<span style={p.css}>{p.text}</span>{:else}{p.text}{/if}{/each}
  </div>{/snippet}
<!-- prettier-ignore -->
<pre
  class={["printed", { err: o.err, box: long && !all }]}
  bind:this={box}
  {@attach own}
  {@attach size}
  onscroll={() => box?.clientHeight && (ends = box.scrollTop + box.clientHeight > box.scrollHeight - 6)}
>{#each o.lines as l, i}{#if o.gap?.at === i}<p>{o.gap.lines.toLocaleString("en")} lines left out</p>{/if}{@render line(l)}{/each}{#if o.gap && o.gap.at >= o.lines.length}<p>{o.gap.lines.toLocaleString("en")} left out</p>{/if}</pre>
{#if long}<button class="more" onclick={() => (all = !all)}>
    {all ? "Show less" : `Show all ${o.lines.length.toLocaleString("en")} lines`}
  </button>{/if}

<style>
  .printed {
    margin: 0;
    color: var(--ink-2);
    font: var(--cells-font);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    tab-size: 8;
  }
  .err {
    color: var(--ink-3);
  }
  .box {
    max-height: calc(24.5 * var(--cells-row));
    overflow-y: auto;
  }
  div {
    min-height: var(--cells-row);
  }
  a {
    text-decoration-color: var(--line-3);
    text-underline-offset: 3px;
  }
  a:hover {
    text-decoration-color: var(--path);
  }
  p {
    margin: 6px 0;
    padding: 5px 0;
    border: solid var(--line);
    border-width: 1px 0;
    color: var(--ink-4);
    font: 400 12px/1.4 var(--sans);
    white-space: normal;
  }
  .more {
    margin: 4px 0 2px -6px;
    padding: 4px 6px;
    border-radius: var(--r-1);
    color: var(--ink-3);
    font: 500 11.5px/1 var(--mono);
    letter-spacing: -0.015em;
  }
  .more:hover {
    background: var(--hover);
    color: var(--ink);
  }
</style>

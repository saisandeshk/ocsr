<script lang="ts">
  // Where a topic sits: what leads into it and what it opens. Side by side where there is room, one above the other where there is not.
  import type { Topic } from "../../../../shared/types";
  import { roadmap, standingOf } from "../../core/atlas.svelte";
  import Station from "./Station.svelte";
  let { topic, onpick, onmore }: { topic: Topic; onpick: (id: string) => void; onmore: () => void } = $props();
  let w = $state(0);
  type End = { t: Topic; soft: boolean };
  const list = (ids: string[], soft = false): End[] =>
    ids
      .map((i) => roadmap.topic(i))
      .filter((t) => !!t)
      .map((t) => ({ t, soft }));
  const MOST = 6;
  const into = $derived([...list(topic.needs), ...list(topic.helps, true)]);
  const opens = $derived(list(topic.opens));
  const shown = $derived(opens.length > MOST ? opens.slice(0, MOST - 1) : opens);
  const more = $derived(opens.length - shown.length);
  const wide = $derived(w >= 600);
  const ROW = 30;
  const outs = $derived(shown.length + (more ? 1 : 0));
  const rows = $derived(Math.max(into.length, outs, 1));
  const h = $derived(
    wide ? rows * ROW + 26 : (into.length + outs + 1) * ROW + (into.length ? 24 : 0) + (outs ? 30 : 0),
  );
  const reach = $derived(Math.min(118, w * 0.14));
  /* With nothing on one side it moves over, so that no half stands empty. */
  const mid = $derived(!into.length ? 11 : !outs ? Math.min(w - 11, 330 + reach) : w / 2);
  const y0 = $derived(26 + (rows * ROW) / 2);
  const side = (i: number, n: number) => y0 + (i - (n - 1) / 2) * ROW;
  // In the narrow drawing the trunk runs down the left; the lines in join it above the station, the lines out leave it below.
  const trunk = 9;
  const stop = 30;
  const own = $derived((into.length ? 24 + into.length * ROW : 0) + ROW / 2);
  const above = (i: number) => 24 + i * ROW + ROW / 2;
  const below = (i: number) => own + ROW / 2 + 30 + i * ROW + ROW / 2;
  const curve = (x1: number, y1: number, x2: number, y2: number) =>
    `M${x1} ${y1}C${(x1 + x2) / 2} ${y1} ${(x1 + x2) / 2} ${y2} ${x2} ${y2}`;
</script>

{#snippet name(e: End, style: string, right: boolean)}<button
    class={["name", { right }]}
    {style}
    data-path={e.t.paths[0]}
    onclick={() => onpick(e.t.id)}
  >
    <Station state={standingOf(e.t.id).state} ground="var(--surface)" /><span class="cut">{e.t.title}</span>
  </button>{/snippet}
<div class="junction" bind:clientWidth={w} style:height={h + "px"}>
  {#if w}
    <svg width={w} height={h} aria-hidden="true">
      {#each into as e, i (e.t.id)}<path
          data-path={e.t.paths[0]}
          class={{ soft: e.soft }}
          d={wide
            ? curve(mid - reach, side(i, into.length), mid, y0)
            : `M${stop} ${above(i)}H${trunk + 8}Q${trunk} ${above(i)} ${trunk} ${above(i) + 8}V${own}`}
        />{/each}
      {#each shown as e, i (e.t.id)}<path
          d={wide
            ? curve(mid, y0, mid + reach, side(i, outs))
            : `M${trunk} ${own}V${below(i) - 8}Q${trunk} ${below(i)} ${trunk + 8} ${below(i)}H${stop}`}
        />{/each}
      {#if more}<path
          class="soft"
          d={wide
            ? curve(mid, y0, mid + reach, side(outs - 1, outs))
            : `M${trunk} ${own}V${below(outs - 1) - 8}Q${trunk} ${below(outs - 1)} ${trunk + 8} ${below(outs - 1)}H${stop}`}
        />{/if}
    </svg>
    {#if into.length}<h3 class="label" style={wide ? `right:${w - mid + reach - 7}px;top:0` : "left:46px;top:0"}>
        {topic.needs.length ? "Comes after" : "Helped by"}
      </h3>{/if}
    {#if outs}<h3
        class="label"
        style={wide ? `left:${mid + reach - 7}px;top:0` : `left:46px;top:${own + ROW / 2 + 7}px`}
      >
        Opens
      </h3>{/if}
    {#each into as e, i (e.t.id)}{@render name(
        e,
        wide
          ? `right:${w - mid + reach - 7}px;max-width:${mid - reach + 7}px;top:${side(i, into.length) - 13}px`
          : `left:${stop - 7}px;max-width:${w - stop + 7}px;top:${above(i) - 13}px`,
        wide,
      )}{/each}
    {#each shown as e, i (e.t.id)}{@render name(
        e,
        wide
          ? `left:${mid + reach - 7}px;max-width:${w - mid - reach + 7}px;top:${side(i, outs) - 13}px`
          : `left:${stop - 7}px;max-width:${w - stop + 7}px;top:${below(i) - 13}px`,
        false,
      )}{/each}
    {#if more}<button
        class="name rest"
        style={wide
          ? `left:${mid + reach + 14}px;top:${side(outs - 1, outs) - 13}px`
          : `left:${stop + 14}px;top:${below(outs - 1) - 13}px`}
        onclick={onmore}
      >
        and {more} more on the map
      </button>{/if}
    <span class="here" style={wide ? `left:${mid - 11}px;top:${y0 - 11}px` : `left:${trunk - 11}px;top:${own - 11}px`}>
      <Station state={standingOf(topic.id).state} size={22} ground="var(--surface)" />
    </span>{#if !wide}<b class="cut" style="left:46px;top:{own - 10}px;max-width:{w - 46}px">{topic.title}</b>{/if}
  {/if}
</div>

<style>
  .junction {
    position: relative;
  }
  svg {
    position: absolute;
    inset: 0;
  }
  path {
    fill: none;
    stroke: var(--path);
    stroke-width: 2;
    stroke-linecap: round;
  }
  .soft {
    stroke-width: 1.5;
    stroke-dasharray: 1.5 5;
    opacity: 0.7;
  }
  h3 {
    position: absolute;
  }
  .name {
    position: absolute;
    display: flex;
    align-items: center;
    gap: 9px;
    height: 26px;
    color: var(--ink-2);
    font: 450 13.5px/1.4 var(--sans);
  }
  .right {
    flex-direction: row-reverse;
  }
  .name:hover {
    color: var(--ink);
  }
  .name:hover span {
    text-decoration: underline;
    text-decoration-color: var(--path);
    text-underline-offset: 3px;
    text-decoration-thickness: 1.5px;
  }
  .rest {
    color: var(--ink-4);
  }
  .here {
    position: absolute;
  }
  b {
    position: absolute;
    font: 600 14px/20px var(--sans);
    color: var(--ink);
  }
</style>

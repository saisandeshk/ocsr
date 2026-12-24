<script lang="ts" module>
  import type { Word } from "./words";
  export type Look = { box: DOMRect; ref?: string; word?: Word };
</script>

<script lang="ts">
  // A look at what a link leads to, or what a word means, without leaving the line.
  import type { Doc } from "../../../../shared/types";
  import { finished } from "../../../../shared/progress";
  import { progress } from "../../core/atlas.svelte";
  import Station from "../topic/Station.svelte";
  import { fetchDoc, have, said } from "./docs";
  let { look, onenter, onleave }: { look: Look | null; onenter: () => void; onleave: () => void } = $props();
  let el: HTMLElement;
  let d = $state.raw<Doc | null>(null);
  let at = $state<Look | null>(null);
  $effect(() => {
    const l = look;
    if (!l) {
      if (el.matches(":popover-open")) el.hidePopover();
      return;
    }
    let live = true;
    const [ref] = (l.ref ?? "").split("#");
    d = ref ? (have(ref) ?? null) : null;
    if (d || l.word) at = l;
    else
      void fetchDoc(ref).then(
        (x) => {
          if (live) {
            d = x;
            at = l;
          }
        },
        () => {},
      );
    return () => {
      live = false;
      at = null;
    };
  });
  $effect(() => {
    const l = at;
    if (!l) return;
    void d;
    if (!el.matches(":popover-open")) el.showPopover();
    const r = el.getBoundingClientRect();
    const under = l.box.bottom + 8 + r.height < innerHeight - 8;
    el.style.left = Math.max(8, Math.min(innerWidth - r.width - 8, l.box.left - 14)) + "px";
    el.style.top = (under ? l.box.bottom + 8 : l.box.top - r.height - 8) + "px";
  });
  const part = $derived(at?.ref?.includes("#") && d ? d.toc.find((t) => t.id === at!.ref!.split("#")[1])?.title : "");
</script>

<!-- svelte-ignore a11y_no_static_element_interactions -->
<div bind:this={el} popover="manual" class="sheet peek" onpointerenter={onenter} onpointerleave={onleave}>
  {#if at?.word}<p class="term">{at.word.term}</p>
    <p class="lesson small">{@html at.word.html}</p>
    {#if at.word.say && at.word.say.replace(/"/g, "").toLowerCase() !== at.word.term.toLowerCase()}<p class="from">
        {at.word.say}
      </p>{/if}
  {:else if at && d}<p class="from">
      <Station
        state={finished(progress.marks[d.ref]) ? "known" : progress.marks[d.ref]?.opened ? "underway" : "new"}
        size={11}
        ground="var(--raised)"
      />{[said(d), d.courseTitle].filter(Boolean).join(" · ")}
    </p>
    <p class="term">{d.title}</p>
    {#if part && part !== d.title}<p class="part">{part}</p>{/if}{#if d.summary}<p class="small">
        {d.summary}
      </p>{/if}{/if}
</div>

<style>
  .peek {
    position: fixed;
    inset: auto;
    width: max-content;
    max-width: 348px;
    margin: 0;
    padding: 12px 14px 13px;
    border-radius: 10px;
  }
  p {
    margin: 0;
  }
  .term {
    color: var(--ink);
    font: 600 13.5px/1.4 var(--sans);
    letter-spacing: -0.01em;
  }
  .small {
    display: -webkit-box;
    margin-top: 4px;
    overflow: hidden;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 7;
    line-clamp: 7;
    color: var(--ink-2);
    font: 400 13px/1.55 var(--sans);
  }
  .from {
    display: flex;
    align-items: center;
    gap: 7px;
    margin-bottom: 5px;
    color: var(--ink-4);
    font: 500 11px/1.4 var(--mono);
  }
  .small + .from {
    margin: 6px 0 0;
    font: 400 12.5px/1.4 var(--sans);
  }
  .part {
    color: var(--ink-3);
    font: 400 13px/1.45 var(--sans);
  }
</style>

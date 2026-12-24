<script lang="ts" generics="T extends { id: string }">
  // A strip of tabs that can be reordered and closed. Used for sources and for files, so both behave the same.
  import type { Snippet } from "svelte";
  import { X } from "@lucide/svelte";
  let { items, active, tab, end, start, label, onpick, onclose, onmove, onmenu, soft = () => false }: { items: T[]; active: string | null; tab: Snippet<[T]>; start?: Snippet; end?: Snippet; label: string; onpick: (id: string) => void; onclose?: (id: string) => void; onmove?: (id: string, to: number) => void; onmenu?: (id: string, e: MouseEvent) => void; soft?: (t: T) => boolean } = $props();
  let strip: HTMLElement, held = $state(""), over = $state(-1);
  $effect(() => { active; items.length; requestAnimationFrame(() => strip?.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: "nearest", inline: "nearest" })); });
  function key(e: KeyboardEvent, i: number) { const n = { ArrowLeft: i - 1, ArrowRight: i + 1, Home: 0, End: items.length - 1 }[e.key]; if (n !== undefined && items[n]) { e.preventDefault(); onpick(items[n].id); requestAnimationFrame(() => (strip.querySelectorAll('[role="tab"]')[n] as HTMLElement)?.focus()); } if (e.key === "Delete" && onclose) onclose(items[i].id); }
</script>
<div class="bar">{@render start?.()}
  <div bind:this={strip} class="strip" role="tablist" aria-label={label} tabindex="-1" onwheel={(e) => { if (!e.deltaX) strip.scrollLeft += e.deltaY; }}>
    {#each items as t, i (t.id)}
      <div class={["tab", { over: over === i && held && held !== t.id, soft: soft(t) }]} role="tab" tabindex={t.id === active ? 0 : -1} aria-selected={t.id === active} draggable={!!onmove}
        onpointerdown={(e) => { if (e.button === 0) onpick(t.id); }} onauxclick={(e) => { if (e.button === 1) { e.preventDefault(); onclose?.(t.id); } }} onkeydown={(e) => key(e, i)} oncontextmenu={(e) => { if (onmenu) { e.preventDefault(); onmenu(t.id, e); } }}
        ondragstart={(e) => { held = t.id; e.dataTransfer!.effectAllowed = "move"; }} ondragover={(e) => { if (held) { e.preventDefault(); over = i; } }} ondrop={(e) => { e.preventDefault(); if (held && held !== t.id) onmove?.(held, i); }} ondragend={() => { held = ""; over = -1; }}>
        {@render tab(t)}{#if onclose}<button tabindex="-1" aria-label="Close" onpointerdown={(e) => e.stopPropagation()} onclick={(e) => { e.stopPropagation(); onclose(t.id); }}><X size={12} /></button>{/if}
      </div>
    {/each}
  </div>{@render end?.()}
</div>
<style>
  .bar { display: flex; align-items: center; height: var(--h-tabs); border-bottom: 1px solid var(--line); background: var(--bg); min-width: 0; padding-right: 5px; gap: 2px; }
  .strip { display: flex; align-self: stretch; min-width: 0; flex: 1; overflow-x: auto; scrollbar-width: none; outline: none; }
  .tab { position: relative; display: flex; align-items: center; gap: 7px; flex: none; max-width: 230px; padding: 0 6px 0 11px; color: var(--ink-3); font: 450 12.5px/1 var(--sans); user-select: none; transition: color var(--fast); }
  .tab:hover { color: var(--ink-2); } .tab[aria-selected="true"] { color: var(--ink); } .tab[aria-selected="true"]::after { content: ""; position: absolute; left: 9px; right: 9px; bottom: -1px; height: 2px; border-radius: 2px 2px 0 0; background: var(--path); }
  .tab:focus-visible { outline-offset: -3px; } .soft { font-style: italic; } .over { box-shadow: inset 2px 0 var(--path); }
  button { display: grid; place-items: center; width: 18px; height: 18px; border-radius: 4px; color: var(--ink-4); opacity: 0; } .tab:hover button, .tab[aria-selected="true"] button { opacity: 1; } button:hover { background: var(--press); color: var(--ink); }
</style>

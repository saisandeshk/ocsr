<script lang="ts" generics="T extends { id: string }">
  // A strip of tabs that can be reordered and closed. Used for sources and for files, so both behave the same.
  // Strips that share a `kind` (and differ in `name`) exchange tabs by dragging.
  import type { Snippet } from "svelte";
  import { X } from "@lucide/svelte";
  import { follow, reveal } from "./strip";
  let {
    items,
    active,
    also,
    tab,
    end,
    start,
    label,
    kind = "",
    name = "",
    dim = false,
    onpick,
    onclose,
    onmove,
    onarrive,
    onkeep,
    onmenu,
    soft = () => false,
    fixed = () => false,
  }: {
    items: T[];
    active: string | null;
    /** One that can be seen beside the active one. */ also?: string;
    tab: Snippet<[T]>;
    start?: Snippet;
    end?: Snippet;
    label: string;
    kind?: string;
    name?: string;
    /** Another strip has the focus. */ dim?: boolean;
    /** `enter`: by a click or Enter, and not on the way past with the arrow keys. */ onpick: (
      id: string,
      enter?: boolean,
    ) => void;
    onclose?: (id: string) => void;
    onmove?: (id: string, to: number) => void;
    /** A tab came from the strip called `from`. */ onarrive?: (id: string, from: string, to: number) => void;
    onkeep?: (id: string) => void;
    onmenu?: (id: string, e: MouseEvent) => void;
    soft?: (t: T) => boolean;
    /** Stays: no close button, no closing with the middle button. */ fixed?: (t: T) => boolean;
  } = $props();
  let strip: HTMLElement;
  let held = $state("");
  let over = $state(-1);
  const type = $derived(kind && "ocsr/tab-" + kind);
  $effect(() => {
    active;
    items.length;
    requestAnimationFrame(() => reveal(strip));
  });
  function key(e: KeyboardEvent, i: number) {
    const n = { ArrowLeft: i - 1, ArrowRight: i + 1, Home: 0, End: items.length - 1 }[e.key];
    if (n !== undefined && items[n]) {
      e.preventDefault();
      onpick(items[n].id);
      requestAnimationFrame(() => (strip.querySelectorAll('[role="tab"]')[n] as HTMLElement)?.focus());
    }
    if (e.key === "Enter") onpick(items[i].id, true);
    if (e.key === "Delete" && !fixed(items[i])) onclose?.(items[i].id);
  }
  const mine = (e: DragEvent) => !!held || (!!type && e.dataTransfer!.types.includes(type));
  // Before the tab under the pointer, or after it once past its middle.
  function hover(e: DragEvent) {
    if (!onmove || !mine(e)) return;
    e.preventDefault();
    const at = [...strip.querySelectorAll('[role="tab"]')].findIndex((t) => {
      const r = t.getBoundingClientRect();
      return e.clientX < r.left + r.width / 2;
    });
    over = at < 0 ? items.length : at;
  }
  function drop(e: DragEvent) {
    if (!mine(e)) return;
    e.preventDefault();
    e.stopPropagation();
    const to = over;
    const from = type ? JSON.parse(e.dataTransfer!.getData(type) || "null") : null;
    over = -1;
    if (held) {
      const i = items.findIndex((t) => t.id === held);
      const n = to > i ? to - 1 : to;
      if (n !== i) onmove?.(held, n);
    } else if (from) onarrive?.(from.id, from.name, to);
  }
</script>

<div class={["bar", { dim }]}>
  {@render start?.()}
  <div
    bind:this={strip}
    {@attach follow}
    class="strip fades"
    role="tablist"
    aria-label={label}
    tabindex="-1"
    onwheel={(e) => {
      if (!e.deltaX) strip.scrollLeft += e.deltaY;
    }}
    ondragover={hover}
    ondragleave={(e) => {
      if (!strip.contains(e.relatedTarget as Node)) over = -1;
    }}
    ondrop={drop}
  >
    {#each items as t, i (t.id)}
      <div
        class={[
          "tab",
          {
            over: over === i,
            after: over === items.length && i === items.length - 1,
            soft: soft(t),
            also: t.id === also,
          },
        ]}
        role="tab"
        tabindex={t.id === active ? 0 : -1}
        aria-selected={t.id === active}
        aria-keyshortcuts={onclose && !fixed(t) ? "Delete" : undefined}
        draggable={!!onmove}
        onpointerdown={(e) => {
          if (e.button === 0) onpick(t.id, true);
        }}
        ondblclick={() => onkeep?.(t.id)}
        onmousedown={(e) => {
          if (e.button === 1) e.preventDefault();
        }}
        onauxclick={(e) => {
          if (e.button === 1) {
            e.preventDefault();
            if (!fixed(t)) onclose?.(t.id);
          }
        }}
        onkeydown={(e) => key(e, i)}
        oncontextmenu={(e) => {
          if (onmenu) {
            e.preventDefault();
            onmenu(t.id, e);
          }
        }}
        ondragstart={(e) => {
          held = t.id;
          e.dataTransfer!.effectAllowed = "copyMove";
          if (type) e.dataTransfer!.setData(type, JSON.stringify({ id: t.id, name }));
        }}
        ondragend={() => {
          held = "";
          over = -1;
        }}
      >
        {@render tab(
          t,
        )}{#if onclose && !fixed(t)}<!-- For the pointer. The keys have Delete, which the tab itself says. -->
          <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
          <span
            class="x"
            aria-hidden="true"
            onpointerdown={(e) => e.stopPropagation()}
            onmousedown={(e) => e.preventDefault()}
            onclick={(e) => {
              e.stopPropagation();
              onclose(t.id);
            }}
          >
            <X size={12} />
          </span>{:else if onclose}<span></span>{/if}
      </div>
    {/each}
  </div>
  {@render end?.()}
</div>

<style>
  .bar {
    display: flex;
    align-items: center;
    height: var(--h-tabs);
    border-bottom: 1px solid var(--line);
    background: var(--bg);
    min-width: 0;
    padding-right: 5px;
    gap: 2px;
    flex: none;
  }
  .strip {
    display: flex;
    align-self: stretch;
    min-width: 0;
    flex: 1;
    outline: none;
  }
  .tab {
    position: relative;
    display: flex;
    align-items: center;
    gap: 7px;
    flex: none;
    max-width: 230px;
    padding: 0 6px 0 11px;
    color: var(--ink-3);
    font: 450 12.5px/1 var(--sans);
    user-select: none;
    transition: color var(--fast);
  }
  .tab:hover {
    color: var(--ink-2);
  }
  .tab[aria-selected="true"] {
    color: var(--ink);
  }
  .tab[aria-selected="true"]::after {
    content: "";
    position: absolute;
    left: 9px;
    right: 9px;
    bottom: -1px;
    height: 2px;
    border-radius: 2px 2px 0 0;
    background: var(--path);
  }
  .dim .tab[aria-selected="true"] {
    color: var(--ink-2);
  }
  .dim .tab[aria-selected="true"]::after {
    background: var(--line-3);
  }
  .also {
    color: var(--ink-2);
  }
  .also::after {
    content: "";
    position: absolute;
    left: 9px;
    right: 9px;
    bottom: -1px;
    height: 2px;
    border-radius: 2px 2px 0 0;
    background: var(--path-mid);
  }
  .tab:focus-visible {
    outline-offset: -3px;
  }
  .soft {
    font-style: italic;
  }
  .over {
    box-shadow: inset 2px 0 var(--path);
  }
  .after {
    box-shadow: inset -2px 0 var(--path);
  }
  .tab > span:last-child:empty {
    width: 2px;
  }
  .x {
    display: grid;
    place-items: center;
    width: 18px;
    height: 18px;
    border-radius: 4px;
    color: var(--ink-4);
    opacity: 0;
  }
  .tab:hover .x,
  .tab[aria-selected="true"] .x {
    opacity: 1;
  }
  .x:hover {
    background: var(--press);
    color: var(--ink);
  }
</style>

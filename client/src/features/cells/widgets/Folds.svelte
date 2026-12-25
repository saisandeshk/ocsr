<script lang="ts">
  // Several pages of controls in one place: under lines that open, behind tabs, or one at a time without a word.
  import { ChevronRight } from "@lucide/svelte";
  import { partOf } from "../../../../../shared/cells";
  import { arrows } from "../../../ui/strip";
  import Control, { type View } from "./Control.svelte";
  import { layoutOf, list, text } from "./face";
  let { id, c, host, off }: View = $props();
  const kind = $derived(text(c._model_name).replace("Model", ""));
  const pages = $derived(list(c.children).flatMap((x) => partOf(x) ?? []));
  // Before version 8 the names stood elsewhere.
  const old = $derived((c._titles ?? {}) as Record<string, string>);
  const name = (i: number) => text(list(c.titles)[i]) || old[i] || `Page ${i + 1}`;
  /** One may look into what is only kept, too. */
  let own = $state<number | null>();
  const at = $derived(
    own !== undefined && off ? own : c.selected_index === undefined && kind === "Tab" ? 0 : c.selected_index,
  );
  function pick(i: number | null) {
    own = i;
    host.controls!.move(id, { selected_index: i });
  }
</script>

<div class={kind} style={layoutOf(host, c)}>
  {#if kind === "Accordion"}{#each pages as x, i (x + i)}<section>
        <button aria-expanded={i === at} onclick={() => pick(i === at ? null : i)}>
          <ChevronRight size={14} strokeWidth={1.75} aria-hidden="true" /><span class="cut">{name(i)}</span>
        </button>
        {#if i === at}<div class="page"><Control id={x} {host} /></div>{/if}
      </section>{/each}
  {:else}{#if kind === "Tab"}<div class="tabs" role="tablist" aria-label="Pages" {@attach arrows}>
        {#each pages as _, i}<button
            role="tab"
            aria-selected={i === at}
            tabindex={i === (at ?? 0) ? 0 : -1}
            onclick={() => pick(i)}
          >
            {name(i)}
          </button>{/each}
      </div>{/if}
    {#if typeof at === "number" && pages[at]}{#key at}<div class="page" role={kind === "Tab" ? "tabpanel" : undefined}>
          <Control id={pages[at]} {host} />
        </div>{/key}{/if}{/if}
</div>

<style>
  .Accordion,
  .Tab {
    min-width: 0;
    max-width: min(780px, 100%);
    border: 1px solid var(--line-2);
    border-radius: var(--r-2);
  }
  section + section {
    border-top: 1px solid var(--line);
  }
  section > button {
    display: flex;
    align-items: center;
    gap: 7px;
    width: 100%;
    height: 32px;
    padding: 0 10px;
    border-radius: 5px;
    color: var(--ink-2);
    font: 500 13px/1.4 var(--sans);
    transition: background var(--fast);
  }
  section > button:hover {
    background: var(--hover);
    color: var(--ink);
  }
  section > button > :global(svg) {
    flex: none;
    color: var(--ink-4);
    transition: rotate var(--fast) var(--ease);
  }
  [aria-expanded="true"] {
    color: var(--ink);
  }
  [aria-expanded="true"] > :global(svg) {
    rotate: 90deg;
  }
  .page {
    min-width: 0;
    padding: 8px 12px 10px;
  }
  section > .page {
    padding-top: 2px;
  }
  .Stack > .page {
    padding: 0;
  }
  .tabs {
    display: flex;
    flex-wrap: wrap;
    padding: 0 4px;
    border-bottom: 1px solid var(--line);
  }
  [role="tab"] {
    position: relative;
    height: 32px;
    padding: 0 10px;
    color: var(--ink-3);
    font: 450 12.5px/1 var(--sans);
    transition: color var(--fast);
  }
  [role="tab"]:hover {
    color: var(--ink);
  }
  [aria-selected="true"] {
    color: var(--ink);
  }
  [aria-selected="true"]::after {
    content: "";
    position: absolute;
    inset: auto 10px -1px;
    height: 2px;
    border-radius: 2px;
    background: var(--path);
  }
</style>

<script lang="ts">
  // The names of the terminals, at the right of the panel's bar. A single one is just "Terminal": its name would look like one
  // more part of the panel.
  import { Plus, Search, X } from "@lucide/svelte";
  import { run } from "../../core/commands.svelte";
  import { grab } from "../../ui/grab";
  import { arrows } from "../../ui/strip";
  import Button from "../../ui/Button.svelte";
  import { terminals } from "./terminals.svelte";
  const many = $derived(terminals.list.length > 1);
</script>

<div class="names" role="tablist" aria-label="Terminals" {@attach arrows}>
  {#each terminals.list as t (t.id)}{const here = $derived(t.id === terminals.shown?.id)}
    {#if terminals.renaming === t.id}<input
        {@attach grab}
        value={t.name}
        aria-label="Name of this terminal"
        spellcheck="false"
        onfocus={(e) => e.currentTarget.select()}
        onblur={(e) => terminals.rename(t.id, e.currentTarget.value)}
        onkeydown={(e) => {
          if (e.key === "Enter") e.currentTarget.blur();
          else if (e.key === "Escape") {
            e.stopPropagation();
            e.currentTarget.value = t.name;
            e.currentTarget.blur();
          }
        }}
      />
    {:else if many}<span class={["name", { here }]}>
        <button
          role="tab"
          tabindex={here ? 0 : -1}
          aria-selected={here}
          class="cut"
          onclick={() => terminals.pick(t.id)}
          ondblclick={() => (terminals.renaming = t.id)}
          onauxclick={(e) => e.button === 1 && void terminals.close(t.id)}
        >
          {t.name}
        </button><button class="x" aria-label="Close {t.name}" onclick={() => terminals.close(t.id)}>
          <X size={12} />
        </button>
      </span>{/if}{/each}
</div>
<Button
  look="quiet"
  size="s"
  icon={Search}
  label="Find in this terminal"
  keys="Mod+Shift+F"
  onclick={() => (terminals.finding = !terminals.finding)}
/><Button
  look="quiet"
  size="s"
  icon={Plus}
  label="New terminal"
  keys="Mod+Shift+Backquote"
  onclick={() => run("terminal.new")}
/>

<style>
  .names {
    display: flex;
    align-items: center;
    min-width: 0;
    overflow-x: auto;
    scrollbar-width: none;
    margin-right: 4px;
  }
  .name {
    display: flex;
    align-items: center;
    flex: none;
    max-width: 150px;
    height: 24px;
    padding: 0 3px 0 9px;
    border-radius: var(--r-2);
    color: var(--ink-4);
    font: 450 12px/1 var(--sans);
  }
  .name:hover {
    background: var(--hover);
    color: var(--ink-2);
  }
  .here {
    background: var(--press);
    color: var(--ink);
  }
  .cut {
    height: 100%;
    line-height: 24px;
  }
  .x {
    display: grid;
    place-items: center;
    width: 18px;
    height: 18px;
    margin-left: 2px;
    border-radius: 4px;
    opacity: 0;
    color: var(--ink-3);
  }
  .name:hover .x,
  .x:focus-visible {
    opacity: 1;
  }
  .x:hover {
    background: var(--line-2);
    color: var(--ink);
  }
  input {
    width: 110px;
    height: 24px;
    padding: 0 8px;
    border: 1px solid var(--path-line);
    border-radius: var(--r-2);
    background: var(--bg);
    outline: none;
    color: var(--ink);
    font: 450 12px/1 var(--sans);
  }
</style>

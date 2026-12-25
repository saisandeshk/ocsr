<script lang="ts">
  // One of a list, or some: a menu, round buttons, a list in a box, or all of them side by side.
  import { ChevronDown } from "@lucide/svelte";
  import Choice from "../../../ui/Choice.svelte";
  import type { View } from "./Control.svelte";
  import { list, named, text } from "./face";
  import Say from "./Say.svelte";
  let { id, c, host, off }: View = $props();
  const kind = $derived(text(c._model_name).replace("Model", ""));
  const names = $derived(list(c._options_labels) as string[]);
  const at = $derived(c.index);
  const label = $derived(named(c, "Choice"));
  const pick = (index: unknown) => host.controls!.move(id, { index });
  const rows = $derived(Math.max(2, Math.min(Number(c.rows ?? 5) || 5, 20)));
</script>

{#if kind === "Dropdown"}<span class="menu">
    <select
      class="field"
      disabled={off}
      aria-label={label}
      value={at ?? -1}
      onchange={(e) => pick(+e.currentTarget.value)}
    >
      {#if at === null || at === undefined}<option value={-1} hidden></option>{/if}
      {#each names as n, i}<option value={i}>{n}</option>{/each}
    </select><ChevronDown size={14} strokeWidth={1.75} aria-hidden="true" />
  </span>
{:else if kind === "RadioButtons"}<div
    class={["radios", { flat: c.orientation === "horizontal" }]}
    role="radiogroup"
    aria-label={label}
  >
    {#each names as n, i}<label class={{ off }}>
        <input type="radio" name="of-{id}" disabled={off} checked={i === at} onchange={() => pick(i)} /><span>
          <Say text={n} />
        </span>
      </label>{/each}
  </div>
{:else if kind === "ToggleButtons"}<div class="side" inert={off}>
    <Choice
      options={names.map((n, i) => ({ value: i, label: n, about: text(list(c.tooltips)[i]) || undefined }))}
      value={at as number}
      {label}
      onpick={pick}
    />
  </div>
{:else}{const many = $derived(kind === "SelectMultiple")}<select
    class="field list"
    size={rows}
    multiple={many}
    disabled={off}
    aria-label={label}
    onchange={(e) => {
      const all = [...e.currentTarget.selectedOptions].map((o) => o.index);
      pick(many ? all : (all[0] ?? null));
    }}
  >
    {#each names as n, i}<option value={i} selected={many ? list(at).includes(i) : i === at}>{n}</option>{/each}
  </select>{/if}

<style>
  .field {
    display: block;
    max-width: 320px;
  }
  .menu {
    position: relative;
    display: block;
    max-width: 320px;
  }
  .menu .field {
    padding-right: 28px;
    appearance: none;
    text-overflow: ellipsis;
  }
  .menu > :global(svg) {
    position: absolute;
    right: 9px;
    top: 8px;
    color: var(--ink-4);
    pointer-events: none;
  }
  .radios {
    display: flex;
    flex-direction: column;
    padding: 3px 0;
  }
  .flat {
    flex-flow: row wrap;
    gap: 0 18px;
  }
  label {
    display: flex;
    align-items: baseline;
    gap: 9px;
    padding: 3px 0;
    color: var(--ink);
    font: 400 13px/1.4 var(--sans);
    overflow-wrap: anywhere;
  }
  [type="radio"] {
    flex: none;
    width: 14px;
    height: 14px;
    margin: 0;
    translate: 0 2.5px;
    border: 1.5px solid var(--line-3);
    border-radius: 50%;
    appearance: none;
    transition:
      border var(--fast),
      background var(--fast);
  }
  label:hover [type="radio"]:not(:disabled) {
    border-color: var(--ink-4);
  }
  [type="radio"]:checked {
    border: 4.5px solid var(--path) !important;
    background: var(--on-path);
  }
  .side {
    width: max-content;
    max-width: 100%;
  }
  .side > :global(.choice) {
    flex-wrap: wrap;
  }
  .list {
    height: auto;
    padding: 3px;
    overflow-y: auto;
  }
  option {
    color: var(--ink);
    font: 400 13px/1.45 var(--sans);
  }
  .list option {
    min-height: 0;
    padding: 4px 8px;
    border-radius: var(--r-1);
  }
  .list option:hover {
    background: var(--hover);
  }
  /* The browser has a color of its own for this and gives it up only to a picture. */
  .list option:checked {
    background: linear-gradient(var(--path-mid), var(--path-mid)) var(--bg);
    color: var(--ink);
    -webkit-text-fill-color: var(--ink);
  }
</style>

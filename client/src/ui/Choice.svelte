<script lang="ts" generics="T">
  // One of a few, all in sight. The arrow keys go from one to the next.
  import type { Component } from "svelte";
  import { tip } from "./tip";
  let {
    options,
    value,
    label,
    onpick,
    size = "m",
    fill = false,
  }: {
    options: readonly {
      value: T;
      label: string;
      /** Shown in place of the label, which becomes its name. */ icon?: Component<any>;
      keys?: string;
      /** What it means, for the pointer that rests on it. */ about?: string;
    }[];
    value: NoInfer<T>;
    /** What is chosen here, for those who cannot see it. */ label: string;
    onpick: (v: T) => void;
    size?: "s" | "m";
    /** Takes the whole width, in equal parts. */ fill?: boolean;
  } = $props();
  function key(e: KeyboardEvent & { currentTarget: HTMLElement }) {
    const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
    if (!d) return;
    const all = [...e.currentTarget.querySelectorAll("button")];
    const to = all[all.indexOf(document.activeElement as HTMLButtonElement) + d];
    e.preventDefault();
    e.stopPropagation();
    to?.focus();
  }
</script>

<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<div class={["choice", size, { fill }]} role="group" aria-label={label} onkeydown={key}>
  {#each options as o (o.value)}<button
      type="button"
      class={{ only: o.icon }}
      aria-pressed={o.value === value}
      aria-label={o.icon && o.label}
      onclick={() => onpick(o.value)}
      {@attach tip(o.about ?? (o.icon ? o.label : ""), o.keys)}
    >
      {#if o.icon}<o.icon size={15} strokeWidth={1.75} aria-hidden="true" />{:else}{o.label}{/if}
    </button>{/each}
</div>

<style>
  .choice {
    display: flex;
    flex: none;
    gap: 1px;
    padding: 2px;
    border: 1px solid var(--line-2);
    border-radius: 7px;
  }
  button {
    height: 24px;
    padding: 0 9px;
    border-radius: 5px;
    font: var(--t-control);
    letter-spacing: -0.015em;
    color: var(--ink-3);
    text-align: center;
    white-space: nowrap;
    transition:
      background var(--fast),
      color var(--fast);
  }
  .s button {
    height: 20px;
    padding: 0 7px;
    font-size: 11.5px;
  }
  .fill button {
    flex: 1;
    padding: 0 4px;
  }
  .only {
    display: grid;
    place-items: center;
    width: 27px;
    padding: 0;
    color: var(--ink-4);
  }
  button:hover {
    color: var(--ink);
  }
  [aria-pressed="true"] {
    background: var(--press);
    color: var(--ink);
  }
</style>

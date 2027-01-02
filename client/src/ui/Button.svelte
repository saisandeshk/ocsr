<script lang="ts">
  // Every button. `look`: solid (the one main action), line (the usual), quiet (in toolbars), path (it acts on the line you are on).
  import type { Component, Snippet } from "svelte";
  import type { HTMLButtonAttributes } from "svelte/elements";
  let {
    look = "line",
    size = "m",
    icon,
    label,
    about,
    keys,
    pressed,
    busy = false,
    children,
    class: cls = "",
    ...rest
  }: {
    look?: "solid" | "line" | "quiet" | "path";
    size?: "s" | "m" | "l";
    icon?: Component<any>;
    label?: string;
    /** A sentence for the pointer that rests on a button whose words do not say it all. */ about?: string;
    keys?: string;
    pressed?: boolean;
    busy?: boolean;
    children?: Snippet;
  } & HTMLButtonAttributes = $props();
  import { tip } from "./tip";
  const Icon = $derived(icon);
</script>

<button
  type="button"
  class={[`b ${look} ${size} ${cls}`, { only: !children, busy }]}
  aria-label={children ? undefined : label}
  aria-pressed={pressed}
  aria-busy={busy || undefined}
  {@attach tip(about ?? (children && !keys ? "" : [label || "", keys || ""]))}
  {...rest}
>
  {#if Icon}<Icon
      size={size === "s" ? 14 : size === "l" ? 17 : 15}
      strokeWidth={1.75}
      aria-hidden="true"
    />{/if}{@render children?.()}
</button>

<style>
  .b {
    position: relative;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 7px;
    flex: none;
    max-width: 100%;
    height: 30px;
    padding: 0 11px;
    border-radius: var(--r-2);
    border: 1px solid transparent;
    font: var(--t-control);
    letter-spacing: -0.015em;
    white-space: nowrap;
    color: var(--ink-2);
    transition:
      background var(--fast),
      color var(--fast),
      border-color var(--fast);
    user-select: none;
  }
  .s {
    height: 26px;
    padding: 0 8px;
    gap: 6px;
    font-size: 11.5px;
  }
  .l {
    height: 38px;
    padding: 0 16px;
    font-size: 13px;
    border-radius: var(--r-3);
  }
  /* A name in it that may be long: that gives way, and the icon does not. */
  .b > :global(svg) {
    flex: none;
  }
  .b > :global(.cut) {
    line-height: 1.5;
  }
  /* The key that does the same, where it is worth learning. */
  .b > :global(kbd) {
    margin-left: 2px;
    font-weight: 450;
  }
  .line > :global(kbd) {
    color: var(--ink-3);
  }
  .only {
    padding: 0;
    width: 30px;
  }
  .s.only {
    width: 26px;
  }
  .l.only {
    width: 38px;
  }
  .line {
    border-color: var(--line-2);
    background: transparent;
    color: var(--ink);
  }
  .line:hover:not(:disabled) {
    background: var(--hover);
    border-color: var(--line-3);
  }
  .quiet {
    color: var(--ink-3);
  }
  .quiet:hover:not(:disabled) {
    background: var(--hover);
    color: var(--ink);
  }
  .quiet[aria-pressed="true"],
  .line[aria-pressed="true"] {
    background: var(--press);
    color: var(--ink);
  }
  .solid {
    background: var(--solid);
    color: var(--on-solid);
    font-weight: 600;
  }
  .solid:hover:not(:disabled) {
    background: color-mix(in srgb, var(--solid) 88%, var(--bg));
  }
  .path {
    background: var(--path);
    color: var(--on-path);
    font-weight: 650;
  }
  .path:hover:not(:disabled) {
    background: color-mix(in srgb, var(--path) 88%, var(--ink));
  }
  /* What cannot be done now has no color: a faded one would look like another line's. */
  .solid:disabled,
  .path:disabled {
    background: var(--press);
    color: var(--ink-4);
    opacity: 1;
  }
  .b:active:not(:disabled) {
    transform: translateY(0.5px);
  }
  .busy::after {
    content: "";
    position: absolute;
    left: 0;
    bottom: -1px;
    height: 2px;
    width: 40%;
    border-radius: 2px;
    background: currentColor;
    animation: run 1s var(--ease) infinite alternate;
  }
  @keyframes run {
    to {
      left: 60%;
    }
  }
</style>

<script lang="ts" module>
  import type { Component } from "svelte";
  export type Item =
    | {
        label: string;
        icon?: Component<any>;
        keys?: string;
        note?: string;
        checked?: boolean;
        danger?: boolean;
        disabled?: boolean;
        run: () => void;
      }
    | "line"
    | { heading: string };
</script>

<script lang="ts">
  // A menu opened by its button, or at a point (right-click). Arrow keys, typing a letter, Enter, Esc.
  import type { Snippet } from "svelte";
  import { Check } from "@lucide/svelte";
  import { pretty } from "./tip";
  let {
    items,
    button,
    align = "start",
    width = 220,
  }: {
    items: Item[] | (() => Item[]);
    button?: Snippet<[{ toggle: (e?: Event) => void; open: boolean }]>;
    align?: "start" | "end";
    width?: number;
  } = $props();
  let el: HTMLElement;
  let open = $state(false);
  $effect(() => {
    if (!button) return;
    el.previousElementSibling!.ariaHasPopup = "menu";
    el.previousElementSibling!.ariaExpanded = `${open}`;
  });
  let anchor: HTMLElement | undefined;
  let from: HTMLElement | undefined; // what had the focus, and gets it back
  let list = $state<Item[]>([]);
  function place(x: number, y: number, top = y) {
    const r = el.getBoundingClientRect();
    el.style.left = Math.max(6, Math.min(x, innerWidth - r.width - 6)) + "px";
    el.style.top =
      (y + r.height + 6 > innerHeight && top - r.height > 6
        ? top - r.height
        : Math.min(y, innerHeight - r.height - 6)) + "px";
  }
  const fill = () => (list = typeof items === "function" ? items() : items);
  export function toggle(e?: Event) {
    if (open) return el.hidePopover();
    anchor = (e?.currentTarget as HTMLElement) || anchor;
    const a = document.activeElement as HTMLElement | null;
    from = a && a !== document.body ? a : anchor;
    fill();
    requestAnimationFrame(() => {
      el.showPopover();
      const a = anchor!.getBoundingClientRect();
      const r = el.getBoundingClientRect();
      place(align === "end" ? a.right - r.width : a.left, a.bottom + 5, a.top - 5);
      (el.querySelector<HTMLElement>("[data-on]") ?? el.querySelector<HTMLElement>("button:not(:disabled)"))?.focus({
        preventScroll: true,
      });
    });
  }
  export function openAt(x: number, y: number) {
    const a = document.activeElement as HTMLElement | null;
    from = a && a !== document.body ? a : undefined;
    fill();
    requestAnimationFrame(() => {
      el.showPopover();
      place(x, y);
      el.querySelector<HTMLElement>("button:not(:disabled)")?.focus({ preventScroll: true });
    });
  }
  function key(e: KeyboardEvent) {
    const b = [...el.querySelectorAll<HTMLElement>("button:not(:disabled)")];
    const i = b.indexOf(document.activeElement as HTMLElement);
    const go = (n: number) => {
      e.preventDefault();
      b[(n + b.length) % b.length]?.focus();
    };
    if (e.key === "ArrowDown") go(i + 1);
    else if (e.key === "ArrowUp") go(i - 1);
    else if (e.key === "Home") go(0);
    else if (e.key === "End") go(-1);
    else if (e.key.length === 1 && /\S/.test(e.key)) {
      const n = b.findIndex((x, k) => k > i && x.textContent!.trim().toLowerCase().startsWith(e.key.toLowerCase()));
      if (n >= 0) go(n);
    }
  }
</script>

{@render button?.({ toggle, open })}
<div
  bind:this={el}
  popover="auto"
  class="sheet menu"
  role="menu"
  tabindex="-1"
  style:width={width + "px"}
  onkeydown={key}
  ontoggle={(e) => {
    open = e.newState === "open";
    // Back to what had it, unless what was chosen has put it somewhere already.
    if (!open && (document.activeElement === document.body || el.contains(document.activeElement)))
      from?.focus({ preventScroll: true });
  }}
>
  {#each list as i}
    {#if i === "line"}<hr />{:else if "heading" in i}<p class="label">{i.heading}</p>
    {:else}<button
        class={[{ danger: i.danger }]}
        role={i.checked === undefined ? "menuitem" : "menuitemradio"}
        aria-checked={i.checked}
        disabled={i.disabled}
        data-on={i.checked || undefined}
        onclick={() => {
          el.hidePopover();
          i.run();
        }}
      >
        <span class="ic">
          {#if i.checked}<Check size={14} />{:else if i.icon}<i.icon size={14} strokeWidth={1.75} />{/if}
        </span><span class="cut">{i.label}</span>{#if i.note}<small>{i.note}</small>{/if}{#if i.keys}<kbd>
            {pretty(i.keys)}
          </kbd>{/if}
      </button>{/if}
  {/each}
</div>

<style>
  .menu {
    position: fixed;
    inset: auto;
    margin: 0;
    padding: 5px;
    max-height: min(70vh, 560px);
    overflow: auto;
  }
  button {
    display: flex;
    align-items: center;
    gap: 9px;
    width: 100%;
    min-height: 28px;
    padding: 4px 8px 4px 6px;
    border-radius: var(--r-2);
    color: var(--ink-2);
    font: var(--t-ui);
  }
  button:hover,
  button:focus {
    background: var(--press);
    color: var(--ink);
    outline: none;
  }
  .danger:hover,
  .danger:focus {
    color: var(--bad);
  }
  .ic {
    display: grid;
    place-items: center;
    flex: none;
    width: 16px;
    color: var(--ink-3);
  }
  kbd,
  small {
    margin-left: auto;
    padding-left: 14px;
    font: 400 11px/1 var(--mono);
    color: var(--ink-4);
    white-space: nowrap;
  }
  hr {
    height: 1px;
    margin: 5px 6px;
    border: 0;
    background: var(--line-2);
  }
  .label {
    padding: 7px 8px 4px;
  }
</style>

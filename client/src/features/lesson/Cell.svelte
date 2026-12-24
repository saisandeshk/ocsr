<script lang="ts">
  // What can be done with a block of code: quiet until the pointer or the focus comes near, Run always there.
  import { Bug, Check, Copy, Ellipsis, History, PencilLine, Play, RotateCcw } from "@lucide/svelte";
  import type { Cell } from "../../../../shared/types";
  import { commands } from "../../core/commands.svelte";
  import Button from "../../ui/Button.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import type { Lab } from "./lab.svelte";
  let { cell, lab }: { cell: Cell; lab: Lab } = $props();
  const told = $derived(lab.told[cell.id] ?? {});
  const runs = $derived(lab.runs(cell));
  const native = $derived(["c", "cpp", "python", "rust", "zig"].includes(cell.lang));
  let copied = $state(false);
  const copy = async () => {
    await lab.copy(cell);
    copied = true;
    setTimeout(() => (copied = false), 1200);
  };
  const items = (): Item[] => [
    ...((native && commands["debug.start"]
      ? [{ label: "Debug it", icon: Bug, run: () => void lab.go(cell, "debug.start") }, "line"]
      : []) as Item[]),
    { label: "Copy the code", icon: Copy, run: () => void copy() },
    {
      label: "Back to the lesson's version",
      icon: RotateCcw,
      disabled: !told.changed,
      run: () => void lab.reset(cell),
    },
  ];
</script>

<span class="tools" data-ours>
  {#if told.changed}<span class="mine">Yours</span>{/if}
  <span class="near">
    <Button look="quiet" size="s" icon={copied ? Check : Copy} label="Copy" onclick={copy} />{#if runs}<Button
        look="quiet"
        size="s"
        icon={PencilLine}
        label="Open in the editor"
        onclick={() => lab.edit(cell)}
      />{#if native && commands["trace.record"]}<Button
          look="quiet"
          size="s"
          icon={History}
          label="Record it, and go through it line by line"
          onclick={() => lab.go(cell, "trace.record")}
        />{/if}{#if native || told.changed}<Menu {items} align="end" width={230}>
          {#snippet button({ toggle, open })}<Button
              look="quiet"
              size="s"
              icon={Ellipsis}
              label="More"
              pressed={open || undefined}
              onclick={toggle}
            />{/snippet}
        </Menu>{/if}{/if}
  </span>
  {#if runs}<Button look="line" size="s" icon={Play} busy={told.busy} onclick={() => lab.go(cell, "run.go")}>
      Run
    </Button>{/if}
</span>

<style>
  .tools {
    display: flex;
    align-items: center;
    gap: 4px;
    margin-left: auto;
    padding-left: 8px;
  }
  .near {
    display: flex;
    align-items: center;
    gap: 1px;
    opacity: 0;
    transition: opacity var(--fast);
  }
  :global(.code:hover) .near,
  .near:focus-within,
  .near:has(:global([aria-pressed="true"])) {
    opacity: 1;
  }
  .mine {
    padding: 0 6px;
    color: var(--path);
  }
  @media (hover: none) {
    .near {
      opacity: 1;
    }
  }
</style>

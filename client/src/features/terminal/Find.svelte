<script lang="ts">
  // Search in what a terminal shows.
  import { ArrowDown, ArrowUp, X } from "@lucide/svelte";
  import Button from "../../ui/Button.svelte";
  import { grab } from "../../ui/grab";
  import type { Screen } from "./screen";
  let { screen, onclose }: { screen: Screen; onclose: () => void } = $props();
  let text = $state("");
  let at = $state(-1);
  let count = $state(0);
  $effect(() => {
    screen.onFound((i, n) => {
      at = i;
      count = n;
    });
    return () => void screen.search("");
  });
</script>

<div class="find sheet" role="search">
  <input
    {@attach grab}
    aria-label="Find in the output"
    placeholder="Find"
    spellcheck="false"
    bind:value={text}
    oninput={() => {
      if (!screen.search(text, false, true)) count = 0;
    }}
    onkeydown={(e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        screen.search(text, e.shiftKey);
      }
      if (e.key === "Escape") {
        e.stopPropagation();
        onclose();
      }
    }}
  />
  <span class="num">{text ? (count ? `${at + 1} of ${count}` : "none") : ""}</span>
  <Button
    look="quiet"
    size="s"
    icon={ArrowUp}
    label="Previous"
    keys="Shift+Enter"
    onclick={() => screen.search(text, true)}
  /><Button
    look="quiet"
    size="s"
    icon={ArrowDown}
    label="Next"
    keys="Enter"
    onclick={() => screen.search(text)}
  /><Button look="quiet" size="s" icon={X} label="Close" onclick={onclose} />
</div>

<style>
  .find {
    position: absolute;
    z-index: 6;
    top: 6px;
    right: 16px;
    display: flex;
    align-items: center;
    gap: 2px;
    padding: 4px;
    border-radius: var(--r-3);
  }
  input {
    width: 150px;
    height: 26px;
    padding: 0 8px;
    border: 0;
    background: none;
    color: var(--ink);
    font: 400 12.5px/1 var(--mono);
    outline: none;
  }
  .num {
    min-width: 52px;
    text-align: right;
    padding-right: 6px;
  }
</style>

<script lang="ts">
  // A modal sheet. Esc and a click outside close it. Focus starts on [autofocus] and returns where it was.
  import type { Snippet } from "svelte";
  import { X } from "@lucide/svelte";
  import Button from "./Button.svelte";
  let {
    open = $bindable(false),
    title,
    width = 460,
    bare = false,
    children,
    footer,
    onclose,
  }: {
    open?: boolean;
    title: string;
    width?: number;
    bare?: boolean;
    children: Snippet;
    footer?: Snippet;
    onclose?: () => void;
  } = $props();
  let el: HTMLDialogElement;
  $effect(() => {
    if (open && !el.open) el.showModal();
    else if (!open && el.open) el.close();
  });
</script>

<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
<dialog
  bind:this={el}
  class="sheet"
  style:width={`min(${width}px, calc(100vw - 32px))`}
  aria-label={title}
  onclose={() => {
    if (el.open) return; // this comes late, and it may be open again by then
    open = false;
    onclose?.();
  }}
  onpointerdown={(e) => {
    if (e.target === el) {
      const r = el.getBoundingClientRect();
      if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) el.close();
    }
  }}
>
  {#if open}{#if !bare}<header>
        <h2>{title}</h2>
        <Button look="quiet" size="s" icon={X} label="Close" onclick={() => el.close()} />
      </header>{/if}
    <div class={[{ body: !bare }]}>{@render children()}</div>
    {#if footer}<footer>{@render footer()}</footer>{/if}{/if}
</dialog>

<style>
  dialog {
    max-width: none;
    max-height: calc(100vh - 80px);
    padding: 0;
    overflow: hidden;
    margin: 12vh auto auto;
  }
  dialog[open] {
    display: flex;
    flex-direction: column;
  }
  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 14px 12px 0 18px;
  }
  h2 {
    font: 600 14px/1.4 var(--sans);
  }
  .body {
    padding: 12px 18px 18px;
    overflow: auto;
  }
  footer {
    display: flex;
    justify-content: flex-end;
    gap: 8px;
    padding: 12px 18px;
    border-top: 1px solid var(--line);
  }
</style>

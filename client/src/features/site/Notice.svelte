<script lang="ts">
  // What stands in for a page or a video that cannot be shown: what happened, and what to do now.
  import type { Snippet } from "svelte";
  let {
    icon,
    title,
    text,
    name,
    note,
    children,
  }: {
    icon?: string;
    title: string;
    text: string;
    /** Whose page it is, under the picture. */ name?: string;
    note?: string;
    children?: Snippet;
  } = $props();
</script>

<section class="notice" role="status">
  {#if name}<p class="who">
      {#if icon}<img src={icon} alt="" width="16" height="16" />{/if}<span class="cut">{name}</span>
    </p>{/if}
  <h2>{title}</h2>
  <p class="text">{text}</p>
  {#if children}<div class="do">{@render children()}</div>{/if}
  {#if note}<small>{note}</small>{/if}
</section>

<style>
  .notice {
    position: absolute;
    inset: 0;
    display: grid;
    place-content: center;
    justify-items: center;
    padding: 24px;
    overflow: auto;
    background: var(--surface);
    text-align: center;
    color: var(--ink-3);
  }
  .who {
    display: flex;
    align-items: center;
    gap: 8px;
    max-width: 100%;
    margin-bottom: 14px;
    font: var(--t-control);
    color: var(--ink-4);
  }
  img {
    border-radius: 3px;
  }
  h2 {
    max-width: 420px;
    font: 600 17px/1.35 var(--sans);
    overflow-wrap: anywhere;
  }
  .text {
    max-width: 380px;
    margin-top: 6px;
    font: 400 13.5px/1.55 var(--sans);
    text-wrap: pretty;
  }
  .do {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 8px;
    margin-top: 18px;
  }
  small {
    max-width: 340px;
    margin-top: 22px;
    color: var(--ink-4);
    font-size: 12px;
    text-wrap: pretty;
  }
</style>

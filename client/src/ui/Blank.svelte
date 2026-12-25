<script lang="ts">
  // Where there is nothing yet, or something did not come: what goes here, in a sentence, and the first step.
  import type { Snippet } from "svelte";
  let {
    title,
    children,
    action,
    page = false,
    over = false,
    alert = false,
  }: {
    title?: string;
    children?: Snippet;
    action?: Snippet;
    /** The whole screen is empty, not a part of it. */ page?: boolean;
    /** Lies over what will be filled, which stays where it is. */ over?: boolean;
    /** Something went wrong: it is read out. */ alert?: boolean;
  } = $props();
</script>

<div class={["blank", { page, over }]} role={alert ? "alert" : undefined}>
  {#if title}<h2>{title}</h2>{/if}
  {#if children}<p>{@render children()}</p>{/if}
  {#if action}<div class="act">{@render action()}</div>{/if}
</div>

<style>
  /* A little above the middle, where the eye takes it for the middle. */
  .blank {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    height: 100%;
    min-height: 0;
    padding: 20px 24px 7%;
    text-align: center;
  }
  .over {
    position: absolute;
    inset: 0;
  }
  h2 {
    font: 600 14px/1.45 var(--sans);
  }
  p {
    max-width: 400px;
    color: var(--ink-3);
    font: var(--t-ui);
    text-wrap: balance;
  }
  h2 + p {
    margin-top: 4px;
  }
  .act {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 8px;
    max-width: 100%;
    margin-top: 14px;
  }
  .act:empty {
    display: none;
  }
  .page {
    min-height: 56vh;
  }
  .page h2 {
    font: 600 20px/1.3 var(--sans);
    letter-spacing: -0.018em;
  }
  .page p {
    max-width: 440px;
    font: var(--t-read);
    line-height: 1.6;
  }
  .page h2 + p {
    margin-top: 6px;
  }
  .page .act {
    margin-top: 20px;
  }
</style>

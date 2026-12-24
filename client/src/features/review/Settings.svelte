<script lang="ts">
  import { prefs, setPref } from "../../core/prefs.svelte";
  import { review } from "./review.svelte";
  const most = $derived(prefs.reviewMost ?? 40);
  const fresh = $derived(prefs.reviewFresh ?? 10);
  const sure = $derived(prefs.reviewRetention ?? 0.9);
</script>

{#snippet number(
  value: number,
  set: (n: number) => void,
  by: number,
  min: number,
  max: number,
  show: (n: number) => string = String,
)}<div class="step">
    <button aria-label="Less" disabled={value <= min} onclick={() => set(Math.max(min, +(value - by).toFixed(2)))}>
      −
    </button><b>{show(value)}</b><button
      aria-label="More"
      disabled={value >= max}
      onclick={() => set(Math.min(max, +(value + by).toFixed(2)))}
    >
      +
    </button>
  </div>{/snippet}
<div class="row">
  <span>Questions a day, at most</span>{@render number(most, (n) => setPref("reviewMost", n), 5, 5, 300)}
</div>
<div class="row">
  <span>New ones among them<small>They come from lessons you have read</small></span>{@render number(
    fresh,
    (n) => setPref("reviewFresh", n),
    1,
    0,
    60,
  )}
</div>
<div class="row">
  <span>How sure you want to stay<small>Higher means more reviews</small></span>{@render number(
    sure,
    (n) => setPref("reviewRetention", n),
    0.01,
    0.75,
    0.96,
    (n: number) => `${Math.round(n * 100)}%`,
  )}
</div>
<div class="row">
  <span>Take them with you<small>{review.summary?.total ?? 0} questions, as a file that Anki reads</small></span><a
    href="/api/review/export"
    download
  >
    Download
  </a>
</div>

<style>
  .step {
    display: flex;
    align-items: center;
    padding: 2px;
    border: 1px solid var(--line-2);
    border-radius: 7px;
  }
  .step button {
    width: 26px;
    height: 25px;
    border-radius: 5px;
    color: var(--ink-3);
    text-align: center;
  }
  .step button:hover:not(:disabled) {
    background: var(--hover);
    color: var(--ink);
  }
  b {
    min-width: 42px;
    text-align: center;
    color: var(--ink);
    font: 500 12px/1 var(--mono);
  }
  a {
    padding: 7px 11px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-2);
    color: var(--ink);
    font: var(--t-control);
    text-decoration: none;
  }
  a:hover {
    background: var(--hover);
  }
</style>

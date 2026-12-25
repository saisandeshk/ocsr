<script lang="ts">
  import { prefs, setPref } from "../../core/prefs.svelte";
  import Step from "../../ui/Step.svelte";
  import { review } from "./review.svelte";
  const most = $derived(prefs.reviewMost ?? 40);
  const fresh = $derived(prefs.reviewFresh ?? 10);
  const sure = $derived(prefs.reviewRetention ?? 0.9);
</script>

<div class="row">
  <span>Questions a day, at most</span><Step
    label="Questions a day"
    value={most}
    by={5}
    min={5}
    max={300}
    onset={(n) => setPref("reviewMost", n)}
  />
</div>
<div class="row">
  <span>New ones among them<small>They come from lessons you have read</small></span><Step
    label="New ones a day"
    value={fresh}
    min={0}
    max={60}
    onset={(n) => setPref("reviewFresh", n)}
  />
</div>
<div class="row">
  <span>How sure you want to stay<small>Higher means more reviews</small></span><Step
    label="How sure"
    value={sure}
    by={0.01}
    min={0.75}
    max={0.96}
    show={(n) => `${Math.round(n * 100)}%`}
    onset={(n) => setPref("reviewRetention", n)}
  />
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

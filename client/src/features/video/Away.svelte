<script lang="ts">
  // A video that plays while something else is in front: stop it, or go back to it.
  import { Pause, Play } from "@lucide/svelte";
  import { desk } from "../../core/desk.svelte";
  import Button from "../../ui/Button.svelte";
  import { tip } from "../../ui/tip";
  import { clock } from "./lines";
  import { away, toggle } from "./reels.svelte";
  const r = $derived(away());
</script>

{#if r}<div class="away">
    <Button
      look="quiet"
      size="s"
      icon={r.playing ? Pause : Play}
      label={r.playing ? "Pause the video" : "Play the video"}
      keys="Alt+K"
      onclick={() => toggle(r)}
    /><button class="to" onclick={() => desk.show(r.id)} {@attach tip(`Go to ${r.title}`)}>
      <span class="cut">{r.title}</span><span class="num">{clock(r.at)}</span>
    </button>
  </div>{/if}

<style>
  .away {
    display: flex;
    align-items: center;
    min-width: 0;
    height: 28px;
    border: 1px solid var(--line-2);
    border-radius: 7px;
  }
  .to {
    display: flex;
    align-items: center;
    gap: 8px;
    min-width: 0;
    max-width: 190px;
    height: 100%;
    padding: 0 9px 0 3px;
    color: var(--ink-3);
    font: var(--t-ui);
    font-size: 12px;
  }
  .to:hover {
    color: var(--ink);
  }
  @media (width < 1100px) {
    .to .cut {
      display: none;
    }
  }
</style>

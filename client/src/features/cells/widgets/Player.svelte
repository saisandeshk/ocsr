<script lang="ts">
  // Goes through values by itself. The desk counts, for all windows, and never faster than what hangs on it can follow.
  import { Pause, Play, Repeat, SkipBack } from "@lucide/svelte";
  import Button from "../../../ui/Button.svelte";
  import type { View } from "./Control.svelte";
  import { named } from "./face";
  let { id, c, host, off }: View = $props();
  const [min, max, value] = $derived([Number(c.min ?? 0), Number(c.max ?? 100), Number(c.value ?? 0)]);
  const move = (state: object) => host.controls!.move(id, { ...state });
  // At the end it begins anew.
  const go = () => move(c.playing ? { playing: false } : { ...(value >= max ? { value: min } : {}), playing: true });
</script>

<div role="group" aria-label={named(c, "Player")}>
  <Button
    look="line"
    icon={c.playing ? Pause : Play}
    label={c.playing ? "Pause" : "Play"}
    disabled={off}
    onclick={go}
  />
  <Button
    look="quiet"
    icon={SkipBack}
    label="Back to the beginning"
    disabled={off}
    onclick={() => move({ playing: false, value: min })}
  />
  {#if c.show_repeat !== false}<Button
      look="quiet"
      icon={Repeat}
      label="Again and again"
      disabled={off}
      pressed={!!c.repeat}
      onclick={() => move({ repeat: !c.repeat })}
    />{/if}
</div>

<style>
  div {
    display: flex;
    gap: 2px;
  }
</style>

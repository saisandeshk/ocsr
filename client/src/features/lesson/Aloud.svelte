<script lang="ts">
  // While a page is read aloud: pause, a sentence back or on, how fast, and with which voice.
  import { Pause, Play, SkipBack, SkipForward, X } from "@lucide/svelte";
  import { prefs, setPref } from "../../core/prefs.svelte";
  import Button from "../../ui/Button.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { aloud } from "./aloud.svelte";
  const rate = $derived(prefs.voiceRate ?? 1);
  const how = (): Item[] => [
    { heading: "How fast" },
    ...[0.8, 1, 1.2, 1.5, 1.8].map((n) => ({
      label: `${n}×`,
      checked: rate === n,
      run: () => {
        setPref("voiceRate", n);
        aloud.anew();
      },
    })),
    "line",
    { heading: "Voice" },
    ...aloud
      .voices()
      .slice(0, 12)
      .map((v) => ({
        label: v.name.replace(/^Microsoft |^Google /, ""),
        checked: prefs.voice === v.name,
        run: () => {
          setPref("voice", v.name);
          aloud.anew();
        },
      })),
  ];
</script>

<div class="aloud" role="toolbar" aria-label="Reading aloud">
  <Button look="quiet" size="s" icon={SkipBack} label="A sentence back" onclick={() => aloud.step(-1)} />
  <Button
    look="line"
    size="s"
    icon={aloud.paused ? Play : Pause}
    label={aloud.paused ? "Go on reading aloud" : "Pause"}
    keys="Alt+Shift+L"
    onclick={() => aloud.toggle()}
  />
  <Button look="quiet" size="s" icon={SkipForward} label="Next sentence" onclick={() => aloud.step(1)} />
  <Menu items={how} align="end" width={230}>
    {#snippet button({ toggle })}<Button look="quiet" size="s" about="How fast, and which voice" onclick={toggle}>
        {rate}×
      </Button>{/snippet}
  </Menu>
  <Button look="quiet" size="s" icon={X} label="Stop reading aloud" onclick={() => aloud.stop()} />
</div>

<style>
  .aloud {
    position: absolute;
    z-index: 5;
    right: 18px;
    bottom: 16px;
    display: flex;
    align-items: center;
    gap: 2px;
    padding: 5px;
    border-radius: var(--r-4);
    background: var(--raised);
    box-shadow: var(--shadow);
  }
</style>

<script lang="ts">
  // Pictures, sound and films that a program holds as bytes.
  import type { Ref } from "../../../../../shared/cells";
  import Picture from "../Picture.svelte";
  import { textOf, urlOf } from "../results";
  import type { View } from "./Control.svelte";
  import { layoutOf, named, text } from "./face";
  let { c, host }: View = $props();
  const kind = $derived(text(c._model_name).replace("Model", ""));
  const ref = $derived((c.value as Ref | undefined)?.ref ? (c.value as Ref) : undefined);
  const size = (v: unknown) => parseInt(text(v)) || undefined;
  let there = $state("");
  // The bytes may be an address.
  $effect(() => {
    if (!ref || c.format !== "url") return;
    void textOf(ref).then((t) => /^(https?:|data:)/.test(t) && (there = t), () => {}); // prettier-ignore
  });
  const src = $derived(!ref?.size ? "" : c.format === "url" ? there : urlOf(ref));
</script>

{#if src}<div style={layoutOf(host, c)}>
    {#if kind === "Image"}<Picture {src} size={[size(c.width), size(c.height)]} alt={named(c, "Picture")} />
    {:else if kind === "Audio"}<audio {src} controls loop={!!c.loop}></audio>
    {:else}<!-- svelte-ignore a11y_media_has_caption --><video
        {src}
        controls
        loop={!!c.loop}
        width={size(c.width)}
        height={size(c.height)}
      ></video>{/if}
  </div>{/if}

<style>
  div {
    max-width: 100%;
  }
  audio {
    display: block;
    height: 36px;
    max-width: 100%;
  }
  video {
    display: block;
    max-width: 100%;
    max-height: 480px;
  }
</style>

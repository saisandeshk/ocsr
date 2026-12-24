<script lang="ts">
  // A small picture of a page, drawn by the server. On dark paper it is darkened like the page itself.
  import { pictureOf } from "./dark";
  let { id, n = 1, dark = false }: { id: string; n?: number; dark?: boolean } = $props();
  let canvas: HTMLCanvasElement;
  let here = $state(false);
  $effect(() => {
    const stop = new AbortController();
    const of = [id, n, dark] as const;
    const start = setTimeout(async () => {
      try {
        const b = await pictureOf(...of, stop.signal);
        canvas.width = b.width;
        canvas.height = b.height;
        canvas.getContext("bitmaprenderer")!.transferFromImageBitmap(b);
        here = true;
      } catch {}
    }, 60);
    return () => {
      clearTimeout(start);
      stop.abort();
    };
  });
</script>

<canvas bind:this={canvas} class={[{ here }]}></canvas>

<style>
  canvas {
    display: block;
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: top;
    opacity: 0;
    transition: opacity var(--fast);
  }
  .here {
    opacity: 1;
  }
</style>

<script lang="ts">
  // A piece of a page, drawn anew at the size it is shown: sharp, and dark where the page is.
  import type { Box } from "../../../../shared/cut";
  import { drawCut, inTurn } from "./engine";
  import type { Reading } from "./reading.svelte";
  let { r, page, box, w, name }: { r: Reading; page: number; box: Box; w: number; name: string } = $props();
  let canvas: HTMLCanvasElement;
  let drawn = $state(false);
  let failed = $state(false);
  const h = $derived((w * (box[3] - box[1])) / (box[2] - box[0]));
  $effect(() => {
    if (!r.file) return;
    const [scale, dark, n, b] = [(w * r.dpr) / (box[2] - box[0]), r.dark, page, box];
    const stop = new AbortController();
    const start = setTimeout(
      async () => {
        try {
          const p = await r.page(n);
          const i = await inTurn(
            () => -1,
            stop.signal,
            () => drawCut(p, b, scale, dark, stop.signal),
          );
          if (stop.signal.aborted) return i.close();
          canvas.width = i.width;
          canvas.height = i.height;
          canvas.getContext("bitmaprenderer")!.transferFromImageBitmap(i);
          drawn = true;
          failed = false;
        } catch {
          if (!stop.signal.aborted) failed = !drawn;
        }
      },
      drawn ? 130 : 0,
    ); // while it grows under the hand, the old picture is stretched
    return () => {
      clearTimeout(start);
      stop.abort();
    };
  });
</script>

<div class={["piece", { dark: r.dark }]} style:width={w + "px"} style:height={h + "px"} role="img" aria-label={name}>
  <canvas bind:this={canvas} class={[{ drawn }]}></canvas>
  {#if failed}<p>This did not arrive.</p>{/if}
</div>

<style>
  .piece {
    position: relative;
    box-sizing: content-box;
    padding: 7px;
    border-radius: 4px;
    background: #fff;
  }
  .dark {
    background: var(--surface);
  }
  canvas {
    display: block;
    width: 100%;
    height: 100%;
    opacity: 0;
    transition: opacity var(--fast);
  }
  .drawn {
    opacity: 1;
  }
  p {
    position: absolute;
    inset: 0;
    display: grid;
    place-content: center;
    color: #555;
  }
  .dark p {
    color: var(--ink-4);
  }
</style>

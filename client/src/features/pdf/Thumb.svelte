<script lang="ts">
  // A small picture of a page, drawn by the server. On dark paper it is darkened like the page itself.
  import { darken } from "./dark";
  let { id, n = 1, dark = false }: { id: string; n?: number; dark?: boolean } = $props();
  let canvas: HTMLCanvasElement, here = $state(false);
  $effect(() => {
    const stop = new AbortController(), url = `/api/library/${id}/page/${n}`, night = dark;
    const start = setTimeout(async () => { try { const res = await fetch(url, { signal: stop.signal }); if (!res.ok) return; let b = await createImageBitmap(await res.blob()); if (night) b = await darken(b, JSON.parse(res.headers.get("X-Images") || "[]")); if (stop.signal.aborted) return b.close(); canvas.width = b.width; canvas.height = b.height; canvas.getContext("bitmaprenderer")!.transferFromImageBitmap(b); here = true; } catch {} }, 60);
    return () => { clearTimeout(start); stop.abort(); };
  });
</script>
<canvas bind:this={canvas} class={[{ here }]}></canvas>
<style> canvas { display: block; width: 100%; height: 100%; object-fit: cover; object-position: top; opacity: 0; transition: opacity var(--fast); } .here { opacity: 1; }</style>

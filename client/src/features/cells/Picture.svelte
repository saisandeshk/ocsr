<script lang="ts">
  // A picture, and those that take its place: the next is shown when all of it is there, so nothing flashes and nothing
  // jumps. While one is on its way only the newest of the others waits.
  import { untrack } from "svelte";
  let {
    src,
    alt = "",
    size,
    sheet = false,
    ink = false,
    onlost,
  }: {
    src: string;
    alt?: string;
    size?: [number | undefined, number | undefined];
    /** It was made for white paper: it stands on some. */ sheet?: boolean;
    /** Its white is the page's. */ ink?: boolean;
    onlost?: () => void;
  } = $props();
  const want = $derived({ src, size, sheet, ink });
  let now = $state.raw(untrack(() => want));
  let held: HTMLImageElement | undefined; // or the browser would forget it before it is shown
  let busy = false;
  function next() {
    if (busy) return;
    const w = want;
    if (w.src === now.src) return void (now = w);
    busy = true;
    const i = new Image();
    i.src = w.src;
    void i
      .decode()
      .catch(() => {}) // what is lost says so where it is shown
      .then(() => {
        held = i;
        now = w;
        busy = false;
        next();
      });
  }
  $effect(() => {
    want;
    untrack(next);
  });
</script>

<img
  src={now.src}
  {alt}
  width={now.size?.[0]}
  height={now.size?.[1]}
  decoding="sync"
  class={{ sheet: now.sheet, ink: now.ink }}
  onerror={onlost}
/>

<style>
  img {
    display: block;
    max-width: 100%;
    height: auto;
    border-radius: var(--r-1);
  }
  .sheet {
    background: var(--paper);
  }
  .ink {
    mix-blend-mode: multiply;
  }
</style>

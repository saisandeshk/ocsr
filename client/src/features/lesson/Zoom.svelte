<script lang="ts">
  // A figure, as large as the window. The wheel zooms at the pointer, dragging moves, a click or Esc puts it back.
  let {
    src,
    alt,
    caption,
    dark,
    onclose,
  }: { src: string; alt: string; caption: string; dark: boolean; onclose: () => void } = $props();
  let el: HTMLDialogElement;
  let k = $state(1);
  let x = $state(0);
  let y = $state(0);
  let drag: { x: number; y: number; far: boolean } | null = null;
  let size = $state({ w: 0, h: 0 });
  $effect(() => {
    el.showModal();
  });
  const fit = $derived.by(() => {
    if (!size.w) return { w: 0, h: 0 };
    const s = Math.min((innerWidth - 96) / size.w, (innerHeight - 150) / size.h);
    return { w: size.w * s, h: size.h * s };
  });
  function wheel(e: WheelEvent) {
    e.preventDefault();
    const n = Math.max(1, Math.min(8, k * Math.exp(-e.deltaY * (e.deltaMode ? 0.05 : 0.0018))));
    const cx = e.clientX - innerWidth / 2;
    const cy = e.clientY - innerHeight / 2;
    x = n === 1 ? 0 : cx - ((cx - x) * n) / k;
    y = n === 1 ? 0 : cy - ((cy - y) * n) / k;
    k = n;
  }
  const step = (f: number) => {
    const n = Math.max(1, Math.min(8, k * f));
    x = n === 1 ? 0 : (x * n) / k;
    y = n === 1 ? 0 : (y * n) / k;
    k = n;
  };
</script>

<dialog
  bind:this={el}
  aria-label={alt}
  {onclose}
  onwheel={wheel}
  class={{ moved: k > 1 }}
  onpointerdown={(e) => {
    drag = { x: e.clientX, y: e.clientY, far: false };
    el.setPointerCapture(e.pointerId);
  }}
  onpointermove={(e) => {
    if (!drag) return;
    const dx = e.clientX - drag.x,
      dy = e.clientY - drag.y;
    if (Math.hypot(dx, dy) > 3) drag.far = true;
    if (drag.far && k > 1) {
      x += dx;
      y += dy;
      drag.x = e.clientX;
      drag.y = e.clientY;
    }
  }}
  onpointerup={() => {
    const click = drag && !drag.far;
    drag = null;
    if (click) el.close();
  }}
  onkeydown={(e) => {
    if (e.key === "+" || e.key === "=") step(1.3);
    else if (e.key === "-") step(1 / 1.3);
    else if (e.key === "0") {
      k = 1;
      x = y = 0;
    }
  }}
>
  <img
    {src}
    {alt}
    draggable="false"
    class={{ paper: !dark }}
    onload={(e) => {
      const i = e.currentTarget as HTMLImageElement;
      size = { w: i.naturalWidth || 900, h: i.naturalHeight || 500 };
    }}
    style:width={fit.w + "px"}
    style:height={fit.h + "px"}
    style:transform="translate({x}px, {y}px) scale({k})"
  />
  {#if caption}<p>{caption}</p>{/if}
</dialog>

<style>
  dialog {
    position: fixed;
    inset: 0;
    display: none;
    width: 100vw;
    height: 100vh;
    max-width: none;
    max-height: none;
    margin: 0;
    padding: 0;
    border: 0;
    overflow: hidden;
    background: color-mix(in srgb, var(--surface) 97%, transparent);
    cursor: zoom-out;
  }
  dialog[open] {
    display: grid;
    place-items: center;
  }
  dialog::backdrop {
    background: none;
  }
  .moved {
    cursor: grab;
  }
  .moved:active {
    cursor: grabbing;
  }
  img {
    will-change: transform;
    user-select: none;
  }
  .paper {
    box-shadow: 0 0 0 14px var(--paper);
    background: var(--paper);
    border-radius: 2px;
  }
  p {
    position: absolute;
    left: 50%;
    bottom: 22px;
    translate: -50% 0;
    max-width: min(760px, 86vw);
    padding: 6px 12px;
    border-radius: 8px;
    background: var(--surface);
    color: var(--ink-3);
    font: 400 13px/1.5 var(--sans);
    text-align: center;
    pointer-events: none;
  }
</style>

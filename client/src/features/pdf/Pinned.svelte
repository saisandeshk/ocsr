<script lang="ts">
  // A figure that is kept in view: a small window over the pages. It is moved by its head and made larger at its corner, or with
  // the arrow keys, alone and with Shift. Where it lies is kept as a share of the room, so it is in sight in any window.
  import { X } from "@lucide/svelte";
  import type { Pin } from "../../../../shared/pdf";
  import Button from "../../ui/Button.svelte";
  import Cut from "./Cut.svelte";
  import type { Reading } from "./reading.svelte";
  let { r, pin }: { r: Reading; pin: Pin } = $props();
  /** What stands around the picture: its paper's edge, the window's own, and the head. */
  const [WIDE, TALL] = [22, 48];
  const tall = $derived((pin.box[3] - pin.box[1]) / (pin.box[2] - pin.box[0]));
  /** What is being done to it now, before it is written down. */
  let now = $state.raw<Partial<Pin>>({});
  const p = $derived({ ...pin, ...now });
  const inside = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
  const most = $derived(Math.max(100, Math.min(r.w - 24 - WIDE, (r.h - 24 - TALL) / tall)));
  const w = $derived(Math.round(inside(p.w, Math.min(120, most), most)));
  const room = $derived({ x: Math.max(1, r.w - w - WIDE), y: Math.max(1, r.h - w * tall - TALL) });
  function hold(e: PointerEvent, change: (dx: number, dy: number) => Partial<Pin>) {
    if (e.button || (e.target as HTMLElement).closest("button")) return;
    e.preventDefault();
    const it = e.currentTarget as HTMLElement;
    it.setPointerCapture(e.pointerId);
    const from = [e.clientX, e.clientY];
    const move = (m: PointerEvent) => (now = change(m.clientX - from[0], m.clientY - from[1]));
    const end = () => {
      it.removeEventListener("pointermove", move);
      if (Object.keys(now).length) r.pointing.change(pin.id, now);
      now = {};
    };
    it.addEventListener("pointermove", move);
    it.addEventListener("lostpointercapture", end, { once: true });
  }
  const moved = (dx: number, dy: number): Partial<Pin> => ({
    x: inside(pin.x + dx / room.x, 0, 1),
    y: inside(pin.y + dy / room.y, 0, 1),
  });
  /** Its upper left corner stays where it is. */
  const sized = (to: number): Partial<Pin> => {
    const n = inside(to, Math.min(120, most), most);
    const [left, top] = [pin.x * room.x, pin.y * room.y];
    const [x, y] = [r.w - n - WIDE, r.h - n * tall - TALL];
    return { w: Math.round(n), x: x > 0 ? inside(left / x, 0, 1) : 1, y: y > 0 ? inside(top / y, 0, 1) : 0 };
  };
  function key(e: KeyboardEvent) {
    const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (e.key === "Escape") r.el?.focus({ preventScroll: true });
    else if (d && !e.altKey && !e.ctrlKey && !e.metaKey)
      r.pointing.change(pin.id, e.shiftKey ? sized(w + (d[0] + d[1]) * 24) : moved(d[0] * 24, d[1] * 24));
    else return;
    e.preventDefault();
    e.stopPropagation();
  }
</script>

<!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
<section
  class="sheet pinned"
  aria-label={`${pin.name}, kept in view. Arrow keys move it, with Shift they change its size.`}
  tabindex="0"
  style:left={p.x * room.x + "px"}
  style:top={p.y * room.y + "px"}
  style:width={w + WIDE + "px"}
  onkeydown={key}
>
  <!-- svelte-ignore a11y_no_static_element_interactions -->
  <header onpointerdown={(e) => hold(e, moved)}>
    <b class="cut">{pin.name}</b><span class="push"></span><span class="acts">
      {#if w > 170}<Button look="quiet" size="s" onclick={() => r.pointing.goTo({ page: pin.page, box: pin.box })}>
          Go there
        </Button>{/if}<Button look="quiet" size="s" icon={X} label="Close" onclick={() => r.pointing.unpin(pin.id)} />
    </span>
  </header>
  <div class="frame"><Cut {r} page={pin.page} box={pin.box} {w} name={pin.name} /></div>
  <!-- svelte-ignore a11y_no_static_element_interactions -->
  <span
    class="grip"
    onpointerdown={(e) => hold(e, (dx, dy) => sized(w + (Math.abs(dx) > Math.abs(dy) ? dx : dy / tall)))}
  ></span>
</section>

<style>
  .pinned {
    position: absolute;
    z-index: 4;
    border-radius: var(--r-3);
  }
  header {
    display: flex;
    align-items: center;
    height: 30px;
    padding: 0 2px 0 10px;
    cursor: grab;
    touch-action: none;
    user-select: none;
  }
  header:active {
    cursor: grabbing;
  }
  b {
    color: var(--ink-2);
    font: 500 12px/1 var(--sans);
  }
  .push {
    flex: 1;
  }
  .acts {
    display: flex;
    flex: none;
    opacity: 0;
    transition: opacity var(--fast);
  }
  .pinned:hover .acts,
  .pinned:focus-within .acts {
    opacity: 1;
  }
  .frame {
    padding: 0 4px 4px;
  }
  .grip {
    position: absolute;
    right: 0;
    bottom: 0;
    width: 16px;
    height: 16px;
    cursor: nwse-resize;
    touch-action: none;
  }
  .grip::after {
    content: "";
    position: absolute;
    right: 3px;
    bottom: 3px;
    width: 7px;
    height: 7px;
    border: solid var(--ink-4);
    border-width: 0 1.5px 1.5px 0;
    border-radius: 0 0 3px 0;
    opacity: 0;
    transition: opacity var(--fast);
  }
  .pinned:hover .grip::after {
    opacity: 1;
  }
</style>

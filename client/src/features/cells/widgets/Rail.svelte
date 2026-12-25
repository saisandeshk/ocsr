<script lang="ts">
  // A line with one handle on it, or two. It knows places from `min` to `max`, and nothing of what they mean.
  import { clean } from "./format";
  let {
    at,
    min,
    max,
    step,
    tall = false,
    off = false,
    names,
    says,
    color,
    onmove,
  }: {
    at: number[];
    min: number;
    max: number;
    /** 0: any place will do. */ step: number;
    /** From the bottom to the top. */ tall?: boolean;
    off?: boolean;
    /** What each handle is called. */ names: string[];
    says: (x: number) => string;
    /** That of the handles. */ color?: string;
    /** `done`: the hand is off it. */ onmove: (at: number[], done: boolean) => void;
  } = $props();
  let line: HTMLElement;
  let held = $state(-1);
  let grip = 0; // from the middle of the handle to where it was taken
  const span = $derived(max - min || 1);
  const part = (x: number) => Math.max(0, Math.min(1, (x - min) / span));
  const from = $derived(at.length > 1 ? part(at[0]) : 0);
  const to = $derived(part(at.at(-1)!));

  function put(i: number, x: number, done: boolean) {
    if (step) x = min + Math.round((x - min) / step) * step;
    // One handle does not pass the other.
    const [lo, hi] = [i ? at[0] : min, i || at.length < 2 ? max : at[1]];
    x = clean(Math.max(lo, Math.min(hi, x)));
    if (x !== at[i] || done) onmove(at.map((old, j) => (j === i ? x : old)), done); // prettier-ignore
  }
  /** Where the pointer is, in pixels from the beginning, and how long the line is. */
  function spot(e: PointerEvent): [number, number] {
    const r = line.getBoundingClientRect();
    return tall ? [r.bottom - e.clientY, r.height] : [e.clientX - r.left, r.width];
  }
  function down(e: PointerEvent & { currentTarget: HTMLElement }) {
    if (e.button || off) return;
    const [x, long] = spot(e);
    const far = at.map((v) => x - part(v) * long);
    let i = far.length > 1 && Math.abs(far[1]) < Math.abs(far[0]) ? 1 : 0;
    // Both at one place: the one that can go there.
    if (far.length > 1 && far[0] === far[1]) i = far[0] > 0 || at[0] <= min ? 1 : 0;
    grip = Math.abs(far[i]) < 9 ? far[i] : 0;
    held = i;
    e.currentTarget.setPointerCapture(e.pointerId);
    document.documentElement.dataset.dragging = "rail";
    (line.querySelectorAll<HTMLElement>("[role=slider]")[i] ?? line).focus({ preventScroll: true });
    e.preventDefault();
    if (!grip) put(i, min + (x / long) * span, false);
  }
  function drag(e: PointerEvent) {
    if (held < 0) return;
    const [x, long] = spot(e);
    put(held, min + ((x - grip) / long) * span, false);
  }
  function up() {
    if (held < 0) return;
    delete document.documentElement.dataset.dragging;
    held = -1;
    onmove([...at], true);
  }
  function key(e: KeyboardEvent, i: number) {
    if (off || e.altKey || e.ctrlKey || e.metaKey) return;
    const one = step || span / 100;
    const page = Math.max(one, Math.round(span / 10 / one) * one);
    const x = {
      ArrowLeft: at[i] - one,
      ArrowDown: at[i] - one,
      ArrowRight: at[i] + one,
      ArrowUp: at[i] + one,
      PageDown: at[i] - page,
      PageUp: at[i] + page,
      Home: min,
      End: max,
    }[e.key];
    if (x === undefined) return;
    e.preventDefault();
    e.stopPropagation();
    put(i, x, true);
  }
</script>

<!-- svelte-ignore a11y_no_static_element_interactions -->
<div
  class={["rail", { tall, off, held: held >= 0 }]}
  onpointerdown={down}
  onpointermove={drag}
  onpointerup={up}
  onpointercancel={up}
>
  <div class="line" bind:this={line} style:--from={from} style:--to={to} style:--handle={color}>
    <i></i>
    {#each at as x, i}<span
        role="slider"
        tabindex={off ? -1 : 0}
        aria-label={names[i]}
        aria-valuemin={min}
        aria-valuemax={max}
        aria-valuenow={x}
        aria-valuetext={says(x)}
        aria-orientation={tall ? "vertical" : "horizontal"}
        aria-disabled={off || undefined}
        style:--at={part(x)}
        onkeydown={(e) => key(e, i)}
      ></span>{/each}
  </div>
</div>

<style>
  .rail {
    /* All of one length, so that the lines of several end at one place. */
    flex: 1;
    max-width: var(--rail, 340px);
    min-width: 0;
    padding: 12px 7px;
    touch-action: pan-y;
  }
  .line {
    position: relative;
    height: 4px;
    border-radius: 2px;
    background: var(--line-2);
  }
  i {
    position: absolute;
    inset: 0 calc((1 - var(--to)) * 100%) 0 calc(var(--from) * 100%);
    border-radius: 2px;
    background: var(--path);
  }
  span {
    position: absolute;
    left: calc(var(--at) * 100%);
    top: 50%;
    width: 14px;
    height: 14px;
    margin: -7px;
    border-radius: 50%;
    background: var(--handle, var(--path));
    box-shadow: 0 0 0 2.5px var(--bg);
    outline-offset: 2.5px;
    transition: scale var(--fast);
  }
  /* It says where it stood, or stands, and does not look as if it could be moved. */
  .off {
    --path: var(--ink-4);
  }
  .rail:hover:not(.off) span,
  .held span {
    scale: 1.15;
  }
  .tall {
    flex: none;
    align-self: center;
    height: 160px;
    padding: 7px 12px;
    touch-action: none;
  }
  .tall .line {
    width: 4px;
    height: 100%;
  }
  .tall i {
    inset: calc((1 - var(--to)) * 100%) 0 calc(var(--from) * 100%);
  }
  .tall span {
    left: 50%;
    top: calc((1 - var(--at)) * 100%);
  }
</style>

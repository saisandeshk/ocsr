<script lang="ts" module>
  import type { Hit, Shown } from "./chart";
  /** What the map shows: every line, one line, or the way to a goal through these stations. */
  export type View = { kind: "system" } | { kind: "line"; path: string } | { kind: "way"; goal: string; ids: string[] };
  let drawn = false;
  let left: { shown: Shown; x: number; y: number; at: number } | null = null;
</script>

<script lang="ts">
  // The living map: a canvas that fills its box, and the hands on it. Used by the map screen and, quietly, by the front page.
  import { onMount, untrack } from "svelte";
  import type { Atlas } from "../../../../shared/types";
  import { standingOf } from "../../core/atlas.svelte";
  import { look } from "../../core/prefs.svelte";
  import { Chart, font, measure } from "./chart";
  import { line, route, system, type Scene } from "./layout";
  let {
    atlas,
    view,
    selected = "",
    here = "",
    cover = 0,
    head,
    quiet = false,
    onpick,
    onhover,
    onback,
  }: {
    atlas: Atlas;
    view: View;
    selected?: string;
    /** Where the reader is now. */ here?: string;
    /** Pixels at the right that something lies over. */ cover?: number;
    /** Pixels at the top that something lies over. */ head?: number;
    /** Only to look at and click: no zooming, no dragging. */ quiet?: boolean;
    /** Says yes when there is more to choose: then the keyboard stays where it is. */ onpick?: (h: Hit) => unknown;
    onhover?: (h: Hit) => void;
    onback?: () => void;
  } = $props();
  let box: HTMLElement;
  let canvas: HTMLCanvasElement;
  let pulse: HTMLElement;
  let dots: HTMLElement;
  let chart: Chart;
  let w = $state(0);
  let h = $state(0);
  let ready = $state(false);
  let over = $state(false);
  let held = $state(false);
  let cursor = $state("");
  let keys = $state(false);
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  const id = $props.id();

  const build = (): Scene => {
    const size = { w, h, head };
    return view.kind === "system"
      ? system(atlas, size, measure(font.system))
      : view.kind === "line"
        ? line(atlas, view.path, size, measure(font.line))
        : route(atlas, view.ids, "way:" + view.goal, size, measure(font.way));
  };
  const names = $derived(
    view.kind === "way"
      ? view.ids
      : view.kind === "line"
        ? (atlas.paths.find((p) => p.id === view.path)?.topics ?? [])
        : atlas.paths.flatMap((p) => p.topics.filter((t) => atlas.topics[t]?.paths[0] === p.id)),
  );
  /** Where the reader is, if this map has that station. */
  const home = $derived(names.includes(here) ? here : "");
  /** Reached with the keyboard, and on no station yet: the arrows begin where the reader is, or at the first one. */
  const start = $derived(cursor || selected || !keys ? "" : home || (names[0] ?? ""));
  onMount(() => {
    chart = new Chart(canvas, atlas);
    chart.still = calm.matches;
    chart.state = (t) => standingOf(t).state;
    let gone = false;
    const from = left;
    left = null;
    let x = 0;
    let y = 0;
    chart.onframe = () => {
      const p = here && chart.at(here);
      pulse.style.opacity = p && !(chart.moving && !drawn) ? "1" : "0";
      if (p) pulse.style.transform = `translate(${p.x}px, ${p.y}px) scale(${(p.r + 2) / 6})`;
      const c = chart.cam;
      dots.style.backgroundPosition = `${c.x}px ${c.y}px`;
      dots.style.backgroundSize = `${22 * c.k}px ${22 * c.k}px`;
    };
    // Names are measured, so the typeface has to be there first.
    void Promise.all([
      document.fonts.load(font.line),
      document.fonts.load("600 13px 'Inter Variable'"),
      document.fonts.load("700 9px 'JetBrains Mono Variable'"),
    ]).finally(() => {
      if (!gone) {
        chart.paint();
        ready = true;
      }
    });
    const seen = new ResizeObserver(([e]) => {
      w = Math.round(e.contentRect.width);
      h = Math.round(e.contentRect.height);
      const b = box.getBoundingClientRect();
      x = b.left;
      y = b.top;
      if (from && !chart.scene && performance.now() - from.at < 1500) chart.adopt(from.shown, from.x - x, from.y - y);
    });
    seen.observe(box);
    return () => {
      gone = true;
      if (chart.scene) left = { shown: chart.now, x, y, at: performance.now() };
      seen.disconnect();
      chart.stop();
    };
  });
  let shown = "";
  let sized = "";
  $effect(() => {
    if (!ready || w < 40 || h < 40) return;
    const now = w + "x" + h;
    const scene = build();
    untrack(() => {
      const same = shown === scene.key;
      if (sized !== now) chart.resize(w, h);
      chart.show(scene, { still: sized !== now && !!sized, intro: !drawn });
      if (!drawn) drawn = true;
      chart.cover = cover;
      if (selected) chart.reveal(selected);
      if (!same) cursor = "";
      shown = scene.key;
      sized = now;
    });
  });
  $effect(() => {
    look.dark;
    if (ready) requestAnimationFrame(() => chart.paint());
  });
  $effect(() => {
    for (const t of names) standingOf(t);
    if (ready) {
      chart.here = here;
      chart.draw();
    }
  });
  $effect(() => {
    if (!ready) return;
    chart.selected = selected;
    chart.cursor = cursor;
    chart.start = start;
    chart.cover = cover;
    if (selected) chart.reveal(selected);
    chart.draw();
  });

  export const fit = () => chart.fit();
  export const zoom = (by: number) => {
    if (!chart.zoom(by) && by < 1) onback?.();
  };
  export const focus = () => box.focus({ preventScroll: true });

  /* the pointer */
  let drag: { x: number; y: number; at: number; vx: number; vy: number; moved: boolean } | null = null;
  let dragged = false;
  const where = (e: MouseEvent): [number, number] => {
    const r = box.getBoundingClientRect();
    return [e.clientX - r.left, e.clientY - r.top];
  };
  function point(hit: Hit | null) {
    const n = hit ?? {};
    if (n.topic === chart.hover.topic && n.path === chart.hover.path) return;
    chart.hover = n;
    over = !!(n.topic || n.path);
    onhover?.(n);
    chart.draw();
  }
  function move(e: PointerEvent) {
    if (!ready) return;
    const [x, y] = where(e);
    if (!drag) return point(chart.hit(x, y));
    const dx = x - drag.x;
    const dy = y - drag.y;
    if (!drag.moved && Math.hypot(dx, dy) < 4) return;
    if (!drag.moved) {
      drag.moved = held = dragged = true;
      box.setPointerCapture(e.pointerId);
      point(null);
    }
    const dt = Math.max(1, e.timeStamp - drag.at);
    drag = {
      x,
      y,
      at: e.timeStamp,
      vx: drag.vx * 0.6 + (dx / dt) * 0.4,
      vy: drag.vy * 0.6 + (dy / dt) * 0.4,
      moved: true,
    };
    chart.pan(dx, dy, true);
  }
  function up(e: PointerEvent) {
    const d = drag;
    drag = null;
    held = false;
    if (d?.moved) {
      if (e.timeStamp - d.at < 60) chart.release(d.vx, d.vy);
      else chart.release(0, 0);
    }
  }
  // The browser reports a click at the end of a drag as well.
  function click(e: MouseEvent) {
    if (!ready || dragged || e.detail > 1) return;
    const hit = chart.hit(...where(e));
    cursor = "";
    onpick?.(hit ?? {});
  }

  /* wheel and trackpad: a mouse wheel zooms, two fingers move, a pinch zooms. Past the end of the zoom lies the next view. */
  let fingers = 0;
  let push = 0;
  let pushed = 0;
  function wheel(e: WheelEvent) {
    e.preventDefault();
    if (!ready) return;
    const t = e.timeStamp;
    const step = !e.deltaX && Math.abs((e as any).wheelDeltaY ?? 0) % 120 === 0 && Math.abs(e.deltaY) >= 40;
    if (!step && !e.ctrlKey) fingers = t;
    if (!e.ctrlKey && (!step || t - fingers < 250)) return chart.pan(-e.deltaX, -e.deltaY);
    const [x, y] = where(e);
    const d = e.deltaMode ? e.deltaY * 32 : e.deltaY;
    const by = Math.exp(-clamp(d, 140) * (e.ctrlKey && !step ? 0.012 : 0.0022));
    if (chart.zoom(by, x, y)) {
      push = 0;
      return;
    }
    if (t - pushed > 500) push = 0;
    pushed = t;
    push += d;
    if (Math.abs(push) < 180 || chart.moving) return;
    push = 0;
    if (d > 0) return onback?.();
    const hit = view.kind === "system" ? chart.hit(x, y, 60) : null;
    if (hit) onpick?.({ path: hit.path ?? atlas.topics[hit.topic!].paths[0] });
  }
  const clamp = (v: number, m: number) => Math.max(-m, Math.min(m, v));

  function key(e: KeyboardEvent) {
    if (e.ctrlKey || e.metaKey || e.altKey || !ready) return;
    const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (d) {
      const from = cursor || selected || start || home;
      const to = from ? chart.toward(from, d[0], d[1]) : names[0];
      if (to) {
        cursor = to;
        chart.reveal(to);
      }
    } else if (e.key === "Enter" && (cursor || start)) {
      const t = cursor || start;
      if (onpick?.({ topic: t }) !== true) cursor = "";
    } else if (e.key === "Escape") {
      if (cursor) cursor = "";
      else onback?.();
    } else if ((e.key === "+" || e.key === "=") && !quiet) zoom(1.3);
    else if (e.key === "-" && !quiet) zoom(1 / 1.3);
    else if (e.key === "0" && !quiet) fit();
    else return;
    e.preventDefault();
    e.stopPropagation();
  }
  $effect(() => {
    if (quiet) return;
    box.addEventListener("wheel", wheel, { passive: false });
    return () => box.removeEventListener("wheel", wheel);
  });
</script>

<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
<div
  bind:this={box}
  class={["lines", { over, held, quiet }]}
  role="listbox"
  aria-label="Map"
  aria-activedescendant={cursor || selected || start ? `${id}-${cursor || selected || start}` : undefined}
  tabindex="0"
  onkeydown={key}
  onfocus={() => (keys = box.matches(":focus-visible"))}
  onblur={() => {
    cursor = "";
    keys = false;
  }}
  onpointermove={move}
  onpointerleave={() => ready && !drag && point(null)}
  onclick={click}
  onpointerdown={(e) => {
    dragged = keys = false;
    if (!quiet && e.button === 0) {
      const [x, y] = where(e);
      drag = { x, y, at: e.timeStamp, vx: 0, vy: 0, moved: false };
    }
  }}
  onpointerup={up}
  onlostpointercapture={() => {
    drag = null;
    held = false;
  }}
>
  <b bind:this={dots}></b><canvas bind:this={canvas} aria-hidden="true"></canvas><i
    bind:this={pulse}
    data-path={here ? (view.kind === "line" ? view.path : atlas.topics[here]?.paths[0]) : undefined}
  ></i>
  <ul class="sr" role="none">
    {#each names as t (t)}<li id="{id}-{t}" role="option" aria-selected={t === selected}>
        {atlas.topics[t].title}, {standingOf(t).why.toLowerCase()}
      </li>{/each}
  </ul>
</div>

<style>
  .lines {
    position: relative;
    width: 100%;
    height: 100%;
    overflow: hidden;
    outline: none;
    touch-action: none;
    user-select: none;
  }
  .over {
    cursor: pointer;
  }
  .held {
    cursor: grabbing;
  }
  b {
    position: absolute;
    inset: 0;
    background: radial-gradient(circle at 11px 11px, var(--dot) 1px, transparent 1.2px) 0 0 / 22px 22px;
  }
  .quiet b {
    mask-image: linear-gradient(90deg, transparent, #000 160px);
  }
  canvas {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
  }
  i {
    position: absolute;
    left: -6px;
    top: -6px;
    width: 12px;
    height: 12px;
    opacity: 0;
    pointer-events: none;
  }
  i::after {
    content: "";
    position: absolute;
    inset: 0;
    border-radius: 50%;
    border: 1.5px solid var(--path);
    animation: here 2.6s var(--ease) infinite;
  }
  @keyframes here {
    from {
      transform: scale(1);
      opacity: 0.9;
    }
    70%,
    to {
      transform: scale(3.4);
      opacity: 0;
    }
  }
</style>

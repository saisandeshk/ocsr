<script lang="ts">
  // The length of a video, drawn as a line: chapters are its stations, and the color reaches to where you are.
  import type { Chapter } from "../../../../shared/web";
  import { clock, lineAt } from "./lines";
  let {
    at,
    length,
    chapters,
    onseek,
  }: { at: number; length: number; chapters: Chapter[]; onseek: (at: number) => void } = $props();
  let el: HTMLElement;
  let held = $state<number | null>(null);
  let over = $state<number | null>(null);
  let width = $state(0);
  const now = $derived(held ?? at);
  const part = (s: number) => Math.max(0, Math.min(100, (s / (length || 1)) * 100)) + "%";
  const name = (s: number) => chapters[lineAt(chapters, s)]?.title ?? "";
  const hint = $derived(held ?? over);
  const tight = $derived(width / (chapters.length || 1) < 15);
  // A pointer near a station means the station.
  const time = (e: PointerEvent) => {
    const r = el.getBoundingClientRect();
    const t = Math.max(0, Math.min(length, ((e.clientX - r.left) / r.width) * length));
    const near = chapters.find((c) => (Math.abs(c.at - t) / length) * r.width < 5);
    return near ? near.at : t;
  };
  function down(e: PointerEvent) {
    if (e.button || !length) return;
    el.setPointerCapture(e.pointerId);
    document.documentElement.dataset.dragging = "track";
    held = time(e);
  }
  function up(e: PointerEvent, go = true) {
    delete document.documentElement.dataset.dragging;
    if (held === null) return;
    const t = held;
    held = null;
    if (go) onseek(t);
    if (e.pointerType !== "mouse") over = null;
  }
  function key(e: KeyboardEvent) {
    const to = {
      ArrowLeft: at - 5,
      ArrowDown: at - 5,
      ArrowRight: at + 5,
      ArrowUp: at + 5,
      PageDown: at - 60,
      PageUp: at + 60,
      Home: 0,
      End: length - 1,
    }[e.key];
    if (to === undefined || e.altKey || e.ctrlKey || e.metaKey) return;
    e.preventDefault();
    e.stopPropagation();
    onseek(Math.max(0, Math.min(length - 1, to)));
  }
</script>

<div class="room">
  <div
    bind:this={el}
    bind:clientWidth={width}
    class={["track", { held: held !== null }]}
    role="slider"
    tabindex="0"
    aria-label="Place in the video"
    aria-valuemin={0}
    aria-valuemax={Math.round(length)}
    aria-valuenow={Math.round(now)}
    aria-valuetext={`${clock(now)} of ${clock(length)}${name(now) ? ", " + name(now) : ""}`}
    onpointerdown={down}
    onpointermove={(e) => {
      over = time(e);
      if (held !== null) held = over;
    }}
    onpointerup={up}
    onpointercancel={(e) => up(e, false)}
    onpointerleave={() => (over = null)}
    onkeydown={key}
  >
    <i class="line"></i><i class="gone" style:width={part(now)}></i>
    {#each chapters as c (c.at)}<i class={["stop", { gone: c.at <= now, tight }]} style:left={part(c.at)}></i>{/each}
    {#if length}<i class="here" style:left={part(now)}></i>{/if}
    {#if hint !== null && length}<span
        class="hint"
        style:left={`clamp(0px, ${part(hint)}, 100%)`}
        style:translate={`-${part(hint)} 0`}
      >
        <b class="num">{clock(hint)}</b>{#if name(hint)}<span class="cut">{name(hint)}</span>{/if}
      </span>{/if}
  </div>
</div>

<style>
  .room {
    flex: none;
    padding: 0 14px;
  }
  .track {
    position: relative;
    height: 26px;
    touch-action: none;
    outline-offset: 0;
    border-radius: var(--r-1);
  }
  i {
    position: absolute;
    top: 50%;
    pointer-events: none;
  }
  .line,
  .track > .gone {
    left: 0;
    height: 3px;
    margin-top: -1.5px;
    border-radius: 2px;
  }
  .line {
    right: 0;
    background: var(--line-2);
  }
  .track > .gone {
    background: var(--path);
  }
  .stop {
    width: 9px;
    height: 9px;
    margin: -4.5px;
    border: 2px solid var(--line-3);
    border-radius: 50%;
    background: var(--surface);
  }
  .track > .stop.gone {
    width: 9px;
    height: 9px;
    margin: -4.5px;
    border-radius: 50%;
    border-color: var(--path);
    background: var(--surface);
  }
  .track > .stop.tight {
    width: 5px;
    height: 5px;
    margin: -2.5px;
    border-width: 1.5px;
  }
  .here {
    width: 13px;
    height: 13px;
    margin: -6.5px;
    border-radius: 50%;
    background: var(--path);
    box-shadow: 0 0 0 2.5px var(--surface);
    transition: scale var(--fast);
  }
  .track:hover .here,
  .held .here {
    scale: 1.15;
  }
  .hint {
    position: absolute;
    bottom: 24px;
    z-index: 2;
    display: flex;
    align-items: center;
    gap: 8px;
    max-width: min(320px, 100%);
    padding: 5px 8px;
    border-radius: var(--r-2);
    background: var(--solid);
    color: var(--on-solid);
    font: 500 11.5px/1.3 var(--sans);
    pointer-events: none;
    white-space: nowrap;
  }
  .hint .num {
    color: inherit;
    font-weight: 600;
  }
</style>

<script lang="ts">
  // The whole run at a glance: the calls as nested spans, and under them every moment at the height of its line, so that a
  // loop looks like a saw and a recursion like a staircase. With a value picked, its life takes the place of the lines.
  import { X } from "@lucide/svelte";
  import { desk } from "../../core/desk.svelte";
  import { look } from "../../core/prefs.svelte";
  import { machine } from "./machine.svelte";

  const PAD = 10;
  const ROW = 12;
  const MOST = 3 * ROW;
  let base = $state<HTMLCanvasElement>();
  let over = $state<HTMLCanvasElement>();
  let w = $state(800);
  let h = $state(64);
  let hover = $state<number | null>(null);
  /** The stretch of moments that is shown: all of them, or fewer after zooming in. */
  let view = $state.raw<[number, number] | null>(null);
  const n = $derived(machine.count);
  const from = $derived(view?.[0] ?? 0);
  const to = $derived(view?.[1] ?? Math.max(1, n - 1));
  const x = (i: number) => PAD + ((i - from) / (to - from)) * (w - 2 * PAD);
  const moment = (px: number) =>
    Math.max(0, Math.min(n - 1, Math.round(from + ((px - PAD) / (w - 2 * PAD)) * (to - from))));

  /** For each stop how high its line stands among the lines that ran, and how deep the calls go. */
  const facts = $derived.by(() => {
    void machine.version;
    const t = machine.timeline;
    if (!t || !n) return null;
    const stops = t.stops;
    const keys = new Int32Array(n);
    const files = new Map<string, number>();
    for (let i = 0; i < n; i++) {
      const p = t.path(stops[i]);
      if (!files.has(p)) files.set(p, files.size);
      keys[i] = files.get(p)! * 1e6 + t.line(stops[i]);
    }
    const ranks = new Map([...new Set(keys)].sort((a, b) => a - b).map((k, i) => [k, i]));
    const rank = new Uint16Array(n);
    for (let i = 0; i < n; i++) rank[i] = ranks.get(keys[i])!;
    let deep = 0;
    for (const c of t.calls) deep = Math.max(deep, c.depth);
    return { rank, lines: ranks.size, deep, stops };
  });
  const row = $derived(facts ? Math.max(2, Math.min(ROW, MOST / (facts.deep + 1))) : ROW);
  const calls = $derived(facts ? Math.min(MOST, row * (facts.deep + 1)) + 5 : 0);

  const history = $derived.by(() => {
    void machine.version;
    const f = machine.focus;
    const t = machine.timeline;
    return f && t && facts ? t.writes(f.place).map((c) => ({ ...c, at: Math.min(n - 1, t.stopAt(c.step) + 1) })) : null;
  });
  const range = $derived.by(() => {
    const all = history?.map((c) => c.num).filter((v): v is number => v !== undefined && Number.isFinite(v)) ?? [];
    return history && all.length === history.length && all.length ? [Math.min(...all), Math.max(...all)] : null;
  });

  /** The first moment of a call. Nothing for one of which none was recorded, such as the loading of a file by its test. */
  function start(c: { start: number; end: number }) {
    const { stops } = facts!;
    const i = machine.timeline!.stopAt(c.start);
    const first = i + (stops[i] < c.start ? 1 : 0);
    return stops[first] <= c.end ? first : undefined;
  }
  const css = (name: string) =>
    getComputedStyle(over ?? document.documentElement)
      .getPropertyValue(name)
      .trim();
  function open(c: HTMLCanvasElement) {
    const d = devicePixelRatio || 1;
    if (c.width !== Math.round(w * d) || c.height !== Math.round(h * d)) {
      c.width = Math.round(w * d);
      c.height = Math.round(h * d);
    }
    const g = c.getContext("2d")!;
    g.setTransform(d, 0, 0, d, 0, 0);
    g.clearRect(0, 0, w, h);
    return g;
  }

  // The run itself changes rarely; what moves with the moment is drawn on a second sheet above it.
  $effect(() => {
    void look.dark;
    void desk.ws?.path;
    if (!base || !facts || w < 40) return;
    const g = open(base);
    const t = machine.timeline!;
    const path = css("--path");
    const ink = css("--ink-2");
    const faint = css("--ink-4");
    const right = w - PAD;
    const ends = new Float64Array(facts.deep + 1).fill(-1);
    g.font = '500 9.5px "JetBrains Mono Variable", monospace';
    g.textBaseline = "middle";
    for (const c of t.calls) {
      const first = start(c);
      if (first === undefined) continue;
      const a = Math.max(PAD, x(first));
      const b = Math.min(right, x(t.stopAt(c.end) + 1));
      if (b < PAD || a > right) continue;
      const y = 4 + c.depth * row;
      const wide = b - a;
      if (y + 1 > calls || (wide < 0.7 && a < ends[c.depth] + 0.5)) continue;
      ends[c.depth] = b;
      g.globalAlpha = c.depth % 2 ? 0.2 : 0.3;
      g.fillStyle = path;
      g.beginPath();
      g.roundRect(a, y, Math.max(0.8, wide - (wide > 4 ? 1 : 0)), row - 1.5, Math.min(2.5, row / 3));
      g.fill();
      if (row >= 9 && wide > 22) {
        const name = c.name.split("::").pop()!;
        const room = Math.floor((wide - 8) / 5.75);
        if (room > 1) {
          g.globalAlpha = 0.95;
          g.fillStyle = ink;
          g.fillText(name.length > room ? name.slice(0, room - 1) + "…" : name, a + 4, y + row / 2 - 0.2);
        }
      }
    }
    g.globalAlpha = 1;
    const bottom = h - 6;
    if (!history) {
      const top = calls + 5;
      const high = Math.max(1, bottom - top);
      const step = Math.max(1, (to - from) / (w * 3));
      const dot = Math.max(1.2, Math.min(3, (w / (to - from)) * 0.7));
      const seen = new Set<number>();
      g.fillStyle = css("--ink-3");
      for (let i = Math.max(0, Math.floor(from)); i <= Math.min(n - 1, Math.ceil(to)); i += step) {
        const k = Math.floor(i);
        const px = x(k);
        const y = top + (facts.lines > 1 ? facts.rank[k] / (facts.lines - 1) : 0.5) * high;
        const key = Math.round(px) * 4096 + Math.round(y);
        if (seen.has(key)) continue;
        seen.add(key);
        g.fillRect(px - dot / 2, y - 1, dot, 2);
      }
      g.globalAlpha = 1;
    }
    // What it printed, and where something went wrong.
    for (const o of t.printed) {
      const px = x(t.stopAt(o.by));
      if (px < PAD - 1 || px > right + 1) continue;
      g.fillStyle = o.error ? css("--bad") : ink;
      g.globalAlpha = 0.55;
      g.fillRect(px - 0.6, h - 3.5, 1.2, 3.5);
    }
    g.globalAlpha = 1;
    for (const e of t.events) {
      if (e.kind === "end") continue;
      const px = x(t.stopAt(e.step));
      g.fillStyle = e.kind === "crash" ? css("--bad") : e.kind === "error" ? css("--warn") : faint;
      g.fillRect(px - 0.75, e.kind === "crash" ? 0 : h - 12, 1.5, h);
    }
  });
  $effect(() => {
    void look.dark;
    void desk.ws?.path;
    if (!over || !facts || w < 40) return;
    const g = open(over);
    const t = machine.timeline!;
    const path = css("--path");
    const px = x(machine.at);
    const right = w - PAD;
    g.save();
    g.beginPath();
    g.rect(PAD - 4, 0, w - 2 * PAD + 8, h);
    g.clip();
    for (const f of machine.now?.frames ?? []) {
      const c = t.calls[f.call];
      const first = start(c);
      if (first === undefined) continue;
      const a = Math.max(PAD, x(first));
      const b = Math.min(right, x(t.stopAt(c.end) + 1));
      const y = 4 + c.depth * row;
      if (y + 1 > calls || b < PAD || a > right) continue;
      g.globalAlpha = 0.95;
      g.fillStyle = path;
      g.fillRect(a, y + row - 2.3, Math.max(1.5, b - a - 1), 1.3);
    }
    if (history) {
      const top = calls + 7;
      const bottom = h - 8;
      const y = (v: number) =>
        range![1] === range![0]
          ? (top + bottom) / 2
          : bottom - ((v - range![0]) / (range![1] - range![0])) * (bottom - top);
      g.globalAlpha = 1;
      g.strokeStyle = g.fillStyle = path;
      g.lineWidth = 1.4;
      g.font = '500 10px "JetBrains Mono Variable", monospace';
      g.textBaseline = "middle";
      if (range) {
        g.beginPath();
        history.forEach((c, i) => {
          const a = x(c.at);
          const b = i + 1 < history.length ? x(history[i + 1].at) : right;
          if (i) g.lineTo(a, y(c.num!));
          else g.moveTo(a, y(c.num!));
          g.lineTo(b, y(c.num!));
        });
        g.stroke();
        if (history.length < 200)
          for (const c of history) {
            g.beginPath();
            g.arc(x(c.at), y(c.num!), 2, 0, 7);
            g.fill();
          }
      } else
        history.forEach((c, i) => {
          const a = Math.max(PAD, x(c.at));
          const b = i + 1 < history.length ? x(history[i + 1].at) : right;
          if (b < PAD || a > right) return;
          g.globalAlpha = i % 2 ? 0.14 : 0.24;
          g.fillRect(a, top, Math.max(1, b - a - 1), bottom - top);
          const room = Math.floor((b - a - 8) / 6.1);
          if (room > 1) {
            g.globalAlpha = 1;
            g.fillStyle = css("--ink");
            g.fillText(c.text.length > room ? c.text.slice(0, room - 1) + "…" : c.text, a + 4, (top + bottom) / 2);
            g.fillStyle = path;
          }
        });
    } else {
      g.globalAlpha = 1;
      g.fillStyle = path;
      const top = calls + 5;
      const y =
        top +
        (facts.lines > 1 ? facts.rank[Math.min(machine.at, facts.rank.length - 1)] / (facts.lines - 1) : 0.5) *
          Math.max(1, h - 6 - top);
      g.beginPath();
      g.arc(px, y, 3.6, 0, 7);
      g.fill();
    }
    g.globalAlpha = 1;
    g.fillStyle = path;
    g.fillRect(px - 0.75, 0, 1.5, h);
    g.beginPath();
    g.moveTo(px - 4.5, 0);
    g.lineTo(px + 4.5, 0);
    g.lineTo(px, 5.5);
    g.fill();
    if (hover !== null && hover !== machine.at) {
      g.globalAlpha = 0.45;
      g.fillStyle = css("--ink");
      g.fillRect(x(hover) - 0.5, 0, 1, h);
    }
    g.restore();
  });

  // Zoomed in, the stretch follows the moment.
  $effect(() => {
    const i = machine.at;
    if (!view) return;
    const [a, b] = view;
    const room = (b - a) * 0.08;
    if (i < a + room && a > 0) view = [Math.max(0, i - room), Math.max(0, i - room) + b - a];
    else if (i > b - room && b < n - 1) view = [Math.min(n - 1, i + room) - (b - a), Math.min(n - 1, i + room)];
  });
  $effect(() => {
    void machine.timeline;
    view = null;
  });
  function wheel(e: WheelEvent) {
    e.preventDefault();
    const r = over!.getBoundingClientRect();
    const i = from + ((e.clientX - r.left - PAD) / (w - 2 * PAD)) * (to - from);
    const side = Math.abs(e.deltaX) > Math.abs(e.deltaY) || e.shiftKey;
    if (side) {
      const d = ((e.deltaX || e.deltaY) / w) * (to - from);
      const a = Math.max(0, Math.min(n - 1 - (to - from), from + d));
      view = [a, a + to - from];
      return;
    }
    const k = Math.exp(e.deltaY / 260);
    const size = Math.max(Math.min(12, n - 1), (to - from) * k);
    if (size >= n - 1) return void (view = null);
    const a = Math.max(0, Math.min(n - 1 - size, i - (i - from) * (size / (to - from))));
    view = [a, a + size];
  }
  $effect(() => {
    const c = over;
    if (!c) return;
    c.addEventListener("wheel", wheel, { passive: false });
    return () => c.removeEventListener("wheel", wheel);
  });
  const px = (e: PointerEvent) => moment(e.clientX - over!.getBoundingClientRect().left);
  const about = $derived.by(() => {
    const t = machine.timeline;
    if (hover === null || !t || !n) return null;
    const s = t.stops[Math.min(hover, n - 1)];
    const line = t.line(s);
    return { line, name: t.call(s).name, code: (t.sources[t.path(s)] ?? "").split("\n")[line - 1]?.trim() ?? "" };
  });
</script>

<div class="track" bind:clientWidth={w} bind:clientHeight={h}>
  <canvas bind:this={base} aria-hidden="true"></canvas>
  <!-- The panel around it takes the arrow keys. -->
  <canvas
    bind:this={over}
    role="slider"
    tabindex="0"
    aria-label="The moments of the run"
    aria-valuemin={1}
    aria-valuemax={n}
    aria-valuenow={machine.at + 1}
    aria-valuetext={machine.now
      ? `Moment ${machine.at + 1} of ${n}, line ${machine.now.line} in ${machine.now.frames[0]?.name}`
      : ""}
    onpointerdown={(e) => {
      if (e.button) return;
      machine.pause();
      over!.setPointerCapture(e.pointerId);
      machine.go(px(e));
    }}
    onpointermove={(e) => {
      hover = px(e);
      if (over!.hasPointerCapture(e.pointerId)) machine.go(hover);
    }}
    onpointerleave={() => (hover = null)}
    ondblclick={() => (view = null)}
  ></canvas>
  {#if machine.focus && history}<div class="focus">
      <b class="cut">{machine.focus.name}</b><span>
        {history.length === 1 ? "set once" : `${history.length} values`}{#if range && range[0] !== range[1]}, {range[0]} to
          {range[1]}{/if}
      </span><button aria-label="Show the lines again" onclick={() => (machine.focus = null)}><X size={11} /></button>
    </div>{/if}
  {#if about && !(machine.at === hover)}<div
      class="about"
      style:transform="translateX({Math.max(4, Math.min(w - 10, x(hover!)))}px) translateX(-{Math.round(
        (x(hover!) / w) * 100,
      )}%)"
    >
      <b>{about.line}</b>
      {about.code || about.name}
    </div>{/if}
</div>

<style>
  .track {
    position: relative;
    height: 66px;
    background: var(--bg);
  }
  canvas {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    touch-action: none;
  }
  canvas[role] {
    cursor: ew-resize;
    outline-offset: -2px;
  }
  .about {
    position: absolute;
    z-index: 3;
    left: 0;
    bottom: 100%;
    max-width: 70%;
    margin-bottom: 3px;
    padding: 5px 8px;
    overflow: hidden;
    border-radius: var(--r-2);
    background: var(--raised);
    box-shadow: var(--shadow);
    color: var(--ink);
    font: 400 12px/1.3 var(--mono);
    text-overflow: ellipsis;
    white-space: pre;
    pointer-events: none;
  }
  .about b {
    margin-right: 5px;
    color: var(--ink-4);
    font-weight: 400;
  }
  .focus {
    position: absolute;
    right: 8px;
    bottom: 5px;
    display: flex;
    align-items: center;
    gap: 7px;
    max-width: 60%;
    height: 20px;
    padding: 0 3px 0 8px;
    border-radius: 5px;
    background: color-mix(in srgb, var(--raised) 88%, transparent);
    color: var(--ink-3);
    font: 400 11px/1 var(--mono);
  }
  .focus b {
    color: var(--path);
    font-weight: 650;
  }
  .focus button {
    display: grid;
    place-items: center;
    width: 16px;
    height: 16px;
    border-radius: 4px;
    color: var(--ink-3);
  }
  .focus button:hover {
    background: var(--press);
    color: var(--ink);
  }
</style>

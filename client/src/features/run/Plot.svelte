<script lang="ts">
  // One picture of what a program prints: its numbers over its steps. An earlier run lies gray behind it. The pointer reads the
  // values off, in the line above the picture, so that nothing ever covers the curve.
  import type { Chart, Curve } from "../../../../shared/curves";
  import { num, scale, smooth, ticks } from "./plot";
  let {
    chart,
    behind = [],
    label = "",
    high = 148,
  }: { chart: Chart; behind?: Curve[]; /** What `behind` is. */ label?: string; high?: number } = $props();
  const [L, R, T, B] = [40, 8, 6, 17];
  const H = $derived(high);
  let wide = $state(0);
  let log = $state(false);
  let at = $state<number | null>(null);
  const id = $props.id();
  const old = $derived(chart.lines.map((l) => behind.find((b) => b.name === l.name)));
  const all = $derived([...chart.lines, ...old.filter((o) => !!o)]);
  const able = $derived(all.every((l) => l.points.every((p) => p[1] > 0)));
  const xs = $derived.by(() => {
    const x = all.flatMap((l) => (l.points.length ? [l.points[0][0], l.points.at(-1)![0]] : []));
    return scale([Math.min(...x), Math.max(...x)], [L, Math.max(L + 1, wide - R)]);
  });
  const ys = $derived.by(() => {
    const v = all.flatMap((l) => l.points.map((p) => p[1])).sort((a, b) => a - b);
    let [lo, hi] = [v[0], v.at(-1)!];
    // A wild value at the start must not press all the others flat.
    const most = v[Math.floor(0.95 * (v.length - 1))];
    if (!(log && able) && v.length > 20 && hi - lo > 4 * (most - lo) && most > lo) hi = most + (most - lo) * 0.6;
    const room = (hi - lo || Math.abs(hi) || 1) * 0.05;
    return log && able ? scale([lo, hi], [H - B, T], true) : scale([lo - room, hi + room], [H - B, T]);
  });
  const draw = (l: Curve, points = l.points) =>
    points.map(([x, y], i) => `${i ? "L" : "M"}${xs(x).toFixed(1)} ${ys(y).toFixed(1)}`).join("");
  /** The point of a line that is nearest to the pointer. */
  const near = (l: Curve | undefined, x: number) => {
    if (!l?.points.length) return null;
    let [a, b] = [0, l.points.length - 1];
    while (b - a > 1) {
      const m = (a + b) >> 1;
      if (l.points[m][0] < x) a = m;
      else b = m;
    }
    return x - l.points[a][0] < l.points[b][0] - x ? l.points[a] : l.points[b];
  };
  const read = (l: Curve | undefined) => (at === null ? l?.points.at(-1) : near(l, at)) ?? null;
  const step = $derived(at === null ? null : (read(chart.lines[0])?.[0] ?? null));
  const move = (e: PointerEvent & { currentTarget: Element }) =>
    (at = xs.back(e.clientX - e.currentTarget.getBoundingClientRect().left));
</script>

<figure>
  <figcaption>
    {#each chart.lines as l, i (l.name)}<span class="one">
        <i class="key" style:background="var(--c-{i + 1})"></i>{l.name}<b class="num">
          {l.lost !== undefined && at === null ? "nan" : num(read(l)?.[1], l.unit)}
        </b>{#if l.lost !== undefined && at === null}<span class="lost">from {chart.x || "line"} {num(l.lost)}</span>
        {/if}
      </span>{/each}{#if old[0] && label}<span class="one old">
        <i class="key"></i>{label}<b class="num">{num(read(old[0])?.[1], old[0].unit)}</b>
      </span>{/if}
    <span class="end num">
      {#if step !== null}{chart.x || "line"} {num(step)}{:else if able}<button
          aria-pressed={log}
          onclick={() => (log = !log)}
        >
          log
        </button>{/if}
    </span>
  </figcaption>
  <div style:height="{H}px" bind:clientWidth={wide}>
    {#if wide}<svg
        width={wide}
        height={H}
        role="img"
        aria-label={chart.lines.map((l) => `${l.name}, now ${num(l.points.at(-1)?.[1], l.unit)}`).join("; ")}
        onpointermove={move}
        onpointerleave={() => (at = null)}
      >
        <clipPath id="{id}-in">
          <rect x={L} y={T - 3} width={Math.max(0, wide - L - R + 4)} height={H - B - T + 6} />
        </clipPath>
        {#each ticks(ys, 3) as t (t)}<line class="grid" x1={L} x2={wide - R} y1={ys(t)} y2={ys(t)} /><text
            x={L - 7}
            y={ys(t) + 3.5}
            text-anchor="end"
          >
            {num(t)}
          </text>{/each}
        {#each ticks(xs, wide > 300 ? 4 : 2) as t (t)}<text
            x={xs(t)}
            y={H - 3}
            text-anchor={xs(t) > wide - 24 ? "end" : xs(t) < L + 8 ? "start" : "middle"}
          >
            {num(t)}
          </text>{/each}
        <g clip-path="url(#{id}-in)">
          {#each old as o}{#if o}<path class="was" d={draw(o, smooth(o.points) ?? o.points)} />{/if}{/each}
          {#each chart.lines as l, i (l.name)}{const soft = $derived(smooth(l.points))}{#if soft}<path
                class="raw"
                style:stroke="var(--c-{i + 1})"
                d={draw(l)}
              />{/if}<path class="now" style:stroke="var(--c-{i + 1})" d={draw(l, soft ?? l.points)} />{/each}
        </g>
        {#if step !== null}<line
            class="hair"
            x1={xs(step)}
            x2={xs(step)}
            y1={T}
            y2={H - B}
          />{#each chart.lines as l, i}{const p = $derived(read(l))}{#if p}<circle
                cx={xs(p[0])}
                cy={ys(p[1])}
                r="4"
                fill="var(--c-{i + 1})"
              />{/if}{/each}{/if}
      </svg>{/if}
  </div>
</figure>

<style>
  figure {
    margin: 0;
  }
  figcaption {
    display: flex;
    align-items: baseline;
    flex-wrap: wrap;
    gap: 2px 14px;
    min-height: 20px;
    color: var(--ink-3);
    font: 400 12px/18px var(--sans);
  }
  .one {
    display: inline-flex;
    align-items: baseline;
    gap: 6px;
    white-space: nowrap;
  }
  .key {
    align-self: center;
    width: 12px;
    height: 2px;
    border-radius: 1px;
    background: var(--ink-4);
  }
  b {
    color: var(--ink);
    font: 500 12px/18px var(--mono);
  }
  .old b {
    color: var(--ink-3);
  }
  .lost {
    color: var(--bad);
  }
  .end {
    margin-left: auto;
    color: var(--ink-4);
    font-size: 11px;
  }
  button {
    margin: 0 -5px;
    padding: 0 5px;
    border-radius: var(--r-1);
    color: var(--ink-4);
    font: 400 11px/18px var(--mono);
  }
  button:hover {
    background: var(--hover);
    color: var(--ink-2);
  }
  button[aria-pressed="true"] {
    background: var(--press);
    color: var(--ink);
  }
  svg {
    display: block;
    cursor: crosshair;
  }
  text {
    fill: var(--ink-4);
    font: 400 10.5px/1 var(--mono);
  }
  .grid {
    stroke: var(--line);
  }
  .hair {
    stroke: var(--line-3);
  }
  path {
    fill: none;
    stroke-linejoin: round;
    stroke-linecap: round;
  }
  .now {
    stroke-width: 2;
  }
  .raw {
    stroke-width: 1;
    opacity: 0.38;
  }
  .was {
    stroke: var(--ink-4);
    stroke-width: 1.5;
    opacity: 0.75;
  }
  circle {
    stroke: var(--bg);
    stroke-width: 2;
  }
</style>

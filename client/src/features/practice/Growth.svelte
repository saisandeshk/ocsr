<script lang="ts">
  // How the time of an answer grows with its input: in words, and as the two curves that were measured. The pointer reads the values
  // off, in the line above them.
  import type { Growth } from "../../../../shared/practice";
  import { ide } from "../../ide/ide.svelte";
  import { scale, ticks } from "../run/plot";
  let { g }: { /** null: it is being measured. */ g: Growth | null } = $props();
  const [L, R, T, B, H] = [40, 10, 8, 18, 132];
  let wide = $state(0);
  let at = $state<number | null>(null);
  const points = $derived(g?.points ?? []);
  const xs = $derived(scale([points[0]?.[0] ?? 0, points.at(-1)?.[0] ?? 1], [L, Math.max(L + 1, wide - R)]));
  const ys = $derived(scale([0, Math.max(...points.flatMap((p) => [p[1], p[2]])) * 1.04], [H - B, T]));
  const short = new Intl.NumberFormat("en", { notation: "compact", maximumSignificantDigits: 3 });
  const value = (v: number) =>
    g!.of === "reads" ? v.toLocaleString("en") : v < 0.1 ? "< 0.1 ms" : `${v >= 10 ? Math.round(v) : v.toFixed(1)} ms`;
  const draw = (k: 1 | 2) =>
    points.map((p, i) => `${i ? "L" : "M"}${xs(p[0]).toFixed(1)} ${ys(p[k]).toFixed(1)}`).join("");
  const now = $derived(points[at ?? points.length - 1]);
  const size = (v: number) => {
    const s = v.toLocaleString("en");
    return g!.what === "n" ? `n = ${s}` : g!.what === "cells" ? `${s} cells` : `for ${s}`;
  };
  function move(e: PointerEvent & { currentTarget: Element }) {
    const x = e.clientX - e.currentTarget.getBoundingClientRect().left;
    const far = points.map((p) => Math.abs(xs(p[0]) - x));
    at = far.indexOf(Math.min(...far));
  }
</script>

{#snippet words(s: string)}{#each s.split("`") as t, i}{#if i % 2}<code>{t}</code>{:else}{t}{/if}{/each}{/snippet}
{#if !g}<p class="wait" role="status">Measuring how its time grows</p>
{:else}<section class={{ drawn: points.length > 2 }} aria-label="How its time grows">
    <div class="says">
      <h3>{g.of === "reads" ? "How much of the list it reads" : "How its time grows"}</h3>
      <p>
        {#each g.say as s, i (i)}{i ? " " : ""}{@render words(s)}{/each}
      </p>
      {#if g.where}<p>
          {@render words(g.where)}{#if g.at}{" "}<button
              onclick={() => void ide.open(g.at!.path, { line: g.at!.line })}
            >
              {g.at.path.split("/").pop()}:{g.at.line}
            </button>{/if}
        </p>{/if}
    </div>
    {#if points.length > 2}<figure>
        <figcaption>
          <span><i class="mine"></i>yours <b>{value(now[1])}</b></span>
          <span><i></i>reference{g.goal ? `, ${g.goal}` : ""} <b>{value(now[2])}</b></span>
          <span class="end">{size(now[0])}</span>
        </figcaption>
        <div style:height="{H}px" bind:clientWidth={wide}>
          {#if wide}<svg
              width={wide}
              height={H}
              role="img"
              aria-label={points
                .map((p) => `${size(p[0])}: yours ${value(p[1])}, the reference ${value(p[2])}`)
                .join("; ")}
              onpointermove={move}
              onpointerleave={() => (at = null)}
            >
              {#each ticks(ys, 3) as t (t)}<line class="grid" x1={L} x2={wide - R} y1={ys(t)} y2={ys(t)} /><text
                  x={L - 7}
                  y={ys(t) + 3.5}
                  text-anchor="end"
                >
                  {short.format(t)}
                </text>{/each}
              {#each ticks(xs, wide > 300 ? 4 : 2) as t (t)}<text
                  x={xs(t)}
                  y={H - 3}
                  text-anchor={xs(t) > wide - 24 ? "end" : xs(t) < L + 8 ? "start" : "middle"}
                >
                  {short.format(t)}
                </text>{/each}
              {#if at !== null}<line class="hair" x1={xs(now[0])} x2={xs(now[0])} y1={T} y2={H - B} />{/if}
              <path d={draw(2)} />
              <path class="mine" d={draw(1)} />
              {#each points as p, i (p[0])}<circle cx={xs(p[0])} cy={ys(p[2])} r={i === at ? 4.5 : 3} /><circle
                  class="mine"
                  cx={xs(p[0])}
                  cy={ys(p[1])}
                  r={i === at ? 4.5 : 3}
                />{/each}
            </svg>{/if}
        </div>
      </figure>{/if}
  </section>{/if}

<style>
  .wait {
    padding: 0 13px 0 29px;
    color: var(--ink-3);
    font: 400 13px/30px var(--sans);
  }
  section {
    display: grid;
    gap: 12px 32px;
    padding: 10px 13px 16px 29px;
    border-bottom: 1px solid var(--line);
  }
  @container (width > 620px) {
    .drawn {
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    }
  }
  .says {
    display: grid;
    align-content: start;
    gap: 6px;
    max-width: 66ch;
    color: var(--ink-2);
    line-height: 1.55;
    overflow-wrap: anywhere;
  }
  h3 {
    color: var(--ink);
    font: var(--t-strong);
    letter-spacing: 0;
  }
  code {
    color: var(--ink);
    font: 500 0.93em/1.4 var(--mono);
  }
  button {
    color: var(--ink-3);
    font: 400 12px/1.4 var(--mono);
    text-decoration: underline;
    text-decoration-color: var(--line-3);
    text-underline-offset: 3px;
  }
  button:hover {
    color: var(--ink);
    text-decoration-color: var(--path);
  }
  figure {
    min-width: 0;
    max-width: 520px;
    margin: 0;
  }
  figcaption {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 0 14px;
    margin-bottom: 4px;
    color: var(--ink-3);
    font: 400 12px/18px var(--sans);
  }
  figcaption span {
    white-space: nowrap;
  }
  figcaption i {
    display: inline-block;
    width: 14px;
    margin-right: 6px;
    border-top: 2px dashed var(--ink-4);
    vertical-align: middle;
  }
  figcaption .mine {
    border-top: 2px solid var(--c-1);
  }
  b {
    color: var(--ink);
    font: 500 12px/18px var(--mono);
  }
  .end {
    margin-left: auto;
    color: var(--ink-4);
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
    stroke: var(--ink-4);
    stroke-width: 2;
    stroke-dasharray: 5 4;
    stroke-linejoin: round;
  }
  path.mine {
    stroke: var(--c-1);
    stroke-dasharray: none;
  }
  circle {
    fill: var(--ink-4);
    stroke: var(--bg);
    stroke-width: 1.5;
  }
  circle.mine {
    fill: var(--c-1);
  }
</style>

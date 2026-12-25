<script lang="ts">
  // The calls, one below the other, and beside them a lane for each process. Only what is in sight is drawn.
  import { untrack } from "svelte";
  import { ChevronRight } from "@lucide/svelte";
  import { cause, type Spot } from "../../../../shared/kernel";
  import { took } from "../run/words";
  import { watcher } from "./kernel.svelte";
  import { HIGH, under, type Lane, type Link, type Row } from "./lanes";
  import { failed, folded, plain, skipped, tell, who } from "./say";
  import Words from "./Words.svelte";
  let { active }: { active: boolean } = $props();
  let box: HTMLElement;
  let top = $state(0);
  let high = $state(300);
  /** A row that is no call, when the arrow keys stand on one. */
  let other = $state<string | null>(null);
  const rows = $derived(watcher.rows);
  const y = $derived(watcher.tops);
  const g = $derived(watcher.drawing);
  const from = $derived(rows.length ? Math.max(0, under(y, top) - 3) : 0);
  const to = $derived(rows.length ? Math.min(rows.length, under(y, top + high) + 4) : 0);
  const at = $derived(watcher.chosen ?? other);
  const pid = $derived(watcher.call?.pid);
  const story = $derived.by(() => {
    void watcher.version;
    return { w: watcher.story };
  });
  const files = $derived(story.w.lines.size);
  const several = $derived(g.lanes.length > 1);
  const label = (s: Spot) => (files > 1 ? `${s[0].split("/").pop()}:${s[1]}` : `line ${s[1]}`);
  /** All rows leave the same room for the line: that of the longest there is. */
  const wide = $derived(
    Math.max(0, ...[...story.w.lines].map(([path, l]) => label([path, Math.max(...l.keys()), ""]).length)),
  );

  /* The lanes. */
  const step = $derived(g.width > 6 ? 10 : 14);
  const room = $derived(12 + g.width * step);
  const x = (lane: number) => 13 + lane * step;
  const mid = (row: number) => y[row] + HIGH / 2 - y[from];
  const foot = (row: number) => y[row + 1] - y[from];
  const near = (a: number, b: number) => b >= from && a < to;
  /** Out of the lane it was started from, round a corner, and down to its end. */
  function lane(l: Lane) {
    const end = l.alive ? foot(l.to) : mid(l.to);
    if (!l.born || l.born.x === l.x) return `M${x(l.x)} ${mid(l.from)}V${end}`;
    const [a, b, h] = [x(l.born.x), x(l.x), mid(l.born.row)];
    const r = Math.min(8, Math.abs(b - a)) * Math.sign(b - a);
    return `M${a} ${h}H${b - r}Q${b} ${h} ${b} ${h + 8}V${end}`;
  }
  /** Where a wait is over: below the row in which it ended, or at the end of its own. */
  const over = (b: { from: number; to: number; pending?: boolean }) =>
    b.pending ? foot(b.to) : b.to > b.from ? mid(b.to) + 8 : foot(b.from) - 5;
  function link(l: Link) {
    const [a, b, h] = [x(l.x), x(l.tx), mid(l.from)];
    if (l.waited) return `M${a} ${h}H${b + 6 * Math.sign(a - b)}Q${b} ${h} ${b} ${h + 7}`;
    const e = mid(l.to);
    return `M${a} ${h}C${a} ${h + 14} ${b} ${e - 14} ${b} ${e}`;
  }
  /** Those that come later than they were asked for lie across the lanes: long ones are drawn for the chosen call only. */
  const links = $derived(
    g.links.flatMap((l) => {
      const on = at !== null && (rows[l.from].key === at || rows[l.to].key === at);
      const far = !l.waited && l.to - l.from > 8;
      if (!near(Math.min(l.from, l.to), Math.max(l.from, l.to)) || (far && !on)) return [];
      return [{ d: link(l), on }];
    }),
  );

  /* Moving about. */
  let hand = false;
  let follow = true;
  let run = "";
  function sight(i: number, middle = false) {
    if (i < 0) return;
    const [a, b] = [y[i], y[i + 1]];
    if (a >= box.scrollTop && b <= box.scrollTop + box.clientHeight) return;
    box.scrollTop = middle ? a - box.clientHeight / 3 : a < box.scrollTop ? a : Math.min(a, b - box.clientHeight);
  }
  // The details may open below the list and cover the row that was clicked.
  let was = 0;
  $effect(() => {
    const now = high;
    untrack(() => {
      const i = now < was && at !== null ? rows.findIndex((r) => r.key === at) : -1;
      if (i >= 0 && y[i] >= box.scrollTop && y[i] < box.scrollTop + was) sight(i);
      was = now;
    });
  });
  $effect(() => {
    const r = watcher.run;
    void y;
    if (!r) return;
    if (r.id !== run) {
      run = r.id;
      hand = false;
      follow = true;
      other = null;
    }
    // What is over at once is read from its beginning. What goes on is followed, until somebody scrolls away.
    if (r.done && !hand && watcher.story.sum.ms < 1500) box.scrollTop = 0;
    else if (!r.done && follow && watcher.chosen === null) box.scrollTop = box.scrollHeight;
  });
  $effect(() => {
    const goal = watcher.goal;
    // Once: when other rows appear later, nobody wants to go there again.
    if (goal) untrack(() => sight(rows.findIndex((r) => r.c?.id === goal.id), true)); // prettier-ignore
  });
  // A hidden box has no height, and forgets where it was.
  $effect(() => {
    if (active) box.scrollTop = top;
  });
  function pick(r: Row) {
    hand = true;
    other = r.c ? null : String(r.key);
    watcher.choose(r.c?.id ?? null);
  }
  function key(e: KeyboardEvent) {
    if (e.ctrlKey || e.metaKey || e.altKey || !rows.length) return;
    const i = rows.findIndex((r) => r.key === at);
    const page = Math.max(1, Math.floor(high / HIGH) - 1);
    const step = { ArrowDown: 1, ArrowUp: -1, PageDown: page, PageUp: -page, Home: -Infinity, End: Infinity }[e.key];
    const r = rows[i];
    if (step) {
      const n =
        i < 0
          ? step > 0 && step < Infinity
            ? under(y, top)
            : step > 0
              ? rows.length - 1
              : 0
          : Math.max(0, Math.min(rows.length - 1, i + step));
      pick(rows[n]);
      sight(n);
    } else if (
      r &&
      "fold" in r &&
      (e.key === "Enter" || e.key === " " || e.key === (r.open ? "ArrowLeft" : "ArrowRight"))
    )
      watcher.fold(r.fold.id);
    else if (r?.c && e.key === "Enter") {
      const spot = watcher.spot(r.c);
      if (spot) watcher.go(spot, true);
    } else if (e.key === "Escape" && i >= 0) {
      other = null;
      watcher.choose(null);
    } else return;
    e.preventDefault();
    e.stopPropagation();
  }
  /** Whose turn it is, where it changes, and on top. */
  const turn = (i: number) => several && (i === 0 || pidAt(i) !== pidAt(i - 1) || i === under(y, top + 8));
  const pidAt = (i: number) =>
    rows[i].c?.pid ?? ("fold" in rows[i] ? (rows[i] as { fold: { pid: number } }).fold.pid : 0);
  const first = (i: number) =>
    rows[i].c?.id ?? ("fold" in rows[i] ? (rows[i] as { fold: { first: number } }).fold.first : 0);
</script>

<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
<div
  class="calls"
  bind:this={box}
  bind:clientHeight={high}
  role="listbox"
  tabindex="0"
  aria-label="Calls"
  aria-activedescendant={at === null ? undefined : `call-${at}`}
  onkeydown={key}
  onwheel={() => (hand = true)}
  onpointerdown={() => (hand = true)}
  onscroll={() => {
    if (!active) return;
    top = box.scrollTop;
    follow = box.scrollTop + box.clientHeight > box.scrollHeight - 40;
  }}
>
  <div
    class={["all", { several }]}
    style:height="{y[rows.length]}px"
    style:--room="{room}px"
    style:--spot="{Math.min(wide, 22)}ch"
  >
    <div class="shown" style:transform="translateY({y[from] ?? 0}px)">
      <svg width={room} height={(y[to] ?? 0) - (y[from] ?? 0)} aria-hidden="true">
        {#each g.lanes as l (l.pid)}{#if near(l.from, l.to)}<path
              class={["lane", { on: several && l.pid === pid }]}
              d={lane(l)}
            />{#if !l.alive}<path
                class={["lane", { on: several && l.pid === pid }]}
                d="M{x(l.x) - 4} {mid(l.to)}h8"
              />{/if}{/if}{/each}
        {#each links as l, i (i)}<path class={["link", { on: l.on }]} d={l.d} />{/each}
        {#each g.bars as b (b.from)}{#if near(b.from, b.to)}<path
              class={["bar", { on: rows[b.from].key === at, pending: b.pending }]}
              d="M{x(b.x)} {mid(b.from)}V{over(b)}"
            />{/if}{/each}
        {#each rows.slice(from, to) as r, k (r.key)}{const i = $derived(from + k)}{const c = $derived(
            r.c,
          )}{#if g.x[i] >= 0 && c?.name !== "end"}{#if c?.name === "signal"}<path
                class={["dot", { on: r.key === at, bad: failed(c) }]}
                d="M{x(g.x[i])} {mid(i) - 5}l5 5l-5 5l-5 -5z"
              />{:else}<circle
                class={["dot", { on: r.key === at, bad: c && failed(c), hollow: !c }]}
                cx={x(g.x[i])}
                cy={mid(i)}
                r={r.key === at ? 4.5 : c && "faint" in r ? 2 : 3}
              />{/if}{/if}{/each}
      </svg>
      {#each rows.slice(from, to) as r, k (r.key)}
        {const i = $derived(from + k)}
        {const c = $derived(r.c)}
        {const spot = $derived(c && watcher.spot(c))}
        {const says = $derived(
          c ? tell(c, story.w) : "fold" in r ? folded(r.fold, story.w) : "gap" in r ? skipped(r.gap.calls) : [],
        )}
        <!-- svelte-ignore a11y_click_events_have_key_events -->
        <div
          id="call-{r.key}"
          class={["row", { on: r.key === at, bad: c && failed(c), faint: !c || "faint" in r }]}
          role="option"
          tabindex="-1"
          aria-selected={r.key === at}
          aria-setsize={rows.length}
          aria-posinset={i + 1}
          aria-label="{several && pidAt(i) ? plain(who(pidAt(i), story.w, first(i))) + ': ' : ''}{plain(says)}{spot
            ? `, line ${spot[1]}`
            : ''}"
          style:height="{y[i + 1] - y[i]}px"
          onclick={() => {
            pick(r);
            if ("fold" in r) watcher.fold(r.fold.id);
          }}
        >
          {#if several}<span class="who cut">
              {#if turn(i) && pidAt(i)}<Words parts={who(pidAt(i), story.w, first(i))} />{/if}
            </span>{/if}<span class="says cut">
            {#if "fold" in r}<i class={["chev", { open: r.open }]}>
                <ChevronRight size={13} strokeWidth={1.75} />
              </i>{/if}<Words parts={says} />
          </span><span class="time">
            {c?.took !== undefined && c.name !== "end" && c.took >= (cause(c) ? 0.1 : 1) ? took(c.took) : ""}
          </span><span class="spot cut">
            {spot ? label(spot) : ""}
          </span>
        </div>
      {/each}
    </div>
  </div>
</div>

<style>
  .calls {
    position: relative;
    height: 100%;
    min-height: 0;
    overflow: auto;
    overflow-x: hidden;
    outline: none;
    container-type: inline-size;
  }
  .all {
    position: relative;
    overflow: hidden;
  }
  .shown {
    position: absolute;
    inset: 0 0 auto;
  }
  svg {
    position: absolute;
    z-index: 1;
    overflow: visible;
    pointer-events: none;
  }
  path,
  circle {
    fill: none;
    stroke-width: 1.5;
  }
  .lane {
    stroke: var(--line-3);
  }
  .link {
    stroke: var(--ink-4);
    stroke-width: 1;
  }
  .bar {
    stroke: color-mix(in srgb, var(--ink-4) 55%, var(--bg));
    stroke-width: 6;
    stroke-linecap: round;
  }
  .bar.pending {
    stroke: var(--path);
    animation: beat 1.1s var(--ease) infinite alternate;
  }
  @keyframes beat {
    to {
      opacity: 0.35;
    }
  }
  .dot {
    fill: var(--ink-3);
    stroke: var(--bg);
  }
  .dot.hollow {
    fill: var(--bg);
    stroke: var(--line-3);
  }
  .dot.bad {
    fill: var(--bad);
  }
  .lane.on,
  .link.on,
  .bar.on {
    stroke: var(--path);
  }
  .link.on {
    stroke-width: 1.5;
  }
  .dot.on {
    fill: var(--path);
  }
  .row {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 62px var(--spot);
    column-gap: 12px;
    padding: 0 12px 0 calc(var(--room) + 6px);
    color: var(--ink-2);
    font: 400 13px/26px var(--sans);
    cursor: default;
  }
  .several .row {
    grid-template-columns: 116px minmax(0, 1fr) 62px var(--spot);
  }
  .row:hover {
    background: var(--hover);
  }
  .row.on {
    background: var(--path-soft);
    color: var(--ink);
  }
  .row.bad .says {
    color: var(--bad);
  }
  .row.bad .says :global(code) {
    color: inherit;
  }
  .row.faint {
    color: var(--ink-4);
  }
  .row.faint :global(code),
  .row.faint :global(q) {
    color: inherit;
  }
  .who {
    color: var(--ink-4);
    font-size: 12px;
  }
  .chev {
    display: inline-block;
    margin: 0 4px 0 -2px;
    vertical-align: -2px;
    transition: transform var(--fast);
  }
  .chev.open {
    transform: rotate(90deg);
  }
  .time,
  .spot {
    color: var(--ink-4);
    font: 400 11.5px/26px var(--mono);
    font-feature-settings: "tnum";
    text-align: right;
  }
  .calls:focus-visible .row.on {
    box-shadow: inset 0 0 0 1px var(--path-line);
  }
  @container (max-width: 640px) {
    .who :global(i) {
      display: none;
    }
    .several .row {
      grid-template-columns: 64px minmax(0, 1fr) 62px var(--spot);
    }
  }
  @container (max-width: 500px) {
    .several .row {
      grid-template-columns: 58px minmax(0, 1fr) var(--spot);
    }
    .row {
      grid-template-columns: minmax(0, 1fr) var(--spot);
      column-gap: 8px;
      padding-right: 8px;
    }
    .time {
      display: none;
    }
  }
  @container (max-width: 400px) {
    .several .row {
      grid-template-columns: 58px minmax(0, 1fr);
    }
    .row {
      grid-template-columns: minmax(0, 1fr);
    }
    .spot {
      display: none;
    }
  }
</style>

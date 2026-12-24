<script lang="ts">
  // The picture of memory: arrays, structs, lists and trees, with the names that lead to them. What moves glides there.
  import { machine } from "./machine.svelte";
  import { cellX, layout, wire, type Layout } from "./layout";
  import { scene, uses, type Box, type Tag } from "./scene";

  const PAD = 18;
  const TAG = 6.7;
  let width = $state(600);
  let height = $state(300);
  let zoom = $state(0);
  let host = $state<HTMLElement>();
  const used = $derived(machine.timeline ? uses(machine.timeline) : null);
  const s = $derived(machine.now && used ? scene(machine.now, machine.changed, used) : null);
  let last: Layout | null = null;
  let of: unknown = null;
  let size = 2;
  const l = $derived.by(() => {
    if (of !== machine.timeline) {
      of = machine.timeline;
      last = null;
      size = 2;
    }
    return s ? (last = layout(s, Math.max(240, width - 2 * PAD), last)) : null;
  });
  // As large as it fits, down to where it is still easy to read; then it scrolls. Within a recording it only ever gets
  // smaller: a picture that breathes is hard to follow.
  const scale = $derived.by(() => {
    if (zoom) return zoom;
    if (!l) return 1;
    const fit = Math.max(0.8, Math.min(1.15, (width - 2 * PAD) / l.w, (height - 2 * PAD) / l.h));
    return (size = Math.min(size, fit));
  });

  type Placed = Tag & { x: number; y: number; anchor: "start" | "middle" | "end"; mark: "" | "down" | "up" };
  const tags = $derived.by(() => {
    const out: Placed[] = [];
    const above = new Map<string, number>();
    const under = new Map<string, Tag[]>();
    const sides = new Map<string, Placed>();
    if (!s || !l) return out;
    // Two names for the same row or column of a grid share one label.
    const side = (t: Tag, at: Omit<Placed, keyof Tag>) => {
      const k = `${t.box} ${t.cell}`;
      const old = sides.get(k);
      if (old) {
        old.name += ` ${t.name}`;
        return;
      }
      const p = { ...t, ...at };
      sides.set(k, p);
      out.push(p);
    };
    for (const t of s.tags) {
      const b = s.boxes.get(t.box)!;
      const p = l.at.get(t.box)!;
      if (t.cell?.startsWith("^")) {
        const c = b.cells.find((x) => x.key === `0,${t.cell!.slice(1)}`)!;
        side(t, { x: p.x + c.x + c.w / 2, y: p.y - 3, anchor: "middle", mark: "" });
        continue;
      }
      if (t.cell?.startsWith("~")) {
        const c = b.cells.find((x) => x.key === t.cell)!;
        const left = p.x + PAD > t.name.length * TAG + 6;
        side(t, {
          x: left ? p.x - 4 : p.x + b.w + 6,
          y: p.y + c.y + c.h / 2 + 4,
          anchor: left ? "end" : "start",
          mark: "",
        });
        continue;
      }
      if (t.under && t.cell) {
        const k = `${t.box} ${t.cell}`;
        under.set(k, [...(under.get(k) ?? []), t]);
        continue;
      }
      const x = above.get(t.box) ?? 0;
      const own = t.id.split("/")[0] === t.box || s.calls;
      above.set(t.box, x + t.name.length * TAG + 10);
      out.push({ ...t, x: p.x + x + 1, y: p.y - 5, anchor: "start", mark: own ? "" : "down" });
    }
    for (const list of under.values()) {
      const t = list[0];
      const b = s.boxes.get(t.box)!;
      const p = l.at.get(t.box)!;
      const c = b.cells.find((x) => x.key === t.cell) ?? b.cells.filter((x) => /^\d+$/.test(x.key)).at(-1)!;
      const middle = p.x + c.x + (t.cell === "end" ? c.w + 9 : c.w / 2);
      const all = list.reduce((n, x) => n + x.name.length * TAG + 7, -7);
      let x = middle - all / 2;
      for (const one of list) {
        const w = one.name.length * TAG;
        out.push({
          ...one,
          x: x + w / 2,
          y: p.y + c.y + c.h + 15,
          anchor: "middle",
          mark: one === list[0] ? "up" : "",
        });
        x += w + 7;
      }
    }
    return out;
  });
  const order = (b: Box, flip: boolean) =>
    flip ? b.cells.map((c) => ({ ...c, x: cellX(b, c.x, c.w, true) })) : b.cells;

  // What has just changed comes into view, when it is not there already.
  $effect(() => {
    void machine.at;
    if (!s || !l || !host || machine.still) return;
    const hit = [...s.boxes.values()].find((b) => b.changed || b.cells.some((c) => c.changed));
    if (!hit) return;
    const p = l.at.get(hit.id)!;
    const x = p.x * scale + PAD;
    const y = p.y * scale + PAD;
    const w = hit.w * scale;
    const h = hit.h * scale;
    const out = (from: number, size: number, at: number, room: number) =>
      from < at || from + size > at + room ? Math.max(0, from - Math.max(20, (room - size) / 2)) : at;
    host.scrollTo({
      left: out(x, w, host.scrollLeft, width),
      top: out(y, h, host.scrollTop, height),
      behavior: "smooth",
    });
  });
  function wheel(e: WheelEvent) {
    if (!e.ctrlKey) return;
    e.preventDefault();
    e.stopPropagation();
    zoom = Math.max(0.4, Math.min(2.5, scale * Math.exp(-e.deltaY / 300)));
  }
  $effect(() => {
    const h = host;
    if (!h) return;
    h.addEventListener("wheel", wheel, { passive: false });
    return () => h.removeEventListener("wheel", wheel);
  });
  const pick = (e: Event) => {
    const c = (e.target as Element).closest<SVGElement>("[data-place]");
    return c ? { place: c.dataset.place!, name: c.dataset.name || "it" } : null;
  };
</script>

<div class={["picture", { still: machine.still }]} bind:this={host} bind:clientWidth={width} bind:clientHeight={height}>
  {#if s && l && s.boxes.size}
    <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions, a11y_no_noninteractive_element_interactions -->
    <svg
      width={Math.max(width - 4, l.w * scale + 2 * PAD)}
      height={Math.max(height - 4, l.h * scale + 2 * PAD)}
      role="img"
      aria-label="A picture of the memory. The same values are listed beside it."
      onclick={(e) => {
        const p = pick(e);
        machine.focus = p && machine.focus?.place !== p.place ? p : null;
      }}
      ondblclick={(e) => {
        const p = pick(e);
        if (p) machine.origin(p.place);
        else zoom = 0;
      }}
    >
      <defs>
        {#each ["plain", "changed", "bad", "back"] as t (t)}<marker
            id="tip-{t}"
            class={["tip", t]}
            viewBox="0 0 8 8"
            refX="6.4"
            refY="4"
            markerWidth={t === "back" ? 5 : 6.5}
            markerHeight={t === "back" ? 5 : 6.5}
            orient="auto-start-reverse"
          >
            <path d="M1 1L7 4L1 7z" />
          </marker>{/each}
      </defs>
      <g class="all" style:transform="translate({PAD}px,{PAD}px) scale({scale})">
        {#each s.boxes.values() as b (b.id)}{const p = $derived(l.at.get(b.id)!)}{const flip = $derived(
            l.flipped.has(b.id),
          )}
          <g
            class={["box", b.kind, { freed: b.freed, changed: b.changed }]}
            style:transform="translate({p.x}px,{p.y}px)"
          >
            <rect
              class="frame"
              x={b.frame.x}
              y={b.frame.y}
              width={b.frame.w}
              height={b.frame.h}
              rx={b.kind === "tree" ? 9 : 5}
            />
            {#each order(b, flip) as c (c.key)}
              <g
                class={[
                  "cell",
                  c.tone,
                  { head: c.head, gap: c.gap, on: c.changed, picked: !!c.place && machine.focus?.place === c.place },
                ]}
                data-place={c.place}
                data-name={c.name}
                style:transform="translate({c.x}px,{c.y}px)"
              >
                {#if c.place || c.changed}<rect class="hit" width={c.w} height={c.h} rx="3" />{/if}
                {#if c.level !== undefined}<rect
                    class="level"
                    x="0.5"
                    width={c.w - 1}
                    y={0}
                    height={c.h}
                    style:transform="translateY({c.h * (1 - c.level)}px) scaleY({c.level})"
                  />{/if}
                {#if !c.bare && c.x > 0}<path
                    class="line"
                    d="M0 0V{c.h}"
                  />{/if}{#if c.bare && c.y > b.frame.y && c.x === 0}<path class="line" d="M0 0H{b.frame.w}" />{/if}
                {#if c.port}<circle cx={c.w / 2} cy={c.h / 2} r="3" />{:else if c.tone === "none" && !c.text}<path
                    class="null"
                    d="M4 {c.h - 4}L{c.w - 4} 4"
                  />{:else}<text
                    x={c.head && b.kind === "card" ? 9 : c.w / 2}
                    y={c.h / 2 + 4.3 + (c.corner ? 4 : 0)}
                    text-anchor={c.head && b.kind === "card" ? "start" : "middle"}
                  >
                    {c.text}
                  </text>{/if}
                {#if c.corner}<text class="corner" x="5" y="10">{c.corner}</text>{/if}{#if c.label !== undefined}<text
                    class="idx"
                    x={c.w / 2}
                    y="-4"
                    text-anchor="middle"
                  >
                    {c.label}
                  </text>{/if}
              </g>
            {/each}
            {#if b.freed}<path
                class="strike"
                d="M{b.frame.x + 3} {b.frame.y + b.frame.h - 3}L{b.frame.x + b.frame.w - 3} {b.frame.y + 3}"
              />{#if b.kind !== "text"}<text
                  class="idx"
                  x={b.frame.x + b.frame.w}
                  y={b.frame.y + b.frame.h + 12}
                  text-anchor="end"
                >
                  freed
                </text>{/if}{/if}
          </g>
        {/each}
        {#each s.arrows.filter((a) => s.boxes.has(a.to)) as a (a.id)}{const d = $derived(wire(a, s, l))}<path
            class={["wire", a.tone]}
            {d}
            style:d={`path("${d}")`}
            marker-end="url(#tip-{a.tone ?? 'plain'})"
          />{/each}
        {#each tags as t (t.id)}
          <g class={["tag", { current: t.current }]} style:transform="translate({t.x}px,{t.y}px)">
            <title>{t.title}</title>{#if t.mark}<path
                d={t.mark === "up" ? "M-3 -10.5L0 -14L3 -10.5z" : "M0.5 2.5L3.5 6L6.5 2.5z"}
              />{/if}<text text-anchor={t.anchor}>{t.name}</text>
          </g>
        {/each}
      </g>
    </svg>
    {#if s.hidden}<p class="more">{s.hidden} more {s.calls ? "calls" : "things"} not drawn</p>{/if}
  {:else}<p class="empty">
      {machine.now ? "Nothing to draw yet. Arrays, structs, objects and what pointers lead to appear here." : ""}
    </p>{/if}
  {#if s?.loose.length}<ul class="loose">
      {#each s.loose as x (x.name)}<li class={x.tone}><b>{x.name}</b> {x.text}</li>{/each}
    </ul>{/if}
</div>

<style>
  .picture {
    position: relative;
    height: 100%;
    overflow: auto;
    background-image: radial-gradient(var(--dot) 1px, transparent 1px);
    background-size: 18px 18px;
  }
  svg {
    display: block;
  }
  text {
    fill: var(--ink-2);
    font: 450 12px/1 var(--mono);
    user-select: none;
  }
  .all {
    transform-origin: 0 0;
  }
  .all,
  .box,
  .tag,
  .cell,
  .level {
    transition: transform var(--move) var(--ease);
  }
  .wire {
    transition:
      d var(--move) var(--ease),
      stroke var(--fast);
  }
  .box,
  .wire,
  .tag {
    opacity: 1;
  }
  .box {
    transition:
      transform var(--move) var(--ease),
      opacity var(--move);
  }
  @starting-style {
    .box,
    .wire,
    .tag {
      opacity: 0;
    }
  }
  .still :is(.all, .box, .tag, .cell, .level, .wire) {
    transition: none;
  }

  .frame {
    fill: var(--surface);
    stroke: var(--line-3);
    transition:
      width var(--move) var(--ease),
      height var(--move) var(--ease);
  }
  .changed > .frame {
    stroke: var(--path);
  }
  .line {
    stroke: var(--line-2);
  }
  .hit {
    fill: transparent;
  }
  .cell[data-place] {
    cursor: pointer;
  }
  .cell[data-place]:hover .hit {
    fill: var(--hover);
  }
  .cell text {
    fill: var(--ink);
  }
  .cell.head > text {
    fill: var(--ink-3);
  }
  .cell.gap > text {
    fill: var(--ink-4);
    font-size: 11px;
  }
  .cell.none > text,
  .cell.faint > text {
    fill: var(--ink-4);
  }
  .cell.bad > text {
    fill: var(--bad);
  }
  .on .hit {
    fill: var(--path-mid);
  }
  .on > text:not(.idx, .corner) {
    font-weight: 700;
  }
  .picked .hit {
    stroke: var(--path);
  }
  .level {
    fill: var(--path);
    opacity: 0.13;
    transform-origin: 0 0;
  }
  .on .level {
    opacity: 0;
  }
  .cell .idx,
  .idx {
    fill: var(--ink-4);
    font: 400 9.5px/1 var(--mono);
  }
  .cell .corner {
    fill: var(--ink-4);
    font: 400 9px/1 var(--mono);
  }
  circle {
    fill: var(--ink-3);
  }
  .on circle {
    fill: var(--path);
  }
  .null {
    stroke: var(--ink-4);
  }
  .wire {
    fill: none;
    stroke: var(--ink-3);
    stroke-width: 1.35;
    pointer-events: none;
  }
  .wire.changed {
    stroke: var(--path);
    stroke-width: 1.8;
  }
  .wire.bad {
    stroke: var(--bad);
    stroke-dasharray: 4 3;
  }
  .wire.back {
    stroke: var(--line-3);
    stroke-width: 1;
  }
  .tip path {
    fill: var(--ink-3);
  }
  .tip.changed path {
    fill: var(--path);
  }
  .tip.bad path {
    fill: var(--bad);
  }
  .tip.back path {
    fill: var(--line-3);
  }
  .freed .frame {
    stroke-dasharray: 4 3;
    stroke: var(--bad);
    fill: none;
  }
  .freed .cell text {
    fill: var(--ink-4);
  }
  .strike {
    stroke: var(--bad);
    opacity: 0.7;
  }
  .freed > .idx {
    fill: var(--bad);
  }
  .tag text {
    fill: var(--ink-4);
    font: 500 11px/1 var(--mono);
  }
  .tag path {
    fill: var(--ink-4);
  }
  .tag.current text,
  .tag.current path {
    fill: var(--path);
  }
  .tag.current text {
    font-weight: 650;
  }

  .empty {
    position: absolute;
    inset: 0;
    display: grid;
    place-content: center;
    max-width: 340px;
    margin: auto;
    padding: 20px;
    color: var(--ink-4);
    text-align: center;
  }
  .more {
    position: absolute;
    right: 12px;
    bottom: 8px;
    color: var(--ink-4);
    font-size: 12px;
  }
  .loose {
    position: absolute;
    left: 14px;
    bottom: 9px;
    display: flex;
    flex-wrap: wrap;
    gap: 4px 14px;
    pointer-events: none;
  }
  .loose li {
    color: var(--ink-4);
    font: 400 11.5px/1.4 var(--mono);
  }
  .loose b {
    color: var(--path);
    font-weight: 650;
  }
  .loose .bad {
    color: var(--bad);
  }
</style>

<script lang="ts">
  // Raw bytes, sixteen to a line, with what they spell. The variable's own bytes are marked, each field in its turn, and
  // what lies between the fields as padding. What the last step changed stands out.
  import type { Memory } from "../../../../shared/debug";
  import { dbg } from "./debugger.svelte";

  type Cell = { value: number; own: boolean; fresh: boolean; part: number };
  type Part = { name: string; from: number; size: number; gap?: boolean };
  let { at, name }: { at: string; name: string } = $props();
  const ROWS = 24;
  let m = $state.raw<Memory>();
  let before = $state.raw(new Map<bigint, number>());
  let failed = $state("");
  let from = $state(0);
  let word = $state(1);
  let over = $state(-1);

  const bytes = (x: Memory) =>
    Array.from({ length: x.bytes.length / 2 }, (_, i) => parseInt(x.bytes.slice(i * 2, i * 2 + 2), 16));
  $effect(() => {
    const n = dbg.shot?.n;
    const expr = at;
    const offset = from;
    if (!n || !dbg.stopped) return;
    void dbg.memory(expr, offset, ROWS * 16).then(
      (now) => {
        const was = new Map<bigint, number>();
        if (m) bytes(m).forEach((b, i) => was.set(BigInt(m!.start) + BigInt(i), b));
        before = was;
        m = now;
        failed = "";
      },
      (e) => (failed = e.message),
    );
  });

  /** The fields in the order of their bytes, and the holes between them. */
  const parts = $derived.by(() => {
    const out: Part[] = [];
    let end = 0;
    if (!m?.parts?.length) return out;
    for (const [name, from, size] of [...m.parts].sort((a, b) => a[1] - b[1])) {
      if (from > end) out.push({ name: "padding", from: end, size: from - end, gap: true });
      out.push({ name, from, size });
      end = Math.max(end, from + size);
    }
    if (end < m.size && m.parts.length < 256) out.push({ name: "padding", from: end, size: m.size - end, gap: true });
    return out;
  });
  const rows = $derived.by(() => {
    if (!m) return [];
    const b = bytes(m);
    const start = BigInt(m.start);
    const base = BigInt(m.base);
    const out: { at: string; cells: (Cell | null)[] }[] = [];
    const owner = new Map<number, number>();
    parts.forEach((p, i) => {
      for (let k = 0; k < p.size; k++) owner.set(p.from + k, i);
    });
    for (let i = -Number(start % 16n); i < b.length; i += 16) {
      const cells = Array.from({ length: 16 }, (_, k) => {
        const j = i + k;
        if (j < 0 || j >= b.length || Number.isNaN(b[j])) return null;
        const a = start + BigInt(j);
        const inside = Number(a - base);
        return {
          value: b[j],
          own: inside >= 0 && inside < m!.size,
          fresh: before.has(a) && before.get(a) !== b[j],
          part: owner.get(inside) ?? -1,
        };
      });
      out.push({ at: "0x" + (start + BigInt(i)).toString(16), cells });
    }
    return out;
  });
  const hex = (n: number) => n.toString(16).padStart(2, "0");
  const spell = (n: number) => (n > 31 && n < 127 ? String.fromCharCode(n) : "·");
  const look = (c: Cell | null, i = 0) => ({
    own: c?.own,
    odd: !!c && c.part >= 0 && c.part % 2 === 1,
    hole: !!c && parts[c.part]?.gap,
    fresh: c?.fresh,
    over: !!c && c.part >= 0 && c.part === over,
    gap: i % word === word - 1,
  });
</script>

<div class="memory">
  <div class="tools">
    <b class="cut">{name}</b>
    {#if m}<span class="num cut">{m.size} {m.size === 1 ? "byte" : "bytes"} at {m.base}</span>{/if}
    <span class="push"></span>
    <div class="seg" role="group" aria-label="How many bytes stand together">
      {#each [1, 2, 4, 8] as w (w)}<button aria-pressed={word === w} onclick={() => (word = w)}>{w}</button>{/each}
    </div>
    <button class="b" onclick={() => (from -= 256)}>Earlier</button><button class="b" onclick={() => (from += 256)}>
      Later
    </button>
  </div>
  {#if parts.length}
    <div class="parts" role="list">
      {#each parts.slice(0, 40) as p, i (p.from)}
        <span
          role="listitem"
          class={{ odd: i % 2 === 1, hole: p.gap, over: over === i }}
          onpointerenter={() => (over = i)}
          onpointerleave={() => (over = -1)}
        >
          {p.name} <small>{p.size}</small>
        </span>
      {/each}
    </div>
  {/if}
  {#if failed}<p class="none">{failed}</p>{:else if !dbg.stopped}<p class="none">
      The memory is shown while the program stands still.
    </p>{/if}
  <div class="all" role="presentation" onpointerleave={() => (over = -1)}>
    {#each rows as r (r.at)}
      <div class="line">
        <span class="at" title={r.at}>…{r.at.slice(-5)}</span><span class="hex">
          {#each r.cells as c, i}<i
              class={look(c, i)}
              role="presentation"
              onpointerenter={() => (over = c?.part ?? -1)}
            >
              {c ? hex(c.value) : "  "}
            </i>{/each}
        </span><span class="says">
          {#each r.cells as c}<i class={look(c)}>{c ? spell(c.value) : " "}</i>{/each}
        </span>
      </div>
    {/each}
  </div>
</div>

<style>
  .memory {
    display: flex;
    flex-direction: column;
    height: 100%;
  }
  .tools {
    display: flex;
    align-items: center;
    gap: 9px;
    flex: none;
    height: var(--h-tool);
    padding: 0 8px 0 13px;
    border-bottom: 1px solid var(--line);
  }
  b {
    flex: none;
    max-width: 45%;
    color: var(--ink);
    font: 600 12.5px/1 var(--mono);
  }
  .push {
    flex: 1;
  }
  .seg {
    display: flex;
    flex: none;
    padding: 2px;
    border: 1px solid var(--line-2);
    border-radius: 7px;
  }
  .seg button {
    width: 22px;
    height: 19px;
    border-radius: 5px;
    color: var(--ink-3);
    font: 500 11px/1 var(--mono);
    text-align: center;
  }
  [aria-pressed="true"] {
    background: var(--press);
    color: var(--ink) !important;
  }
  .b {
    flex: none;
    height: 24px;
    padding: 0 6px;
    border-radius: var(--r-2);
    color: var(--ink-3);
    font: var(--t-control);
  }
  .b:hover {
    background: var(--hover);
    color: var(--ink);
  }

  .parts {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
    flex: none;
    max-height: 74px;
    overflow: auto;
    padding: 8px 13px 0;
  }
  .parts span {
    padding: 0 7px;
    border-radius: 4px;
    background: color-mix(in srgb, var(--path) 26%, transparent);
    color: var(--ink);
    font: 400 12px/21px var(--mono);
    cursor: default;
  }
  .parts .odd {
    background: color-mix(in srgb, var(--path) 12%, transparent);
  }
  .parts small {
    color: var(--ink-3);
    font: inherit;
  }

  .all {
    flex: 1;
    overflow: auto;
    padding: 8px 13px;
  }
  .line {
    display: flex;
    gap: 14px;
    white-space: pre;
    font: 400 12.5px/21px var(--mono);
  }
  .at {
    color: var(--ink-4);
  }
  i {
    font-style: normal;
    color: var(--ink-3);
  }
  .hex i {
    padding: 0 3.5px;
  }
  .hex .gap {
    margin-right: 6px;
  }
  .own {
    background: color-mix(in srgb, var(--path) 26%, transparent);
    color: var(--ink);
  }
  .own.odd {
    background: color-mix(in srgb, var(--path) 12%, transparent);
  }
  .own.hole,
  .parts .hole {
    background: repeating-linear-gradient(135deg, var(--line-2) 0 1px, transparent 1px 4px);
    color: var(--ink-4);
  }
  .own.over,
  .parts .over {
    background: var(--path);
    color: var(--on-path, var(--bg));
  }
  .parts .over small {
    color: inherit;
  }
  .fresh {
    color: var(--warn);
    font-weight: 700;
  }
  .none {
    padding: 12px 13px;
    color: var(--ink-3);
  }
</style>

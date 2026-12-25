<script lang="ts">
  // What is said, following along. A click on a passage goes there; its words can be selected like any text.
  import { on } from "svelte/events";
  import type { Line } from "../../../../shared/helper";
  import Button from "../../ui/Button.svelte";
  import { clock, lineAt } from "./lines";
  let { lines, at, q, onseek }: { lines: Line[]; at: number; q: string; onseek: (at: number) => void } = $props();
  let box: HTMLElement;
  let follow = $state(true);
  const i = $derived(lineAt(lines, at));
  const want = $derived(q.trim().toLowerCase());
  const rows = $derived(
    want
      ? lines.flatMap((l, n) => (l.text.toLowerCase().includes(want) ? [{ l, n }] : []))
      : lines.map((l, n) => ({ l, n })),
  );
  /** The text in turns: outside a match, inside a match, outside again. */
  const cut = (text: string) => {
    if (!want) return [text];
    const out: string[] = [];
    const low = text.toLowerCase();
    let from = 0;
    for (let k = low.indexOf(want); k >= 0; k = low.indexOf(want, from)) {
      out.push(text.slice(from, k), text.slice(k, k + want.length));
      from = k + want.length;
    }
    return [...out, text.slice(from)];
  };
  $effect(() => {
    if (!follow || want || i < 0) return;
    const row = box.querySelector<HTMLElement>(`[data-n="${i}"]`);
    if (!row) return;
    const off = () => row.offsetTop - box.clientHeight * 0.32 - box.scrollTop;
    const near = Math.abs(off()) < box.clientHeight * 2;
    if (near && !matchMedia("(prefers-reduced-motion: reduce)").matches)
      return box.scrollBy({ top: off(), behavior: "smooth" });
    // Passages far away have only a guessed height, and get their own when they come into view: the way there is corrected until it holds.
    let frame = 0;
    const land = (left: number) => {
      box.scrollTop += off();
      if (left) frame = requestAnimationFrame(() => land(left - 1));
    };
    land(6);
    return () => cancelAnimationFrame(frame);
  });
  const hold = (el: HTMLElement) => {
    const off = [
      on(el, "wheel", () => (follow = false), { passive: true }),
      on(el, "touchmove", () => (follow = false), { passive: true }),
      on(el, "pointerdown", (e) => {
        if (e.target === el) follow = false;
      }),
      on(el, "keydown", (e) => {
        if (/^(Page|Arrow|Home|End)/.test(e.key)) follow = false;
      }),
      on(el, "click", (e) => {
        const n = (e.target as HTMLElement).closest<HTMLElement>("[data-n]")?.dataset.n;
        if (n === undefined || getSelection()?.toString()) return;
        onseek(lines[+n].at);
        follow = true;
      }),
    ];
    return () => off.forEach((f) => f());
  };
</script>

<div bind:this={box} class={["said", { long: (lines.at(-1)?.at ?? 0) >= 3600 }]} {@attach hold}>
  {#each rows as { l, n } (n)}<p data-n={n} class={{ on: n === i, past: n < i }}>
      <button class="num" aria-label={`Go to ${clock(l.at)}`}>{clock(l.at)}</button><span>
        {#each cut(l.text) as t, k}{#if k % 2}<mark>{t}</mark>{:else}{t}{/if}{/each}
      </span>
    </p>
  {:else}<p class="none">Nobody says “{q.trim()}” in this video.</p>{/each}
</div>
{#if !follow && !want && i >= 0}<div class="again">
    <Button size="s" onclick={() => (follow = true)}>Follow along</Button>
  </div>{/if}

<style>
  .said {
    position: relative;
    height: 100%;
    overflow: auto;
    padding: 6px 0 40px;
    overscroll-behavior: contain;
  }
  p {
    display: grid;
    grid-template-columns: 58px minmax(0, 1fr);
    gap: 4px;
    padding: 5px 16px 5px 0;
    border-left: 2px solid transparent;
    font: 400 13.5px/1.55 var(--sans);
    color: var(--ink-3);
    content-visibility: auto;
    contain-intrinsic-size: auto 52px;
    cursor: pointer;
  }
  .long p {
    grid-template-columns: 72px minmax(0, 1fr);
  }
  p:hover {
    background: var(--hover);
    color: var(--ink-2);
  }
  .on {
    border-color: var(--path);
    color: var(--ink);
  }
  .on .num {
    color: var(--path);
  }
  .num {
    align-self: start;
    text-align: right;
    line-height: 21px;
    padding-right: 8px;
    cursor: pointer;
  }
  span {
    cursor: text;
    overflow-wrap: anywhere;
  }
  mark {
    border-radius: 2px;
    background: color-mix(in srgb, var(--path) 34%, transparent);
    color: var(--ink);
  }
  .none {
    display: block;
    padding: 20px 16px;
    cursor: default;
  }
  .none:hover {
    background: none;
  }
  .again {
    position: absolute;
    bottom: 12px;
    left: 50%;
    translate: -50% 0;
    border-radius: var(--r-2);
    background: var(--raised);
    box-shadow: var(--shadow);
  }
</style>

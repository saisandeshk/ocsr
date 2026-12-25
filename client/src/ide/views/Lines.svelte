<script lang="ts">
  // A text too long to be loaded, a log mostly: its lines, read from the server as they scroll into view. Who looks at the end
  // stays at the end while a program goes on writing.
  import { tick, untrack } from "svelte";
  import { SvelteMap } from "svelte/reactivity";
  import { api } from "../../core/api";
  import { fail } from "../../core/toast.svelte";
  let { file, at, total, count = $bindable() }: { file: string; at: number; total: number; count: number } = $props();
  const ROW = 20;
  const PART = 500; // as many lines the server puts in one part
  const TALL = 30_000_000; // no browser draws a page much taller
  let marks = [0]; // where each part begins
  let end = 0;
  let list = $state<HTMLElement>();
  let top = $state(0);
  let high = $state(400);
  const parts = new SvelteMap<number, string[] | null>();
  const tall = $derived(Math.min(count * ROW, TALL));
  // In a longer list than that, the scrollbar is a map: its place says which line is at the top.
  const first = $derived(
    count * ROW > TALL ? Math.floor((top / (TALL - high)) * (count - high / ROW + 1)) : Math.floor(top / ROW),
  );
  const from = $derived(Math.max(0, first - 8));
  const to = $derived(Math.min(count, first + Math.ceil(high / ROW) + 8));
  const y = (n: number) => (count * ROW > TALL ? top + (n - first) * ROW : n * ROW);
  /** `from` is 0 where the file is no longer the one whose lines were counted. */
  type Found = { from: number; at: number[]; rest: number; end: number };
  let asking: Promise<void> | null = null;
  let again = false;
  async function measure() {
    do {
      again = false;
      const r = await api.get<Found>(`${file}?lines=${marks.at(-1)}`);
      if (!r.from) {
        marks = [0];
        parts.clear();
      }
      const last = marks.length - 1;
      const down = !!end && !!list && list.scrollTop + list.clientHeight > list.scrollHeight - ROW;
      if (r.end !== end) parts.delete(last);
      marks.push(...r.at);
      end = r.end;
      count = (marks.length - 1) * PART + r.rest;
      if (down) {
        await tick();
        list!.scrollTop = list!.scrollHeight;
      }
    } while (again);
  }
  $effect(() => {
    void [at, total];
    again = true;
    untrack(() => (asking ??= measure().catch(fail)).finally(() => (asking = null)));
  });
  $effect(() => {
    for (let p = Math.floor(from / PART); p * PART < to; p++)
      if (!parts.has(p)) {
        untrack(() => parts.set(p, null));
        fetch(`/api${file}?raw=1`, { headers: { Range: `bytes=${marks[p]}-${(marks[p + 1] ?? end) - 1}` } })
          .then(async (r) => parts.set(p, r.ok ? (await r.text()).split("\n") : []))
          .catch(() => parts.set(p, []));
      }
  });
  const line = (n: number) => parts.get(Math.floor(n / PART))?.[n % PART] ?? "";
</script>

<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
<div
  class="list"
  tabindex="0"
  role="region"
  aria-label="Text of the file"
  onscroll={(e) => (top = e.currentTarget.scrollTop)}
  bind:this={list}
  bind:clientHeight={high}
  style:--digits="{String(count).length}ch"
>
  <div class="all" style:height={tall + "px"}>
    {#each { length: Math.max(0, to - from) }, i}{const n = $derived(from + i)}{const s = $derived(line(n))}
      <div class="row" style:top={y(n) + "px"}>
        <span class="n">{n + 1}</span><span>{s.length > 2000 ? s.slice(0, 2000) + "…" : s}</span>
      </div>{/each}
  </div>
</div>

<style>
  .list {
    flex: 1;
    min-height: 0;
    overflow: auto;
    outline-offset: -2px;
  }
  .all {
    position: relative;
    min-width: max-content;
    overflow: clip;
    overflow-clip-margin: 0;
  }
  .row {
    position: absolute;
    display: flex;
    gap: 22px;
    height: 20px;
    padding: 0 14px;
    color: var(--ink-2);
    font: 12.5px/20px var(--mono);
    white-space: pre;
  }
  .n {
    min-width: var(--digits);
    color: var(--ink-4);
    text-align: right;
    user-select: none;
  }
</style>

<script lang="ts">
  // The numbers a program prints again and again, as curves, while it runs. Behind them lies the run before, and below stand the
  // runs before that, each with what was changed for it: an experiment needs no notebook of its own.
  import { charts, type Curve } from "../../../../shared/curves";
  import { api } from "../../core/api";
  import { desk } from "../../core/desk.svelte";
  import { fail } from "../../core/toast.svelte";
  import { compareWith } from "../../ide/compare";
  import { ago } from "../../ui/ago";
  import { tip } from "../../ui/tip";
  import Plot from "./Plot.svelte";
  import { num } from "./plot";
  import { runner } from "./run.svelte";
  const s = $derived(runner.state!);
  const mine = $derived(runner.before.find((b) => b.at === s.began));
  const earlier = $derived(
    runner.before
      .filter((b) => b.at !== s.began)
      .map((b) => ({ ...b, lines: charts(b.tables).flatMap((c) => c.lines) })),
  );
  /** The run that was chosen to compare with, and the one the pointer rests on. */
  let picked = $state<number | null>(null);
  let over = $state<number | null>(null);
  const behind = $derived(earlier.find((b) => b.at === (over ?? picked)) ?? earlier[0]);
  let room = $state(0);
  const shown = $derived(runner.charts.slice(0, 4));
  /** As high as leaves the last three runs in view. */
  const high = $derived.by(() => {
    const rows = Math.min(3, earlier.length + 1) * 25;
    const n = Math.min(2, shown.length);
    return Math.max(96, Math.min(210, Math.floor((room - 21 - (earlier.length ? rows : 0)) / n - 32)));
  });
  const main = $derived(runner.charts[0]?.lines[0]);
  const last = (lines: Curve[]) => {
    // One that printed under other names has an end, too.
    const l = lines.find((l) => l.name === main?.name) ?? lines[0];
    return l?.lost !== undefined ? "nan" : num(l?.points.at(-1)?.[1], l?.unit);
  };
  /** How each run ended, with as many digits as the longest of them: then they stand under each other. */
  const ends = $derived.by(() => {
    const all = [last(runner.charts.flatMap((c) => c.lines)), ...earlier.map((b) => last(b.lines))];
    const most = Math.max(...all.map((t) => /^.?\d+\.(\d+)$/.exec(t)?.[1].length ?? 0));
    return all.map((t) =>
      /^.?\d+(\.\d+)?$/.test(t) && most ? (+t.replace("−", "-")).toFixed(most).replace("-", "−") : t,
    );
  });
  /** The program as it was then, beside the file: a change can be taken back there. */
  async function program(at: number) {
    try {
      const path = s.path;
      const { program } = await api.get<{ program: string }>(
        `/run/${desk.ws!.id}/curves/${at}?path=${encodeURIComponent(path)}`,
      );
      compareWith(`run:${path}`, `${path.split("/").pop()}: that run and now`, {
        path,
        name: "Now",
        left: { label: `The run of ${ago(at)}`, text: program.slice(program.indexOf("\n") + 1) },
      });
    } catch (e) {
      fail(e);
    }
  }
</script>

<aside aria-label="Curves of what the program prints" bind:clientHeight={room}>
  {#each shown as c (c.title)}<Plot
      {high}
      chart={c}
      behind={behind?.lines}
      label={behind === earlier[0] ? "last time" : "then"}
    />{/each}
  {#if earlier.length}<div class="runs" role="list" onpointerleave={() => (over = null)}>
      <div class="run now" role="listitem">
        <i class="key" style:background="var(--c-1)"></i><span class="when">This run</span><span class="what cut">
          {mine?.change ?? ""}
        </span><b class="num">{ends[0]}</b>
      </div>
      {#each earlier.slice(0, 8) as b, i (b.at)}<div class={["run", { on: b === behind }]} role="listitem">
          <button
            class="pick"
            aria-label="Compare with the run of {ago(b.at)}"
            aria-pressed={b === behind}
            onpointerenter={() => (over = b.at)}
            onclick={() => (picked = b.at)}
          >
            <i class="key"></i><span class="when">{ago(b.at)}</span>
          </button><button class="what cut" onclick={() => program(b.at)} {@attach tip("Its program beside yours")}>
            {b.change ?? "the first run"}{b.change === "" ? "the same program" : ""}
          </button><b class="num">{ends[i + 1]}</b>
        </div>{/each}
    </div>{/if}
</aside>

<style>
  aside {
    display: flex;
    flex-direction: column;
    gap: 12px;
    min-height: 0;
    overflow: auto;
    overscroll-behavior: contain;
    padding: 9px 12px 12px;
  }
  .runs {
    margin: 0 -6px;
    color: var(--ink-3);
    font-size: 12px;
  }
  .run {
    display: flex;
    align-items: center;
    height: 25px;
    padding: 0 6px;
    border-radius: var(--r-1);
  }
  .run:not(.now):hover {
    background: var(--hover);
  }
  .key {
    flex: none;
    width: 12px;
    height: 2px;
    margin-right: 8px;
    border-radius: 1px;
    background: transparent;
  }
  .on .key {
    background: var(--ink-4);
  }
  .pick {
    display: flex;
    align-items: center;
    height: 100%;
  }
  .when {
    flex: none;
    width: 74px;
  }
  .now .when {
    color: var(--ink);
  }
  .what {
    flex: 1;
    min-width: 0;
    height: 100%;
    color: var(--ink-3);
    font: 400 11.5px/25px var(--mono);
    text-align: left;
  }
  button.what:hover {
    color: var(--ink);
    text-decoration: underline;
    text-decoration-color: var(--line-3);
    text-underline-offset: 3px;
  }
  b {
    flex: none;
    padding-left: 10px;
    color: var(--ink-3);
    font: 400 11.5px/1 var(--mono);
  }
  .now b,
  .on b {
    color: var(--ink);
  }
</style>

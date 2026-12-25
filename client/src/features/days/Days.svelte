<script lang="ts">
  // Every day with something in it, newest first, week by week. Each thing leads back to where it was done.
  import { tick } from "svelte";
  import { days, morning, type Day, type Days } from "../../../../shared/days";
  import { api } from "../../core/api";
  import { roadmap } from "../../core/atlas.svelte";
  import { go, route } from "../../core/router.svelte";
  import { fail } from "../../core/toast.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import { tip } from "../../ui/tip";
  import Station from "../topic/Station.svelte";
  import { entries, named, pathOf, stateOf, sum } from "./tell";
  void roadmap.load();
  const today = morning();
  /** Weeks begin on Monday. */
  const monday = (at: number) => days(at, -((new Date(at).getDay() + 6) % 7));
  const WEEKS = 6;
  let from = $state(days(monday(today), -7 * (WEEKS - 1)));
  let all = $state.raw<Day[] | null>(null);
  let first = $state<number>();
  let error = $state("");
  let busy = $state(false);
  let page = $state<HTMLElement>();
  async function load() {
    busy = true;
    try {
      const r = await api.get<Days>(`/days?from=${from}`);
      all = r.days;
      first = r.first;
      error = "";
    } catch (e: any) {
      error = e.message;
    } finally {
      busy = false;
    }
  }
  async function begin() {
    const at = Number(route.query.get("at"));
    if (at && at < from) from = monday(at);
    await load();
    await tick();
    if (at) page?.querySelector(`[data-day="${at}"]`)?.scrollIntoView({ block: "center" });
  }
  void begin();
  const weeks = $derived.by(() => {
    const out: { at: number; days: Day[] }[] = [];
    for (const d of all ?? []) {
      const at = monday(d.at);
      if (out.at(-1)?.at !== at) out.push({ at, days: [] });
      out.at(-1)!.days.push(d);
    }
    return out;
  });
  const short = (at: number) => new Date(at).toLocaleDateString("en-GB", { day: "numeric", month: "long" });
  const called = (at: number) =>
    at === monday(today)
      ? "This week"
      : at === days(monday(today), -7)
        ? "Last week"
        : `${new Date(at).getDate()}${new Date(at).getMonth() === new Date(days(at, 6)).getMonth() ? "" : " " + new Date(at).toLocaleDateString("en-GB", { month: "long" })} to ${short(days(at, 6))}`;
  const when = (at: number) => (at === today ? "Today" : at === days(today, -1) ? "Yesterday" : named(at));
  const to = (at: number) =>
    page?.querySelector(`[data-day="${at}"]`)?.scrollIntoView({ block: "center", behavior: "smooth" });
</script>

<div class="days" bind:this={page}>
  <article>
    <h1>Your days</h1>
    {#if all?.length}
      <p class="sum">{first ? `Since ${short(first)}: ` : ""}{sum(all).replace(/^./, (c) => c.toLowerCase())}</p>
      {#each weeks as w (w.at)}<section aria-label={called(w.at)}>
          <h2 class="label">{called(w.at)}</h2>
          <ol class="week">
            {#each { length: 7 }, i}{const at = $derived(days(w.at, i))}{const d = $derived(
                w.days.find((x) => x.at === at),
              )}
              <li data-path={pathOf(d)} class={{ off: pathOf(d) === "none", ahead: at > today }}>
                <button disabled={!d} onclick={() => to(at)} {@attach tip(d ? sum([d]) : "")} aria-label={named(at)}>
                  <Station state={stateOf(d)} size={14} ground="var(--surface)" /><span>{named(at, "short")}</span>
                </button>
              </li>{/each}
          </ol>
          {#each w.days as d (d.at)}<div class="day" data-day={d.at}>
              <h3>{when(d.at)}<small>{short(d.at)}</small></h3>
              <ul>
                {#each entries(d) as e (e.key)}<li data-path={e.path ?? "none"}>
                    <button onclick={() => void Promise.resolve(e.open()).catch(fail)}>
                      {#if e.done}<Station state="known" size={14} ground="var(--surface)" />{:else}<e.icon
                          size={14}
                          strokeWidth={1.75}
                        />{/if}<span class="cut">
                        {e.verb} <b>{e.title}</b>{e.after ? " " + e.after : ""}
                      </span>{#if e.note}<small class="cut">{e.note}</small>{/if}
                    </button>
                  </li>{/each}
              </ul>
            </div>{/each}
        </section>{/each}
      {#if first && first < from}<Button
          look="line"
          {busy}
          onclick={() => {
            from = days(from, -7 * WEEKS);
            void load();
          }}
        >
          Earlier
        </Button>{/if}
    {:else if error}<p class="sum" role="alert">Your days did not load. {error}</p>
      <Button onclick={load}>Try again</Button>
    {:else if all}<Blank title="Nothing here yet">
        What you read, solve, watch and write appears here, day by day, and leads back to where you did it.
        {#snippet action()}<Button look="solid" onclick={() => go("/")}>Begin with something</Button>{/snippet}
      </Blank>{/if}
  </article>
</div>

<style>
  .days {
    height: 100%;
    overflow: hidden auto;
    background: var(--surface);
    container-type: inline-size;
  }
  article {
    width: min(720px, 100% - 48px);
    margin: 0 auto;
    padding: clamp(28px, 7cqw, 72px) 0 96px;
  }
  h1 {
    font: var(--t-title);
    letter-spacing: -0.026em;
  }
  .sum {
    margin: 8px 0 0;
    color: var(--ink-3);
    font: 400 14.5px/1.55 var(--sans);
  }
  section {
    margin-top: 44px;
  }
  .week {
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr)) auto;
    margin: 14px 0 10px;
  }
  .week li {
    position: relative;
  }
  .week li:not(:last-child)::before {
    content: "";
    position: absolute;
    left: 7px;
    right: -7px;
    top: 6px;
    height: 2px;
    background: var(--line-2);
  }
  .week .off {
    --path: var(--ink-4);
  }
  .week .ahead {
    opacity: 0.4;
  }
  .week button {
    position: relative;
    display: grid;
    justify-items: start;
    gap: 7px;
    color: var(--ink-4);
    font: 450 12px/1.3 var(--sans);
  }
  .week button:not(:disabled):hover {
    color: var(--ink);
  }
  .day {
    display: grid;
    grid-template-columns: 132px minmax(0, 1fr);
    gap: 4px 20px;
    padding: 14px 0;
    border-top: 1px solid var(--line);
  }
  .day h3 {
    display: grid;
    align-content: start;
    gap: 1px;
    padding-top: 5px;
    color: var(--ink);
    font: 550 13.5px/1.5 var(--sans);
  }
  .day h3 small {
    color: var(--ink-4);
    font: 400 12.5px/1.4 var(--sans);
  }
  .day li button {
    display: flex;
    align-items: center;
    gap: 11px;
    width: calc(100% + 16px);
    min-height: 30px;
    margin: 0 -8px;
    padding: 4px 8px;
    border-radius: var(--r-2);
    color: var(--ink-3);
    font: 400 13.5px/1.5 var(--sans);
    text-align: left;
  }
  .day li button:hover {
    background: var(--hover);
  }
  .day b {
    color: var(--ink);
    font-weight: 500;
  }
  .day li :global(svg) {
    flex: none;
  }
  .day li button > :global(svg:not([data-path])) {
    color: var(--ink-4);
  }
  .day li small {
    flex: none;
    max-width: 42%;
    margin-left: auto;
    color: var(--ink-4);
    font: 400 12.5px/1.4 var(--sans);
  }
  @container (width < 560px) {
    .day {
      grid-template-columns: minmax(0, 1fr);
    }
    .day h3 {
      grid-auto-flow: column;
      justify-content: start;
      gap: 8px;
      align-items: baseline;
    }
  }
</style>

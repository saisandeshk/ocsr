<script lang="ts">
  // The last seven days as seven stops of one line, today at its end. Shown once there is something to show.
  import { days, morning, type Day, type Days } from "../../../../shared/days";
  import { api } from "../../core/api";
  import { on } from "../../core/events.svelte";
  import { go } from "../../core/router.svelte";
  import { tip } from "../../ui/tip";
  import Station from "../topic/Station.svelte";
  import { named, pathOf, stateOf, sum } from "./tell";
  let all = $state.raw<Day[]>([]);
  let today = $state(morning());
  const load = () =>
    api.get<Days>("/days").then(
      (r) => {
        today = morning();
        all = r.days;
      },
      () => {}, // the page is whole without it
    );
  void load();
  $effect(() => {
    const off = [on("progress", load), on("reconnected", load)];
    return () => off.forEach((f) => f());
  });
  const stops = $derived(
    Array.from({ length: 7 }, (_, i) => {
      const at = days(today, i - 6);
      const day = all.find((d) => d.at === at);
      return { at, day, path: pathOf(day) };
    }),
  );
  const said = $derived(sum(all));
</script>

{#if said}<section aria-label="The last seven days">
    <h2 class="label">
      The last seven days<button onclick={() => go("/days")}>All days</button>
    </h2>
    <ol>
      {#each stops as s, i (s.at)}<li data-path={s.path} class={{ off: s.path === "none" }}>
          <button
            aria-label="{i === 6 ? 'Today' : named(s.at)}: {s.day ? sum([s.day]) : 'nothing'}"
            {@attach tip(s.day ? sum([s.day]) : "")}
            onclick={() => go("/days?at=" + s.at)}
          >
            <Station state={stateOf(s.day)} size={16} ground="var(--bg)" /><span class={{ now: i === 6 }}>
              {i === 6 ? "Today" : named(s.at, "short")}
            </span>
          </button>
        </li>{/each}
    </ol>
    <p>{said}</p>
  </section>{/if}

<style>
  h2 {
    display: flex;
    justify-content: space-between;
    margin-bottom: 6px;
  }
  h2 button {
    margin: -6px;
    padding: 6px;
    font: inherit;
    letter-spacing: inherit;
    text-transform: inherit;
    color: var(--ink-4);
  }
  h2 button:hover {
    color: var(--ink);
  }
  ol {
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr)) auto;
    margin-top: 14px;
  }
  li {
    position: relative;
  }
  li:not(:last-child)::before {
    content: "";
    position: absolute;
    left: 7px;
    right: -7px;
    top: 7px;
    height: 2px;
    background: var(--line-2);
  }
  li.off {
    --path: var(--ink-4);
  }
  li button {
    position: relative;
    display: grid;
    justify-items: start;
    gap: 8px;
    color: var(--ink-4);
    font: 450 12.5px/1.3 var(--sans);
  }
  li button:hover {
    color: var(--ink);
  }
  .now {
    color: var(--ink-2);
  }
  p {
    margin-top: 12px;
    color: var(--ink-3);
    font: 400 13.5px/1.5 var(--sans);
  }
</style>

<script lang="ts">
  // On the front page: the courses that are under way, each with the lesson that comes next. As long as there are few, some to begin.
  import { many } from "../../../../shared/progress";
  import { roadmap } from "../../core/atlas.svelte";
  import { go } from "../../core/router.svelte";
  import Ring from "../../ui/Ring.svelte";
  import { goal } from "../map/goal.svelte";
  import { goOn, shelf, type Row } from "./shelf.svelte";
  let {
    topic,
  }: {
    /** The station where the reader was last: courses that pass there are closer. */ topic?: string;
  } = $props();
  const FEW = 3;
  const MOST = 4;
  const begun = $derived(shelf.begun.filter((r) => r.route !== goal.route).slice(0, MOST));
  const others = $derived.by(() => {
    const near = new Set(roadmap.topic(topic)?.parts.map((p) => p.course));
    return shelf.courses
      .filter((r) => !r.last && !r.done)
      .sort((a, b) => Number(near.has(b.route.id)) - Number(near.has(a.route.id)));
  });
  const rows = $derived<Row[]>([...begun, ...others.slice(0, Math.max(0, FEW - begun.length))]);
</script>

{#if rows.length}<section aria-label="Your courses">
    <h2 class="label">
      <span>Your courses</span><button data-keys="Alt+U" onclick={() => go("/courses")}>All courses</button>
    </h2>
    {#each rows as r (r.route.id)}<button class="entry" data-path={r.route.path} data-quick onclick={() => goOn(r)}>
        <Ring share={r.done / r.all} /><b class="cut">{r.route.title}</b>{#if r.last && r.now}<span class="now cut">
            {r.now.at.no ?? ""}
            {r.now.at.title}
          </span>{/if}<small class="num">{r.done || r.last ? `${r.done} of ${r.all}` : many(r.all, "lesson")}</small>
      </button>{/each}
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
  .entry > :global(svg) {
    margin: 0 1px;
  }
  .entry b {
    flex: 0 1 auto;
    min-width: 0;
  }
  .now {
    flex: 1 1 0;
    min-width: 0;
    color: var(--ink-3);
  }
  small {
    white-space: nowrap;
  }
</style>

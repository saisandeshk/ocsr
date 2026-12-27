<script lang="ts">
  // Under the lessons of a part of a course: what there is to practise it with, and the stations of the map where all the rest of it is.
  import { Check } from "@lucide/svelte";
  import type { RouteStage } from "../../../../shared/types";
  import { nameOf } from "../../../../shared/labs";
  import { roadmap, standingOf } from "../../core/atlas.svelte";
  import { desk } from "../../core/desk.svelte";
  import { go } from "../../core/router.svelte";
  import { tip } from "../../ui/tip";
  import { labs } from "../labs/labs.svelte";
  import { openDoc } from "../search/open";
  import Station from "../topic/Station.svelte";
  import { doneIn, gym, nextIn } from "./gym.svelte";
  let { stage, course }: { stage: RouteStage; course: string } = $props();
  const own = $derived(labs.forPart(course, Number(stage.no)));
  const sets = $derived(gym.forPart(stage));
  const stations = $derived(
    [...new Set(stage.steps.map((s) => s.topic))].flatMap((id) => roadmap.topic(id) ?? []).slice(0, 5),
  );
  const see = (id: string, title: string) =>
    desk.ws ? desk.add({ kind: "topic", ref: id, title }) : go("/topic/" + id);
</script>

{#if own.length || sets.length || stations.length}<dl class="part">
    {#if own.length}<dt class="label">{own.length > 1 ? "Labs" : "Lab"}</dt>
      <dd>
        {#each own as x (x.ref)}<button class="set" onclick={() => void openDoc(x.ref)}>
            <span class="num">{nameOf(x.id).split(" ").pop()}</span>{x.title}{#if labs.passed(x.ref)}<Check
                size={13}
                strokeWidth={2.25}
              />{/if}
          </button>{/each}
      </dd>{/if}
    {#if sets.length}<dt class="label">Practise it</dt>
      <dd>
        {#each sets as s (s.id)}{const n = $derived(doneIn(s)),
            next = $derived(nextIn(s))}<button
            class="set"
            onclick={() => void gym.open(next ?? s.items[0])}
            {@attach tip(next ? next.title : "All of them are done")}
          >
            {s.title}<span class="num">
              {n ? `${n} of ` : ""}{s.items.length}
            </span>{#if n === s.items.length}<Check size={13} strokeWidth={2.25} />{/if}
          </button>{/each}
      </dd>{/if}
    {#if stations.length}<dt class="label">On the map</dt>
      <dd>
        {#each stations as t (t.id)}<button class="at" data-path={t.paths[0]} onclick={() => see(t.id, t.title)}>
            <Station state={standingOf(t.id).state} size={13} ground="var(--surface)" />{t.title}
          </button>{/each}
      </dd>{/if}
  </dl>{/if}

<style>
  .part {
    display: grid;
    grid-template-columns: max-content minmax(0, 1fr);
    align-items: baseline;
    gap: 8px 14px;
    margin: 12px 0 10px;
  }
  dd {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin: 0;
  }
  button {
    display: flex;
    align-items: center;
    gap: 7px;
    min-height: 26px;
    border-radius: var(--r-2);
    color: var(--ink-2);
    font: 450 13px/1.4 var(--sans);
    text-align: left;
  }
  button:hover {
    color: var(--ink);
  }
  .set {
    padding: 2px 9px;
    border: 1px solid var(--line-2);
  }
  .set:hover {
    border-color: var(--path);
  }
  .set :global(svg) {
    flex: none;
    color: var(--path);
  }
  .at {
    margin-right: 10px;
    color: var(--ink-3);
  }
  .at:hover {
    text-decoration: underline;
    text-underline-offset: 3px;
  }
  .at :global(svg) {
    flex: none;
  }
  @container (width < 560px) {
    .part {
      grid-template-columns: minmax(0, 1fr);
      gap: 4px;
    }
    dd + dt {
      margin-top: 6px;
    }
  }
</style>

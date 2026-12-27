<script lang="ts">
  // On the front page: the route you are on, stage by stage, and the step that comes next. Or, for the first time here, the one to begin with.
  import { ArrowRight } from "@lucide/svelte";
  import type { State } from "../../../../shared/progress";
  import type { Route } from "../../../../shared/types";
  import { go } from "../../core/router.svelte";
  import { rankOf, inShort } from "../course/kinds";
  import Station from "../topic/Station.svelte";
  import { current, doneOn, isDone, isThrough, openStep, placesOf, verb } from "./route.svelte";
  import Said from "./Said.svelte";
  let { route: r, first = false }: { route: Route; first?: boolean } = $props();
  const now = $derived(current(r));
  const done = $derived(doneOn(r));
  const WIDE = 4;
  /** As many stages as there is room for, the one before this first. */
  const from = $derived(Math.max(0, Math.min((now?.stage ?? r.stages.length) - 1, r.stages.length - WIDE)));
  const stateOf = (i: number): State =>
    isThrough(r, i) ? "known" : i === now?.stage || r.stages[i].steps.some(isDone) ? "underway" : "new";
</script>

{#if first}<section aria-label="Where to begin" data-path={r.path}>
    <h2 class="label">
      <span>Or begin here</span><button class="aside" onclick={() => go("/map?goal")}>Choose a goal</button>
    </h2>
    <button class="step" data-quick onclick={() => go("/route/" + r.id)}>
      <span class="mark"><Station state="new" size={16} ground="var(--bg)" /></span><b>{r.title}</b>
      <span class="do">{r.text}</span>
    </button>
  </section>
{:else}<section aria-label="Your route" data-path={r.path}>
    <h2 class="label">
      <span class="on-it">
        On your route <button class="cut" onclick={() => go("/route/" + r.id)}>{r.title}</button>
      </span>{#if placesOf(r).length}<small>
          {done} of {placesOf(r).length}
        </small>{/if}
    </h2>
    {#if r.stages.length > 1}<ol class={{ more: from + WIDE < r.stages.length }}>
        {#each r.stages.slice(from, from + WIDE) as g, k (from + k)}{const i = $derived(from + k)}
          <li class={{ past: isThrough(r, i), on: i === now?.stage }}>
            <button onclick={() => go("/route/" + r.id)}>
              <Station state={stateOf(i)} size={16} ground="var(--bg)" /><span>{g.title}</span>
            </button>
          </li>{/each}
      </ol>{/if}
    {#if now}<button class="step" data-quick onclick={() => openStep(now)}>
        <span class="mark"><ArrowRight size={16} strokeWidth={1.75} /></span><b>{verb(now.at)}: {now.at.title}</b>
        <span class="do">
          {#if now.at.links}{[rankOf(now.at), inShort(now.at.links)]
              .filter(Boolean)
              .join(now.at.links[0]?.at ? ", " : ". ")}{:else}<Said text={now.at.do} plain />{/if}
        </span>
      </button>{:else if !r.stages.some((g) => g.steps.length)}<p>
        There is nothing in it yet. <button onclick={() => go("/follow/" + r.id)}>Put something in</button>
      </p>{:else}<p>
        You have been all the way. {#if r.own}<button onclick={() => go("/map?goal")}>
            Choose the next goal
          </button>{:else}<button onclick={() => go("/route/" + r.id)}>See where it goes from here</button>{/if}
      </p>{/if}
  </section>{/if}

<style>
  h2 {
    display: flex;
    justify-content: space-between;
    gap: 16px;
    margin-bottom: 6px;
  }
  h2 small {
    flex: none;
    font: inherit;
    letter-spacing: inherit;
  }
  .on-it {
    display: flex;
    gap: 1ch;
    min-width: 0;
    white-space: nowrap;
  }
  h2 button {
    margin: -6px;
    padding: 6px;
    font: inherit;
    letter-spacing: inherit;
    text-transform: inherit;
    color: var(--path);
  }
  h2 .aside {
    flex: none;
    color: var(--ink-4);
  }
  h2 .aside:hover {
    color: var(--ink);
  }
  h2 button:hover,
  p button:hover {
    text-decoration: underline;
    text-underline-offset: 3px;
  }
  ol {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    margin-top: 14px;
  }
  li {
    position: relative;
  }
  li::before {
    content: "";
    position: absolute;
    left: 0;
    right: 0;
    top: 7px;
    height: 2px;
    background: var(--path);
  }
  li:first-child::before {
    left: 7px;
  }
  li:last-child::before {
    display: none;
  }
  .more li:last-child::before {
    display: block;
    background: linear-gradient(90deg, var(--path) 30%, transparent);
  }
  li button {
    position: relative;
    display: grid;
    justify-items: start;
    align-content: start;
    gap: 9px;
    width: 100%;
    padding-right: 14px;
    color: var(--ink-3);
    font: 450 13px/1.36 var(--sans);
    text-align: left;
  }
  .past button {
    color: var(--ink-4);
  }
  .on button {
    color: var(--ink);
    font-weight: 550;
  }
  li button span {
    display: -webkit-box;
    overflow: hidden;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 3;
    line-clamp: 3;
    overflow-wrap: anywhere;
  }
  li button:hover {
    color: var(--ink);
  }
  .step {
    display: grid;
    grid-template-columns: 20px minmax(0, 1fr);
    gap: 2px 12px;
    width: calc(100% + 20px);
    margin: 14px -10px 0;
    padding: 11px 14px 12px 10px;
    border-radius: var(--r-3);
    text-align: left;
  }
  .step:hover {
    background: var(--hover);
  }
  h2 + .step {
    margin-top: 0;
  }
  .mark {
    display: grid;
    place-items: center;
    height: 20px;
    color: var(--path);
  }
  b {
    overflow-wrap: anywhere;
    color: var(--ink);
    font: 550 14px/1.45 var(--sans);
  }
  .do {
    grid-column: 2;
    color: var(--ink-3);
    font: 400 13.5px/1.55 var(--sans);
    text-wrap: pretty;
  }
  p {
    margin-top: 14px;
    color: var(--ink-2);
    font: 400 14px/1.5 var(--sans);
  }
  p button {
    color: var(--path);
  }
  @container (width < 480px) {
    ol {
      grid-template-columns: repeat(2, minmax(0, 1fr));
      row-gap: 16px;
    }
    li:nth-child(3)::before {
      left: 7px;
    }
    li:nth-child(2)::before {
      background: linear-gradient(90deg, var(--path) 30%, transparent);
    }
  }
</style>

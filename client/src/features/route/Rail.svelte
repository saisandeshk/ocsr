<script lang="ts">
  // The route you are on, stage by stage, with the steps of the stage you are in. The dot on the line marks what is in front of you.
  // In a course the labs stand below the lesson that opens them.
  import { tick } from "svelte";
  import { Check, ChevronRight, Milestone } from "@lucide/svelte";
  import { nameOf } from "../../../../shared/labs";
  import type { State } from "../../../../shared/progress";
  import type { LabInfo } from "../../../../shared/types";
  import { loadProgress, roadmap } from "../../core/atlas.svelte";
  import { desk } from "../../core/desk.svelte";
  import { tip } from "../../ui/tip";
  import { labs } from "../labs/labs.svelte";
  import Station from "../topic/Station.svelte";
  import {
    current,
    here,
    isDone,
    isThrough,
    openRoute,
    openStep,
    placeOf,
    placesOf,
    verb,
    type Place,
  } from "./route.svelte";
  void roadmap.load();
  void loadProgress();
  const r = $derived(here.route);
  const front = $derived(here.place);
  /** The lab in front, and where it stands: at its lesson. */
  const lab = $derived(desk.source?.kind === "lab" ? labs.of(desk.source.ref) : undefined);
  const spot = $derived(front ?? (r && lab?.lesson ? placeOf(r, { kind: "lesson", ref: lab.lesson }) : undefined));
  const now = $derived(spot ?? (r && current(r)));
  const isOpen = (i: number) => desk.ws?.folds?.["stage " + i] ?? i === now?.stage;
  const fold = (i: number) => desk.set({ folds: { ...desk.ws?.folds, ["stage " + i]: !isOpen(i) } });
  const stateOf = (i: number): State =>
    isThrough(r!, i) ? "known" : i === now?.stage || r!.stages[i].steps.some(isDone) ? "underway" : "new";
  let nav = $state<HTMLElement>();
  // Whoever goes on into the next stage finds it open, and the one before closed again.
  let last = -1;
  $effect(() => {
    const i = spot?.stage;
    if (i === undefined || i === last) return;
    const from = last;
    last = i;
    if (from >= 0) {
      const { ["stage " + i]: _, ["stage " + from]: __, ...rest } = desk.ws?.folds ?? {};
      desk.set({ folds: rest });
    }
    void tick().then(() => nav?.querySelector('[aria-current="true"]')?.scrollIntoView({ block: "nearest" }));
  });
  const open = (p: Place) => void openStep(p);

  function key(e: KeyboardEvent) {
    const row = (e.target as HTMLElement).closest<HTMLElement>("[data-row]");
    if (!row || e.ctrlKey || e.metaKey || e.altKey) return;
    const rows = [...nav!.querySelectorAll<HTMLElement>("[data-row]")];
    const i = rows.indexOf(row);
    const folded = row.getAttribute("aria-expanded");
    const step = (n: number) => rows[Math.max(0, Math.min(rows.length - 1, n))]?.focus();
    if (e.key === "ArrowDown") step(i + 1);
    else if (e.key === "ArrowUp") step(i - 1);
    else if (e.key === "Home") step(0);
    else if (e.key === "End") step(rows.length - 1);
    else if (e.key === "ArrowRight") {
      if (folded === "false") row.click();
      else step(i + 1);
    } else if (e.key === "ArrowLeft") {
      if (folded === "true") row.click();
      else step(rows.findLastIndex((x, k) => k < i && x.hasAttribute("aria-expanded")));
    } else return;
    e.preventDefault();
    e.stopPropagation();
  }
</script>

{#snippet task(x: LabInfo)}{const at = $derived(x === lab),
    did = $derived(labs.passed(x.ref))}<button
    class={["row", { did }]}
    data-row
    role="treeitem"
    aria-level={2}
    aria-selected={at}
    aria-current={at ? "true" : undefined}
    tabindex="-1"
    onclick={() => void labs.open(x.ref)}
  >
    <span class="two"><b>{nameOf(x.id)}</b> {x.title}</span>{#if did}<Check
        size={12}
        strokeWidth={2.25}
        aria-label="Done"
      />{/if}
  </button>{/snippet}
{#if r}<div class="rail" bind:this={nav} data-path={r.path}>
    <button
      class="line"
      onclick={() => openRoute(r)}
      {@attach tip(r.course ? "Show the whole course" : "Show the whole route")}
    >
      {#if r.own}<Milestone size={16} strokeWidth={1.75} />{:else}<span class="sign small">
          {roadmap.path(r.path)?.code}
        </span>{/if}<span class="cut">{r.title}</span>
    </button>
    <ol role="tree" tabindex="-1" aria-label={r.title} onkeydown={key}>
      {#each r.stages as g, i (i)}{const wide = $derived(isOpen(i)),
          n = $derived(g.steps.filter(isDone).length)}
        <li role="none">
          <button
            class={["stop", { wide, on: i === now?.stage }]}
            data-row
            role="treeitem"
            aria-level={1}
            aria-selected={false}
            aria-expanded={wide}
            tabindex={i === (now?.stage ?? 0) ? 0 : -1}
            onclick={() => fold(i)}
          >
            <span class="dot"><Station state={stateOf(i)} size={i === now?.stage ? 16 : 12} /></span><span class="cut">
              {#if g.no}<i>{g.no}</i>{/if}
              {g.title}
            </span><small>
              {n === g.steps.length ? "" : n ? `${n}/${g.steps.length}` : g.steps.length}
            </small><ChevronRight size={12} />
          </button>
          {#if wide}<div class="steps">
              {#each placesOf(r).filter((p) => p.stage === i) as p (p.at.key)}{const at = $derived(p === front),
                  did = $derived(isDone(p.at))}<button
                  class={["row", { did }]}
                  data-row
                  role="treeitem"
                  aria-level={2}
                  aria-selected={at}
                  aria-current={at ? "true" : undefined}
                  tabindex="-1"
                  onclick={() => open(p)}
                >
                  <span class="two"><i>{r.own || r.course ? p.at.no : verb(p.at)}</i> {p.at.title}</span>{#if did}<Check
                      size={12}
                      strokeWidth={2.25}
                      aria-label="Done"
                    />{/if}
                </button>{#if r.course && p.at.ref}{#each labs.forLesson(p.at.ref) as x (x.ref)}{@render task(
                      x,
                    )}{/each}{/if}{/each}
            </div>{/if}
        </li>{/each}
    </ol>
  </div>{/if}

<style>
  .rail {
    min-height: 100%;
    padding-bottom: 28px;
  }
  button {
    display: flex;
    align-items: center;
    width: 100%;
    min-width: 0;
  }
  button:focus-visible {
    outline-offset: -2px;
  }
  .line {
    position: sticky;
    z-index: 4;
    top: 0;
    gap: 10px;
    height: var(--h-tabs);
    padding: 0 12px 0 11px;
    border-bottom: 1px solid var(--line);
    background: var(--bg);
    color: var(--ink-3);
    font: var(--t-control);
  }
  .line:hover {
    color: var(--ink);
  }
  .line > :global(svg) {
    flex: none;
    color: var(--path);
  }
  ol {
    outline: none;
    padding-top: 7px;
  }
  li {
    position: relative;
  }
  li::before {
    content: "";
    position: absolute;
    left: 18px;
    top: 0;
    bottom: 0;
    width: 2px;
    background: var(--path);
  }
  li:first-child::before {
    top: 17px;
  }
  li:last-child::before {
    bottom: 17px;
  }
  li:last-child:has(.steps)::before {
    bottom: 26px;
  }
  .stop {
    position: relative;
    gap: 9px;
    height: 34px;
    padding: 0 12px 0 11px;
    color: var(--ink-3);
    font: 450 13px/1 var(--sans);
  }
  .stop .cut {
    flex: 1;
    line-height: 1.35;
    text-align: left;
  }
  .stop:hover {
    color: var(--ink);
  }
  .on {
    color: var(--ink);
    font: 600 14px/1 var(--sans);
    letter-spacing: -0.012em;
  }
  .stop > :global(svg) {
    flex: none;
    margin-right: -3px;
    color: var(--ink-4);
    transition: rotate var(--fast);
  }
  .wide > :global(svg) {
    rotate: 90deg;
  }
  .dot {
    display: grid;
    place-items: center;
    flex: none;
    width: 16px;
  }
  small {
    color: var(--ink-4);
    font: 400 11px/1 var(--mono);
  }
  .steps {
    padding: 2px 6px 12px 28px;
  }
  .row {
    position: relative;
    gap: 8px;
    padding: 5px 8px;
    border-radius: var(--r-2);
    color: var(--ink-2);
    font: 400 13px/1.36 var(--sans);
  }
  .row:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .two {
    display: -webkit-box;
    flex: 1;
    min-width: 0;
    overflow: hidden;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 3;
    line-clamp: 3;
    overflow-wrap: anywhere;
    text-align: left;
    text-wrap: pretty;
  }
  i {
    color: var(--ink-4);
    font-style: normal;
  }
  b {
    color: var(--path-strong);
    font-weight: 500;
  }
  .did {
    color: var(--ink-4);
  }
  .did > :global(svg) {
    flex: none;
    color: var(--path);
  }
  [aria-current="true"],
  [aria-current="true"]:hover {
    background: var(--path-soft);
    color: var(--ink);
  }
  [aria-current="true"] i {
    color: var(--path-strong);
  }
  [aria-current="true"]::before {
    content: "";
    position: absolute;
    left: -14px;
    top: 50%;
    width: 10px;
    height: 10px;
    margin-top: -5px;
    border: 2.5px solid var(--path);
    border-radius: 50%;
    background: var(--ink);
    box-shadow: 0 0 0 3px var(--bg);
  }
</style>

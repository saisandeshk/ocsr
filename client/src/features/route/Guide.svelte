<script lang="ts">
  // Above what is being read on a route: what to do with it, and the way on. It stays while one reads, so it can be folded to a line.
  import { ArrowRight, Check, ChevronDown, ChevronRight } from "@lucide/svelte";
  import { desk } from "../../core/desk.svelte";
  import Button from "../../ui/Button.svelte";
  import { tip } from "../../ui/tip";
  import Links from "../course/Links.svelte";
  import Station from "../topic/Station.svelte";
  import { after, current, goOn, here, isDone, isThrough, openRoute, openStep, verb } from "./route.svelte";
  import Said from "./Said.svelte";
  const r = $derived(here.route);
  const p = $derived(here.place);
  const next = $derived(r && (p ? after(p) : current(r)));
  const did = $derived(!!p && isDone(p.at));
  const reads = $derived(p?.at.kind === "lesson" || p?.at.kind === "link");
  const stage = $derived(p && p.route.stages[p.stage]);
  const through = $derived(!!p && isThrough(p.route, p.stage));
  /** On a route of one's own there is nothing to say about a step with one link but its name. */
  const bare = $derived(!!r?.own && (p?.at.links?.length ?? 0) < 2);
  const folded = $derived(bare || desk.ws?.folds?.guide === false);
  const fold = () => desk.set({ folds: { ...desk.ws?.folds, guide: folded } });
</script>

{#if r && p && stage}<section class={["guide", { folded }]} data-path={r.path} aria-label="Your route">
    <button class="where" onclick={() => openRoute(r)} {@attach tip("Show the whole route")}>
      <Station state={did ? "known" : "underway"} size={14} ground="var(--bg)" /><span class="cut">
        {r.own ? p.at.title : stage.title}
      </span><small class="cut">{r.own ? `${stage.title}, ` : ""}{p.step + 1} of {stage.steps.length}</small>
    </button>
    <div class="go">
      {#if did || reads}<Button size="s" look={did ? "path" : "line"} onclick={(e) => e.detail < 2 && goOn(p)}>
          {did ? "Go on" : "Done, go on"}<ArrowRight size={13} strokeWidth={1.75} />
        </Button>{:else if next}<Button
          size="s"
          look="quiet"
          icon={ArrowRight}
          label="Go on without it, to: {next.at.title}"
          onclick={() => goOn(p)}
        />{/if}
      {#if !bare}<button
          class="fold"
          aria-expanded={!folded}
          aria-label={folded ? "Show what to do" : "Fold away what to do"}
          onclick={fold}
        >
          <ChevronDown size={14} strokeWidth={1.75} />
        </button>{/if}
    </div>
    {#if folded}{:else if r.own}<div class="links"><Links place={p} front={here.link} most={7} /></div>{:else}<p>
        {#if through}<b>You have made: {stage.gives[0].toLowerCase() + stage.gives.slice(1)}.</b>{:else}<Said
            text={p.at.do}
          />{/if}
      </p>{/if}
  </section>
{:else if r && next}<section class="guide folded" data-path={r.path} aria-label="Your route">
    <div class="text">
      <button class="where" onclick={() => openStep(next)}>
        <Station state="new" size={14} ground="var(--bg)" /><span class="cut">
          Next on your route: {verb(next.at).toLowerCase()}
          {next.at.title}
        </span><ChevronRight size={13} strokeWidth={1.75} />
      </button>
    </div>
  </section>{:else if r}<section class="guide folded" data-path={r.path} aria-label="Your route">
    <button class="where" onclick={() => openRoute(r)}>
      <Check size={14} strokeWidth={2} /><span class="cut">You have been all the way on {r.title}</span>
    </button>
  </section>{/if}

<style>
  .guide {
    container-type: inline-size;
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    align-items: center;
    gap: 0 12px;
    flex: none;
    padding: 5px 6px 12px 14px;
    border-bottom: 1px solid var(--line);
    box-shadow: inset 2px 0 var(--path);
    background: var(--bg);
  }
  .folded {
    padding-block: 4px;
  }
  .where {
    display: flex;
    align-items: center;
    justify-self: start;
    gap: 9px;
    max-width: 100%;
    height: 26px;
    color: var(--ink-3);
    font: 500 12.5px/1 var(--sans);
  }
  .where .cut {
    line-height: 1.4;
  }
  .where:hover {
    color: var(--ink);
  }
  .where :global(svg) {
    flex: none;
  }
  .where small {
    flex: 0 1 auto;
    line-height: 1.5;
    color: var(--ink-4);
    font: var(--t-label);
  }
  p {
    grid-column: 1 / -1;
    max-width: 78ch;
    margin: 3px 26px 0 23px;
    color: var(--ink-2);
    font: 400 13.5px/1.55 var(--sans);
    text-wrap: pretty;
  }
  b {
    color: var(--ink);
    font-weight: 500;
  }
  .links {
    grid-column: 1 / -1;
    margin: 4px 26px 0 15px;
  }
  /* In a narrow pane the name of the stage needs the room. */
  @container (width < 300px) {
    .where small {
      display: none;
    }
  }
  .go {
    display: flex;
    align-items: center;
    gap: 2px;
  }
  .fold {
    display: grid;
    place-items: center;
    width: 26px;
    height: 26px;
    border-radius: var(--r-2);
    color: var(--ink-4);
  }
  .fold:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .fold :global(svg) {
    rotate: 180deg;
    transition: rotate var(--fast);
  }
  .folded .fold :global(svg) {
    rotate: 0deg;
  }
</style>

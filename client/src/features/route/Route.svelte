<script lang="ts">
  // A route from its beginning to its end: the stages along one line, what to do in each, and what one has made then. A course is one as
  // well: its parts are the stages, and each lesson says in one line what it is about.
  import { ArrowRight, ArrowUpRight, BookMarked, Check, ChevronRight, Circle, Flag, Milestone } from "@lucide/svelte";
  import { many, type State } from "../../../../shared/progress";
  import type { Route } from "../../../../shared/types";
  import { roadmap } from "../../core/atlas.svelte";
  import { desk, openLink } from "../../core/desk.svelte";
  import { go } from "../../core/router.svelte";
  import Button from "../../ui/Button.svelte";
  import { tip } from "../../ui/tip";
  import { fail, toast } from "../../core/toast.svelte";
  import { siteOf } from "../course/course.svelte";
  import Links from "../course/Links.svelte";
  import Own from "../course/Own.svelte";
  import { room, tells } from "../course/kinds";
  import Part from "../gym/Part.svelte";
  import { goal } from "../map/goal.svelte";
  import { known, linesOf } from "../shelf/lines";
  import Station from "../topic/Station.svelte";
  import { openThing } from "../topic/topic";
  import {
    current,
    doneOn,
    finish,
    isDone,
    isThrough,
    openedAt,
    openIt,
    openStep,
    placesOf,
    routeOf,
    verb,
    type Place,
  } from "./route.svelte";
  import Said from "./Said.svelte";
  let { route: r, page = $bindable() }: { route: Route; page?: HTMLElement } = $props();
  const places = $derived(placesOf(r));
  const now = $derived(current(r));
  const done = $derived(doneOn(r));
  const begun = $derived(places.some(openedAt));
  // The stage to go on in lies open. The reader decides about the others.
  let folds = $state<Record<number, boolean>>({});
  const isOpen = (i: number) => folds[i] ?? i === now?.stage;
  const stateOf = (i: number): State =>
    isThrough(r, i)
      ? "known"
      : i === now?.stage && begun
        ? "underway"
        : r.stages[i].steps.some(isDone)
          ? "underway"
          : "new";
  const numbered = $derived(!!(r.own || r.course));
  const one = $derived(r.course ? "lesson" : "step");
  // svelte-ignore state_referenced_locally
  let lines = $state.raw(known(r.id));
  $effect(() => {
    if (r.course)
      void linesOf(r.id).then(
        (l) => (lines = l),
        () => {}, // the lessons are there without it
      );
  });
  /** A page of the course that is no lesson: what it is about, or an appendix. */
  const look = (x: { ref: string; title: string }) => {
    const page = { kind: "lesson" as const, ref: x.ref, title: x.title };
    return desk.ws ? openThing(page) : openIt(r, page);
  };
  const start = (p: Place) => {
    // Several courses can be under way at once, and none of them has to be the goal.
    if (r.course) return void openStep(p);
    const was = goal.id;
    goal.choose("route/" + r.id);
    if (was && was !== goal.id)
      toast(`Your goal is ${r.title} now`, { action: { label: "Undo", run: () => goal.choose(was) } });
    void openStep(p);
  };
  // Where one can go from its end. The first route asks which of its stages was the best.
  const asks = $derived(r.stages.some((g) => g.onto));
  const onward = $derived(
    (asks ? [...new Set(r.stages.flatMap((g) => g.onto ?? []))] : r.then).flatMap((id) => {
      const to = routeOf(id);
      const from = r.stages.filter((g) => g.onto?.includes(id)).map((g) => g.title);
      return to ? [{ from: from.map((t) => `“${t}”`).join(" or "), to }] : [];
    }),
  );
  const see = (id: string) => go("/route/" + id);
  // Behind a stage the next one comes into view, with what was made just above it.
  let list = $state<HTMLElement>();
  const stage = $derived(now?.stage); // A tick on another step of it moves nothing.
  $effect(() => {
    const at = stage;
    if (at === undefined) return void page?.scrollTo({ top: 0 }); // At its end the page begins with that.
    if (!at || !desk.ws) return;
    requestAnimationFrame(() => list?.children[at - 1]?.scrollIntoView({ block: "start" }));
  });
</script>

{#snippet onwards()}{#if onward.length}<ul class="onward">
      {#each onward as o (o.to.id)}<li data-path={o.to.path}>
          <button class="entry" onclick={() => see(o.to.id)}>
            <span class="sign small">{roadmap.path(o.to.path)?.code}</span><b class="cut">{o.to.title}</b>
            {#if o.from}<small>if it was {o.from}</small>{/if}
          </button>
        </li>{/each}{#if !now}<li>
          <button class="entry" onclick={() => go("/map?goal")}>
            <Flag size={16} strokeWidth={1.75} /><b class="cut">Something else</b><small>All routes and lines</small>
          </button>
        </li>{/if}
    </ul>{/if}{/snippet}
<div bind:this={page} class="page" data-path={r.path} tabindex="-1">
  <article>
    <header>
      <p class="eyebrow">
        {#if r.own}<Milestone size={15} strokeWidth={1.75} />{#if r.own.url}<button
              onclick={() => void openLink(r.own!.url!).catch(fail)}
              {@attach tip("Open the page of the course")}
            >
              {siteOf(r.own.url)}<ArrowUpRight size={13} strokeWidth={1.75} />
            </button>{:else}<span>Your own route</span>{/if}{:else if r.course}<button onclick={() => go("/courses")}>
            <span class="sign small">{roadmap.path(r.path)?.code}</span>Course
          </button>{:else}<button onclick={() => go(`/map?way=route/${r.id}`)} {@attach tip("Show it on the map")}>
            <span class="sign small">{roadmap.path(r.path)?.code}</span>Route
          </button>{/if}{#if places.length && (done || r.stages.length > 1 || !r.own)}<i></i><span>
            {done
              ? `${done} of ${many(places.length, one)} ${r.course ? "read" : "done"}`
              : (r.stages.length > 1 ? many(r.stages.length, r.course ? "part" : "stage") + ", " : "") +
                many(places.length, one)}
          </span>{/if}
      </p>
      <h1>{r.title}</h1>
      <p class="scope">
        {#if r.course}<Said text={r.text} />{:else}{places.length
            ? r.text
            : "There is nothing in it yet. Whatever you have open can be added to it, or a link."}{/if}
      </p>
      {#if !now && places.length}<div class="whole">
          <p>
            <Check size={17} strokeWidth={2} />{r.course ? "You have read all of it." : "You have been all the way."}
          </p>
          {#if !numbered}<h2>{asks ? "What did you not want to stop doing?" : "Where to go from here"}</h2>{/if}
          {@render onwards()}
        </div>{/if}
      <div class="do">
        {#if now}<Button
            look="path"
            size="l"
            class="next"
            keys="Alt+G"
            label={begun ? "Go on" : "Start"}
            onclick={() => start(now)}
          >
            <span>{begun ? "Go on" : "Start"}</span><small class="cut">
              {r.course ? now.at.no : verb(now.at) + ":"}
              {now.at.title}
            </small><ArrowRight size={16} strokeWidth={2} />
          </Button>{#if goal.route === r}<Button look="quiet" size="l" onclick={() => go("/map?goal")}>
              Another goal
            </Button>{/if}{:else if r.own}<Button
            look={places.length ? "line" : "path"}
            size="l"
            onclick={() => go(places.length ? "/map?goal" : "/follow/" + r.id)}
          >
            {places.length ? "Choose the next goal" : "Put something in"}
          </Button>{/if}{#if r.own}<Own
            route={r}
          />{/if}{#if r.course}{#each r.course.more.slice(0, 1) as x (x.ref)}<Button
              look="quiet"
              size="l"
              onclick={() => look(x)}
            >
              {x.title}
            </Button>{/each}{/if}
      </div>
    </header>
    <ol
      class={["line", { course: r.course }]}
      bind:this={list}
      style:--no={numbered ? room(places.map((p) => p.at)) : undefined}
    >
      {#each r.stages as g, i (i)}{const open = $derived(isOpen(i)),
          through = $derived(isThrough(r, i)),
          n = $derived(g.steps.filter(isDone).length)}
        <li class={["stage", { open, through }]}>
          <span class="dot"><Station state={stateOf(i)} size={18} ground="var(--surface)" /></span>
          <button class="head" aria-expanded={open} onclick={() => (folds[i] = !open)}>
            <h2>
              {#if g.no}<span class="num">{g.no}</span>{/if}{g.title}
            </h2>
            <span class="num">{n && !through ? `${n} of ` : ""}{g.steps.length}</span><ChevronRight
              size={14}
              strokeWidth={1.75}
            />
          </button>
          {#if g.text && (open || !through)}<p class="about">
              {#if r.course}<Said text={g.text} />{:else}{g.text}{/if}
            </p>{/if}
          {#if open}<ol class={["steps", { own: numbered }]}>
              {#each places.filter((p) => p.stage === i) as p (p.at.key)}{const did = $derived(isDone(p.at))}
                <li class={{ did, now: p === now }}>
                  <button class="step" onclick={() => start(p)}>
                    <small>{numbered ? (p.at.no ?? "") : verb(p.at)}</small><b>{p.at.title}</b>
                  </button>
                  {#if tells(p.at.links)}<div class="links">
                      <Links place={p} most={6} />
                    </div>{:else if r.course}{#if lines[p.at.ref]}<p>
                        {@html lines[p.at.ref]}
                      </p>{/if}{:else if !r.own}<p>
                      <Said text={p.at.do} />
                    </p>{:else if r.own.url && !p.at.links!.length}<p>Nothing is linked there yet</p>{/if}
                  {#if p === now && begun && !numbered}<Button look="path" onclick={() => start(p)}>
                      {verb(p.at)} it<ArrowRight size={14} strokeWidth={1.75} />
                    </Button>{/if}
                  <button
                    class="tick"
                    aria-pressed={did}
                    aria-label={did ? `Not done: ${p.at.title}` : `Done: ${p.at.title}`}
                    onclick={() => finish(p.at, !did)}
                  >
                    {#if did}<Check size={14} strokeWidth={2.25} />{:else}<Circle size={13} strokeWidth={1.75} />{/if}
                  </button>
                </li>{/each}
            </ol>
            {#if r.course}<Part stage={g} course={r.id} />{/if}{/if}
          {#if g.gives}<p class="gives"><small>{through ? "You have made" : "You will make"}</small>{g.gives}</p>{/if}
        </li>{/each}
      {#if now && !numbered}<li class="stage end">
          <span class="dot"><i></i></span>
          <h2>At the end</h2>
          <p class="about">{r.gives}</p>
          {#if asks && onward.length}<p class="about">
              Then the route asks which part you did not want to stop doing, and where to go on depends on that.
            </p>{/if}
          {@render onwards()}
        </li>{/if}
    </ol>
    {#if r.course && r.course.more.length > 1}<section class="more" aria-label="To look things up">
        <h2>To look things up</h2>
        {#each r.course.more.slice(1) as x (x.ref)}<button class="entry" onclick={() => look(x)}>
            <BookMarked size={16} strokeWidth={1.75} /><b class="cut">{x.title}</b>
          </button>{/each}
      </section>{/if}
  </article>
</div>

<style>
  .page {
    height: 100%;
    overflow: auto;
    outline: none;
    background: var(--surface);
    container-type: inline-size;
  }
  article {
    overflow-wrap: anywhere;
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: 40px;
    max-width: 760px;
    margin: 0 auto;
    padding: 44px 36px 80px;
  }
  .eyebrow > :global(svg) {
    flex: none;
    color: var(--path);
  }
  .eyebrow button {
    display: flex;
    align-items: center;
    gap: 8px;
    height: 26px;
    margin: 0 -8px 0 -5px;
    padding: 0 8px 0 5px;
    border-radius: var(--r-2);
  }
  .eyebrow button:hover {
    background: var(--hover);
    color: var(--ink);
  }
  h1 {
    margin-top: 10px;
    font: var(--t-title);
    letter-spacing: -0.026em;
  }
  .scope {
    max-width: 62ch;
    margin-top: 12px;
    font: var(--t-read);
    color: var(--ink-2);
    text-wrap: pretty;
  }
  .do {
    display: flex;
    flex-wrap: wrap;
    margin-top: 22px;
  }
  .do :global(.next) {
    max-width: 100%;
    min-width: 0;
  }
  .do :global(.next > svg) {
    flex: none;
  }
  .do small {
    min-width: 0;
    font: 450 12.5px/1.3 var(--sans);
    letter-spacing: 0;
  }
  .whole {
    margin-top: 26px;
  }
  .whole p {
    display: flex;
    align-items: center;
    gap: 9px;
    margin-bottom: 18px;
    color: var(--ink-2);
    font: 400 14px/1.5 var(--sans);
  }
  .whole p :global(svg) {
    color: var(--path);
  }
  .stage {
    position: relative;
    scroll-margin-top: 28px;
    padding: 0 0 38px 36px;
  }
  .stage::before {
    content: "";
    position: absolute;
    left: 8px;
    top: 12px;
    bottom: -12px;
    width: 2px;
    background: var(--path);
  }
  .stage:last-child::before {
    display: none;
  }
  .end {
    padding-bottom: 0;
  }
  .dot {
    position: absolute;
    left: 0;
    top: 3px;
    display: grid;
    place-items: center;
    width: 18px;
    height: 18px;
  }
  .dot i {
    width: 14px;
    height: 4px;
    border-radius: 2px;
    background: var(--path);
  }
  .head {
    display: flex;
    align-items: baseline;
    gap: 10px;
    width: 100%;
    text-align: left;
  }
  .head :global(svg) {
    flex: none;
    align-self: center;
    color: var(--ink-4);
    transition: rotate var(--fast);
  }
  .open > .head :global(svg) {
    rotate: 90deg;
  }
  .head:hover :global(svg) {
    color: var(--ink);
  }
  .head .num {
    margin-left: auto;
    white-space: nowrap;
  }
  h2 {
    font: 600 17px/1.4 var(--sans);
    letter-spacing: -0.015em;
  }
  .about {
    max-width: 62ch;
    margin-top: 4px;
    color: var(--ink-2);
    font: 400 14px/1.6 var(--sans);
    text-wrap: pretty;
  }
  .steps {
    margin: 14px 0 4px -12px;
  }
  .steps li {
    position: relative;
    padding: 9px 44px 11px 12px;
    border-radius: var(--r-3);
  }
  .steps li:hover {
    background: var(--hover);
  }
  .steps .now {
    background: var(--path-soft);
  }
  /* The whole step opens it, and the text of it can still be selected. */
  .step {
    display: flex;
    align-items: baseline;
    gap: 10px;
    max-width: 100%;
    text-align: left;
  }
  .step::before {
    content: "";
    position: absolute;
    inset: 0;
    border-radius: inherit;
  }
  .steps small,
  .gives small {
    flex: none;
    color: var(--ink-4);
    font: var(--t-label);
  }
  .step small {
    width: 40px;
  }
  .step b {
    color: var(--ink);
    font: 550 14px/1.45 var(--sans);
    letter-spacing: -0.005em;
  }
  .step:hover b {
    text-decoration: underline;
    text-decoration-color: var(--path);
    text-decoration-thickness: 1.5px;
    text-underline-offset: 3px;
  }
  .steps p {
    margin: 2px 0 0 50px;
    max-width: 62ch;
    color: var(--ink-3);
    font: 400 13.5px/1.55 var(--sans);
    text-wrap: pretty;
  }
  .links {
    margin: 3px 0 0 -8px;
  }
  .own .step {
    gap: 0;
  }
  .own .step small {
    width: var(--no);
    font: 400 12px/1.4 var(--mono);
  }
  .own li {
    padding-block: 8px;
  }
  /* A course has many parts: what is folded stands closer together. */
  .course .stage {
    padding-bottom: 24px;
  }
  .course h2 .num {
    display: inline-block;
    min-width: 2.2ch;
    margin: 0 8px 0 0;
    font-weight: 450;
  }
  .course .own li {
    padding-block: 7px 8px;
  }
  .more h2 {
    margin-bottom: 8px;
  }
  .own p {
    margin-left: var(--no);
  }
  .own .links {
    margin-left: calc(var(--no) - 8px);
  }
  .steps p :global(a),
  .steps li > :global(.path) {
    position: relative;
  }
  .steps li > :global(.path) {
    margin: 10px 0 4px 50px;
  }
  .did b {
    color: var(--ink-3);
    font-weight: 450;
  }
  .did p {
    color: var(--ink-4);
  }
  .tick {
    position: absolute;
    right: 6px;
    top: 4px;
    display: grid;
    place-items: center;
    width: 32px;
    height: 32px;
    border-radius: var(--r-2);
    color: var(--ink-4);
  }
  .tick:hover {
    color: var(--ink);
  }
  .did .tick {
    color: var(--path);
  }
  .gives {
    display: flex;
    align-items: baseline;
    gap: 10px;
    margin-top: 12px;
    color: var(--ink-3);
    font: 400 13.5px/1.5 var(--sans);
  }
  .through > .gives {
    margin-top: 4px;
    color: var(--ink);
  }
  .through.open > .gives {
    margin-top: 12px;
  }
  .through > .gives small {
    color: var(--path-strong);
  }
  .onward {
    margin-top: 12px;
  }
  .onward small {
    margin-left: auto;
  }
  @container (width < 560px) {
    article {
      gap: 30px;
      padding: 24px 18px 60px;
    }
    h1 {
      font-size: 24px;
    }
    .stage {
      padding-left: 30px;
    }
    .steps p,
    .steps li > :global(.path) {
      margin-left: 0;
    }
    /* What it depends on goes below the name of a route, which needs the line for itself. */
    .onward .entry {
      flex-wrap: wrap;
      gap: 0 12px;
      height: auto;
      padding-block: 8px;
    }
    .onward b {
      flex: 1;
    }
    .onward small {
      flex: 1 1 100%;
      margin-left: 28px;
    }
    .steps:not(.own) .step {
      flex-wrap: wrap;
      gap: 0 10px;
    }
    .steps:not(.own) .step small {
      width: 100%;
    }
    .do :global(.next) {
      width: 100%;
      justify-content: flex-start;
    }
    .do :global(.next > svg) {
      margin-left: auto;
    }
    .gives {
      flex-direction: column;
      gap: 0;
    }
  }
</style>

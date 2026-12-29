<script lang="ts">
  // The front page. Go on with what you had, start something, or take the next station. The map is alive beside it.
  import { CircleAlert, FileCode, FileText, Flag, Globe, Play } from "@lucide/svelte";
  import type { WorkspaceCard } from "../../../../shared/types";
  import { api } from "../../core/api";
  import { latest, loadProgress, progress, roadmap, standingOf } from "../../core/atlas.svelte";
  import { command } from "../../core/commands.svelte";
  import { desk, openLink } from "../../core/desk.svelte";
  import { on } from "../../core/events.svelte";
  import { slots, sourceViews } from "../../core/registry";
  import { go } from "../../core/router.svelte";
  import { fail } from "../../core/toast.svelte";
  import Button from "../../ui/Button.svelte";
  import Lazy from "../../ui/Lazy.svelte";
  import { quick, step } from "../../ui/quick";
  import { goal } from "../map/goal.svelte";
  import { onward } from "../map/graph";
  import Lines from "../map/Lines.svelte";
  import OnRoute from "../route/Home.svelte";
  import { routeOf } from "../route/route.svelte";
  import { gym } from "../gym/gym.svelte";
  import { hunts } from "../hunt/hunts.svelte";
  import OnShelf from "../shelf/Home.svelte";
  import Today from "../today/Home.svelte";
  import { today as plan } from "../today/today.svelte";
  import Station from "../topic/Station.svelte";
  import { nextStep } from "../topic/topic";
  import Recent from "./Recent.svelte";
  import Start from "./Start.svelte";
  import { ago, front, inside, named, place } from "./words";
  void roadmap.load();
  void loadProgress();
  let list = $state.raw<WorkspaceCard[] | null>(null);
  let error = $state("");
  let page = $state<HTMLElement>();
  // What was last changed in the workspace you came from is on its way; the list waits for it.
  const load = () =>
    desk
      .flush()
      .then(() => api.get<WorkspaceCard[]>("/workspaces"))
      .then(
        (l) => {
          list = l;
          error = "";
        },
        (e) => {
          error = e.message;
        },
      );
  void load();
  $effect(() => {
    const off = [on("workspaces", load), on("reconnected", load)];
    return () => off.forEach((f) => f());
  });
  // An empty one is nothing to go on with, unless there is nothing else.
  const last = $derived(list?.find((w) => w.sources.length || w.files.length) ?? list?.[0]);
  const was = $derived(last && front(last));
  const Kind = $derived(sourceViews.get(was?.kind ?? "")?.icon ?? Globe);
  const topic = $derived(roadmap.topic(last?.topic));
  const ahead = $derived(topic && nextStep(topic, progress.marks));
  const fresh = $derived(!!list && !list.length);
  const rest = $derived(list?.filter((w) => w !== last) ?? []);
  const change = (id: string, c: Partial<WorkspaceCard> | null) => {
    const l = list ?? [];
    const had = l.some((w) => w.id === id);
    list = c
      ? had
        ? l.map((w) => (w.id === id ? { ...w, ...c } : w))
        : [...l, c as WorkspaceCard].sort((a, b) => b.opened - a.opened)
      : l.filter((w) => w.id !== id);
  };
  const resume = () => last && go("/w/" + last.id);
  $effect(() =>
    command({
      id: "home.continue",
      title: "Continue where you left off",
      group: "Go",
      keys: "Enter",
      when: () => !!last && document.activeElement === document.body,
      run: resume,
    }),
  );

  // The next few stations: on the way to the goal, or else on the line you are on.
  const line = $derived(roadmap.path(list?.find((w) => roadmap.path(w.path))?.path) ?? roadmap.atlas?.paths[0]);
  const next = $derived.by(() => {
    if (!roadmap.atlas || !line) return [];
    if (goal.id) return goal.next.slice(0, 4).map((t) => roadmap.topic(t)!);
    const state = (t: string) => standingOf(t).state;
    const here = [last?.topic, line.topics.findLast((t) => state(t) !== "new")].find(
      (t) => t && line.topics.includes(t),
    );
    return [...(here ? [here] : []), ...onward(roadmap.atlas, line.id, state, here)]
      .slice(0, 4)
      .map((t) => roadmap.topic(t)!);
  });
  // For the first time here: real things, each of another kind.
  const tries = [
    {
      url: "https://www.youtube.com/watch?v=aircAruvnKk",
      title: "But what is a neural network?",
      note: "Video, 3Blue1Brown",
      icon: Play,
    },
    {
      url: "https://beej.us/guide/bgc/html/split/pointers.html",
      title: "Pointers, in Beej's Guide to C",
      note: "Website",
      icon: Globe,
    },
    { url: "https://arxiv.org/pdf/1706.03762", title: "Attention Is All You Need", note: "Paper", icon: FileText },
  ];
  const first = $derived(roadmap.topic(roadmap.atlas?.paths[0]?.topics[0]));
  /** Nothing says yet where they want to go: no goal, and no station of the map that they have been to. */
  const lost = $derived(
    !!list &&
      !goal.id &&
      !list.some((w) => w.topic) &&
      Object.keys(roadmap.atlas?.topics ?? {}).every((t) => standingOf(t).state === "new"),
  );
  /** The route for whoever does not know yet where to go. */
  const begin = $derived(roadmap.atlas?.routes.find((r) => r.asked));
  const week = () => import("../days/Week.svelte");
  /** One of the steps of today, which stand above. At the very first time nothing is planned to be seen. */
  const planned = (ref?: string) => !fresh && !!ref && plan.steps.some((s) => s.ref === ref);
  /** What waits for you today: lines that belong together. */
  const waiting = $derived(
    slots.filter(
      (s) =>
        s.place === "home" &&
        (s.when?.() ?? true) &&
        // What is one of today's steps already need not be said twice.
        !(plan.steps.length && s.id === "review") &&
        !(s.id === "gym" && planned(gym.next?.ref)) &&
        !(s.id === "hunt" && planned(hunts.today?.hunt.id)),
    ),
  );
</script>

<div class={["home", { fresh, alone: !!roadmap.error }]}>
  <div class="spread">
    <div class="col" bind:this={page} {@attach quick()}>
      {#if list || error}
        {#if error}<div class="bad" role="alert">
            <CircleAlert size={16} />
            <p>Your workspaces did not load. {error}</p>
            <Button size="s" onclick={load}>Try again</Button>
          </div>{/if}
        {#if last}<section class="last" data-path={last.path || "none"} aria-label="Continue">
            <p class="eyebrow">
              {#if roadmap.path(last.path)}<span class="sign small">{roadmap.path(last.path)!.code}</span><span>
                  {roadmap.path(last.path)!.name}
                </span><i></i>{/if}<span>{ago(last.opened)}</span>
            </p>
            <!-- The button below is for the keyboard; a hand goes to the name first. -->
            <h1><button tabindex="-1" onclick={resume}>{last.name}</button></h1>
            <ul>
              {#if was}<li>
                  <Kind size={16} strokeWidth={1.75} /><span class="cut">{named(last, was)}</span>{#if place(was)}<span
                      class="num"
                    >
                      {place(was)}
                    </span>{/if}
                </li>{/if}{#if last.file}<li>
                  <FileCode size={16} strokeWidth={1.75} /><code class="cut">{last.file}</code>
                </li>{/if}{#if !was && !last.file}<li>
                  <span class="cut">
                    {ahead
                      ? `${ahead.verb} ${ahead.title}`
                      : inside(last).join(" · ") || routeOf(last.route)?.text || "Nothing open in it yet"}
                  </span>
                </li>{/if}
            </ul>
            <!-- Off every line there is no color to take, and grey would say that it is switched off. -->
            <Button look={roadmap.path(last.path) ? "path" : "solid"} size="l" onclick={resume}>
              Continue<kbd>↵</kbd>
            </Button>
          </section>{:else if fresh}<h1 class="ask">What are you learning?</h1>{/if}
        <Start list={list ?? []} big={fresh} onenter={resume} />
        {#snippet today()}{#if waiting.length}<section aria-label={plan.steps.length ? "Besides" : "Today"}>
              <h2 class="label">{plan.steps.length ? "Besides" : "Today"}</h2>
              {#each waiting as s (s.id)}<Lazy load={s.load} />{/each}
            </section>{/if}{/snippet}
        {#if !fresh}<Today /><OnShelf topic={last?.topic} />{@render today()}{/if}
        {#if goal.route}<OnRoute route={goal.route} />
        {:else if goal.id && !next.length}<section class="there" aria-label="Your goal">
            <p>You know everything on the way to <b>{goal.title}</b>.</p>
            <Button onclick={() => go("/map?goal")}>Choose the next goal</Button>
          </section>
        {:else if lost && begin}<OnRoute route={begin} first />
        {:else if line && (goal.id || (!fresh && next.length > 1))}<section
            class="next"
            data-path={goal.id ? next[0].paths[0] : line.id}
            aria-label={goal.id ? `On the way to ${goal.title}` : `Next on ${line.name}`}
          >
            <h2 class="label">
              <span class="cut">
                {#if goal.id}On the way to <button onclick={() => go(goal.address())}>{goal.title}</button>{:else}Next
                  on
                  <button onclick={() => go("/map/" + line.id)}>{line.name}</button>{/if}
              </span>{#if goal.id}<small>{goal.left.length} to go</small>{:else}<button
                  class="aside"
                  onclick={() => go("/map?goal")}
                >
                  Choose a goal
                </button>{/if}
            </h2>
            <ol>
              {#each next as t, i (t.id)}{const s = $derived(standingOf(t.id).state)}
                <li class={{ past: !goal.id && !i && s !== "new" }} data-path={goal.id ? t.paths[0] : line.id}>
                  <button data-walk onclick={() => go("/topic/" + t.id)}>
                    <Station state={s} size={16} ground="var(--bg)" /><span>{t.title.replace(/ \(.*\)$/, "")}</span>
                  </button>
                </li>{/each}
            </ol>
          </section>{/if}
        {#if fresh}<section aria-label="Things to try">
            <h2 class="label">Or try one of these</h2>
            <ul>
              {#each tries as t (t.url)}<li>
                  <button class="entry" onclick={() => void openLink(t.url, t.title).catch(fail)}>
                    <t.icon size={16} strokeWidth={1.75} /><b class="cut">{t.title}</b><small>{t.note}</small>
                  </button>
                </li>{/each}
              {#if !goal.id && !begin}<li>
                  <button class="entry" onclick={() => go("/map?goal")}>
                    <Flag size={16} strokeWidth={1.75} /><b class="cut">Choose where you want to get</b><small>
                      The desk plans the way
                    </small>
                  </button>
                </li>{/if}
            </ul>
          </section>{/if}
        <!-- Whoever is here for the first time needs a beginning first. -->
        {#if fresh}<OnShelf />{@render today()}{:else}<Lazy load={week} />{/if}

        {#if rest.length}<Recent list={rest} onchange={change} onup={() => page && step(page, -1)} />{/if}
      {/if}
    </div>
    <div class="map">
      {#if roadmap.atlas}{#key roadmap.atlas}<Lines
            atlas={roadmap.atlas}
            view={{ kind: "system" }}
            here={latest() || (fresh ? first?.id : "")}
            quiet
            onpick={(h) =>
              go(h.topic ? `/map/${roadmap.home(h.topic)}/${h.topic}` : `/map${h.path ? "/" + h.path : ""}`)}
          />{/key}{/if}
    </div>
  </div>
</div>

<style>
  .home {
    container-type: size;
    height: 100%;
    overflow: hidden auto;
  }
  .spread {
    min-height: 100%;
  }
  .col {
    position: relative;
    z-index: 1;
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    align-content: start;
    gap: 32px;
    width: min(100%, 600px);
    margin: 0 auto;
    padding: clamp(28px, 9cqh, 104px) 24px 48px;
  }
  .map {
    display: none;
  }
  @container (width >= 1040px) {
    .home:not(.alone) .spread {
      display: grid;
      grid-template-columns: clamp(520px, 42cqw, 640px) minmax(0, 1fr);
    }
    .home:not(.alone) .col {
      width: auto;
      margin: 0;
      padding-left: clamp(40px, 5.5cqw, 104px);
      padding-right: 0;
    }
    .home:not(.alone) .map {
      display: block;
      position: sticky;
      top: 0;
      height: 100cqh;
      margin-left: 28px;
    }
  }
  h1 {
    margin-top: 9px;
    font: var(--t-title);
    letter-spacing: -0.026em;
    overflow-wrap: anywhere;
  }
  h1 button {
    font: inherit;
    letter-spacing: inherit;
    text-align: left;
    overflow-wrap: inherit;
  }
  .ask {
    margin: 0 0 -10px;
  }
  .fresh .col {
    padding-top: clamp(28px, 19cqh, 220px);
  }
  .last ul {
    display: grid;
    gap: 7px;
    margin: 14px 0 20px;
  }
  .last li {
    display: flex;
    align-items: center;
    gap: 12px;
    min-width: 0;
    color: var(--ink-2);
    font: 400 14px/1.45 var(--sans);
  }
  .last li > :global(svg) {
    flex: none;
    margin: 0 2px;
    color: var(--ink-4);
  }
  code {
    font-size: 13px;
  }
  .last .num {
    margin-left: 2px;
    white-space: nowrap;
  }
  h2 {
    margin-bottom: 6px;
  }
  .next h2 {
    display: flex;
    justify-content: space-between;
    gap: 16px;
  }
  .next h2 small {
    flex: none;
    font: inherit;
    letter-spacing: inherit;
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
  .there {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    color: var(--ink-2);
    font: 400 14px/1.5 var(--sans);
  }
  .there b {
    color: var(--ink);
    font-weight: 550;
  }
  h2 button:hover {
    text-decoration: underline;
    text-underline-offset: 3px;
  }
  .next ol {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    margin-top: 14px;
  }
  .next li {
    position: relative;
  }
  .next li::before {
    content: "";
    position: absolute;
    left: 0;
    right: 0;
    top: 7px;
    height: 2px;
    background: var(--path);
  }
  .next li:first-child::before {
    left: 7px;
  }
  .next li:last-child::before {
    background: linear-gradient(90deg, var(--path) 30%, transparent);
  }
  .next li button {
    position: relative;
    display: grid;
    justify-items: start;
    align-content: start;
    gap: 9px;
    width: 100%;
    padding-right: 14px;
    color: var(--ink-2);
    font: 450 13px/1.36 var(--sans);
  }
  .next li button:hover {
    color: var(--ink);
  }
  .next li button:hover span {
    text-decoration: underline;
    text-decoration-color: var(--path);
    text-decoration-thickness: 1.5px;
    text-underline-offset: 3px;
  }
  .past button {
    color: var(--ink-4) !important;
  }

  .bad {
    display: flex;
    align-items: center;
    gap: 10px;
    color: var(--ink-2);
  }
  .bad > :global(svg) {
    flex: none;
    color: var(--bad);
  }
  .bad p {
    flex: 1;
  }
  @container (width < 480px) {
    .col {
      gap: 28px;
      padding: 24px 18px 40px;
    }
    h1 {
      font-size: 24px;
    }
    .next ol {
      grid-template-columns: repeat(2, minmax(0, 1fr));
      row-gap: 16px;
    }
    .next h2 .cut {
      white-space: normal;
    }
    .next li:nth-child(2)::before {
      background: linear-gradient(90deg, var(--path) 30%, transparent);
    }
  }
</style>

<script lang="ts">
  // The map: "#/map" every line, "#/map/llm" one line, "#/map/llm/transformers" a station on it, "?way=<goal>" what is left between you and a goal,
  // "?goal" the question where you want to get.
  import { ArrowLeft, Check, Flag, ListChecks, Maximize, Minus, Plus, Route } from "@lucide/svelte";
  import { latest, loadProgress, mark, roadmap } from "../../core/atlas.svelte";
  import { command } from "../../core/commands.svelte";
  import { go, route } from "../../core/router.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import Station from "../topic/Station.svelte";
  import type { Hit } from "./chart";
  import Find from "./Find.svelte";
  import { goal as mine, isKnown } from "./goal.svelte";
  import Goal from "./Goal.svelte";
  import Lines, { type View } from "./Lines.svelte";
  import type { Match } from "./search";
  import Sheet from "./Sheet.svelte";
  void roadmap.load();
  void loadProgress();
  let map = $state<Lines>();
  let hover = $state<Hit>({});
  let looked = $state<Match | null>(null);
  let w = $state(0);
  const here = $derived(route.view === "map");
  const atlas = $derived(roadmap.atlas);
  const path = $derived(here ? roadmap.path(route.id) : undefined);
  const topic = $derived(here ? roadmap.topic(route.rest[0]) : undefined);
  const goal = $derived(here ? route.query.get("way") || "" : "");
  const end = $derived(mine.called(goal));
  const byHand = $derived(goal.startsWith("route/"));
  const asking = $derived(here && route.query.has("goal"));
  /** While you mark what you know, the way stays as it is: stations that left it at once would move all the others. */
  let marking = $state.raw<string[] | null>(null);
  const left = $derived(marking ?? (end ? mine.to(goal) : []));
  $effect(() => {
    if (!end) marking = null;
  });
  const view = $derived<View>(
    end ? { kind: "way", goal, ids: left } : path ? { kind: "line", path: path.id } : { kind: "system" },
  );
  const wide = $derived(w >= 860);
  /** The buttons stand below the title. Beside a way there are more of them. */
  const narrow = $derived(w > 0 && w < (end ? 1080 : 760));
  const head = $derived(view.kind === "system" ? (narrow ? 84 : 0) : narrow ? 134 : 100);
  const cover = $derived(topic && wide ? 388 : 0);
  const peek = $derived(
    !path && !end ? roadmap.path(looked?.path ?? hover.path ?? (hover.topic && roadmap.home(hover.topic))) : undefined,
  );
  const to = (line: string, t = "", g = goal, replace = false) =>
    go(`/map${line ? "/" + line : ""}${t ? "/" + t : ""}${g ? "?way=" + g : ""}`, { still: true, replace });
  function pick(h: Hit) {
    if (marking) {
      if (h.topic) mark(h.topic, { done: !isKnown(h.topic) });
      return true;
    } else if (h.path) to(h.path, "", "");
    else if (h.topic) to(path?.id ?? roadmap.home(h.topic), h.topic, goal, !!topic);
    else if (topic) to(path!.id, "", goal);
  }
  function back() {
    if (marking) marking = null;
    else if (topic) to(path!.id);
    else if (end) to(path?.id ?? "", "", "");
    else if (path) to("");
  }
  const ask = () => go("/map?goal", { still: true });
  /** What is known already, in one go: over the whole way, with nothing beside it. */
  function begin() {
    marking = left;
    if (topic) to(path!.id);
  }
  const find = (m: Match) => {
    if (m.line) to(m.id, "", "");
    else to(m.path, m.id, "");
    map?.focus();
  };
  // Esc goes back one step wherever the focus is, unless something that floats is to close first.
  const escape = (e: KeyboardEvent) => {
    if (
      e.key === "Escape" &&
      !e.defaultPrevented &&
      atlas &&
      !document.querySelector(":popover-open:not(.tip), dialog[open]")
    )
      back();
  };
  $effect(() =>
    command(
      { id: "map.fit", title: "Show all of it", group: "Map", when: () => !!map, run: () => map!.fit() },
      {
        id: "map.way",
        title: "Show me the way",
        group: "Map",
        when: () => !!path && !end,
        run: () => to(path!.id, topic?.id, topic?.id ?? path!.id),
      },
    ),
  );
  $effect(() => {
    if (atlas)
      requestAnimationFrame(() => {
        if (document.activeElement === document.body) map?.focus();
      });
  });
</script>

<svelte:window onkeydown={escape} />
<div class={["map", { sheeted: !!topic, narrow }]} bind:clientWidth={w} data-path={path?.id ?? "none"}>
  {#if atlas}
    {#key atlas}<Lines
        bind:this={map}
        {atlas}
        {view}
        selected={looked && !looked.line ? looked.id : topic?.id}
        here={end && !left.includes(latest()) ? left[0] : latest()}
        {cover}
        {head}
        onpick={pick}
        onhover={(h) => (hover = h)}
        onback={back}
      />{/key}
    <header>
      {#if end}<Button
          look="quiet"
          icon={ArrowLeft}
          label="Back to the line"
          keys="Escape"
          onclick={() => (marking ? (marking = null) : to(path?.id ?? "", topic?.id, ""))}
        />
        <div class="title">
          {#if marking}<h1 class="cut">What do you know already?</h1>
            <p class="cut">Click every station that you could explain to somebody else. The way gets shorter.</p>
          {:else if byHand}<h1 class="cut">{end}</h1>
            <p class="cut">
              {left.length ? "The stations that this route still passes through." : "You have been all the way."}
            </p>
          {:else}<h1 class="cut">The way to {end}</h1>
            <p class="cut">
              {mine.id === goal ? "Your goal. " : ""}{left.length > 1
                ? `${left.length} stations to go, one after the other.`
                : left.length
                  ? "One station to go."
                  : "You know everything on it."}
            </p>{/if}
        </div>
      {:else if path}<Button
          look="quiet"
          icon={ArrowLeft}
          label="All lines"
          keys="Escape"
          onclick={() => to("")}
        /><span class="sign big">{path.code}</span>
        <div class="title">
          <h1>{path.name}</h1>
          <p class="cut">{path.tagline}</p>
        </div>
      {:else if peek}<span class="sign big" data-path={peek.id}>{peek.code}</span>
        <div class="title">
          <h1>{peek.name}</h1>
          <p class="cut">{peek.tagline}</p>
        </div>
      {:else}<div class="title">
          <h1>Computer science, mapped</h1>
          <p>
            {atlas.paths.length} lines, {Object.keys(atlas.topics).length} stations. Choose a line, or find a station.
          </p>
        </div>{/if}
    </header>
    <div class="tools">
      {#if marking}<Button look="solid" icon={Check} onclick={() => (marking = null)}>Done</Button>
      {:else if byHand && end}<Button look="line" icon={Route} onclick={() => go("/" + goal)}>
          Its steps
        </Button>{#if mine.id === goal}<Button look="line" icon={Flag} onclick={() => ask()}>
            Change my goal
          </Button>{/if}
      {:else if end}{#if left.length && (!topic || w >= 1200)}<Button look="line" icon={ListChecks} onclick={begin}>
            Mark what I know
          </Button>{/if}{#if mine.id === goal}<Button look="line" icon={Flag} onclick={() => ask()}>
            Change my goal
          </Button>
        {:else}<Button look="line" icon={Flag} onclick={() => mine.choose(goal)}>Make this my goal</Button>{/if}
      {:else if path && !topic}<Button look="line" icon={Route} onclick={() => to(path.id, "", path.id)}>
          Show me the way
        </Button>
      {:else if !path}<Button
          look="line"
          icon={Flag}
          onclick={() => (mine.id ? go(mine.address(), { still: true }) : ask())}
        >
          {mine.id ? "My goal" : "Choose a goal"}
        </Button>{/if}{#if !marking && !(end && w < 620)}<Find onpick={find} onlook={(m) => (looked = m)} />{/if}
    </div>
    <footer class="key" aria-hidden="true">
      {#each [["new", "New"], ["underway", "Underway"], ["known", "Known"], ["fading", "Fading"]] as const as [s, label]}<span>
          <Station state={s} size={12} />{label}
        </span>{/each}{#if path && !end}<span><i></i>Needed first</span><span><i class="soft"></i>Helps</span>{/if}
    </footer>
    <div class="zoom" role="group" aria-label="Zoom">
      <Button look="quiet" size="s" icon={Minus} label="Zoom out" keys="-" onclick={() => map!.zoom(1 / 1.35)} /><Button
        look="quiet"
        size="s"
        icon={Maximize}
        label="Show all of it"
        keys="0"
        onclick={() => map!.fit()}
      /><Button look="quiet" size="s" icon={Plus} label="Zoom in" keys="+" onclick={() => map!.zoom(1.35)} />
    </div>
    {#if topic}<div class="side">
        {#key topic.id}<Sheet
            {topic}
            line={path?.id ?? roadmap.home(topic.id)}
            onclose={() => to(path!.id)}
            onway={end ? undefined : () => to(path!.id, topic!.id, topic!.id)}
            ontopic={(t) => to(atlas.topics[t].paths.includes(path!.id) ? path!.id : roadmap.home(t), t, "", true)}
          />{/key}
      </div>{/if}
    {#if asking}<Goal
        onchoose={(id) => go(mine.address(id), { still: true, replace: true })}
        onclose={() => asking && go("/map", { still: true, replace: true })}
      />{/if}
  {:else if roadmap.error}<Blank page alert title="The map is not here yet">
      {roadmap.error}{#snippet action()}<Button onclick={() => void roadmap.load()}>Try again</Button>{/snippet}
    </Blank>{/if}
</div>

<style>
  .map {
    container-type: inline-size;
    position: relative;
    height: 100%;
    overflow: hidden;
    background: var(--bg);
  }
  header {
    position: absolute;
    left: 20px;
    top: 12px;
    display: flex;
    align-items: center;
    gap: 12px;
    max-width: calc(100% - 460px);
    border-radius: 12px;
    background: var(--bg);
    box-shadow: 0 0 14px 10px var(--bg);
    pointer-events: none;
  }
  header :global(button) {
    pointer-events: auto;
    margin-left: -6px;
  }
  .title {
    min-width: 0;
  }
  h1 {
    font: 600 17px/1.3 var(--sans);
    letter-spacing: -0.015em;
  }
  header p {
    color: var(--ink-3);
    font: 400 13px/1.4 var(--sans);
  }
  .tools {
    position: absolute;
    right: 16px;
    top: 16px;
    display: flex;
    gap: 8px;
  }
  .key {
    position: absolute;
    left: 20px;
    bottom: 16px;
    display: flex;
    gap: 16px;
    color: var(--ink-4);
    font: 400 12px/1 var(--sans);
    border-radius: 8px;
    background: var(--bg);
    box-shadow: 0 0 10px 8px var(--bg);
    pointer-events: none;
  }
  .key span {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .key i {
    width: 18px;
    height: 2.4px;
    border-radius: 2px;
    background: var(--path);
  }
  .key .soft {
    height: 0;
    background: none;
    border-top: 1.5px dotted var(--path);
  }
  .zoom {
    position: absolute;
    right: 16px;
    bottom: 12px;
    display: flex;
    padding: 1px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-3);
    background: var(--bg);
    transition: right var(--move) var(--ease);
  }
  .sheeted .zoom {
    right: 388px;
  }
  .side {
    position: absolute;
    right: 12px;
    top: 58px;
    bottom: 12px;
    width: min(364px, 100% - 24px);
  }
  @media (prefers-reduced-motion: no-preference) {
    .side {
      animation: in var(--move) var(--ease);
    }
    @keyframes in {
      from {
        opacity: 0;
        transform: translateX(14px);
      }
    }
  }
  .narrow header {
    max-width: calc(100% - 40px);
  }
  .narrow .tools {
    left: 20px;
    right: auto;
    top: 66px;
  }
  @container (width < 760px) {
    .key {
      display: none;
    }
    .side {
      top: 12px;
    }
    .sheeted .zoom {
      right: 16px;
    }
  }
</style>

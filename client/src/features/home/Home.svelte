<script lang="ts">
  // The front page. Go on with what you had, start something, or take the next station. The map is alive beside it.
  import { CircleAlert, FileCode, FileText, Globe, Play } from "@lucide/svelte";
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
  import Lines from "../map/Lines.svelte";
  import Station from "../topic/Station.svelte";
  import { nextStep, openTopic } from "../topic/topic";
  import Recent from "./Recent.svelte";
  import Start from "./Start.svelte";
  import { ago, front, inside, named, place } from "./words";
  void roadmap.load();
  void loadProgress();
  let list = $state.raw<WorkspaceCard[] | null>(null);
  let error = $state("");
  let start = $state<Start>();
  let recent = $state<Recent>();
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

  // The line you are on: where you are, and the next few stations you have not been to.
  const line = $derived(roadmap.path(list?.find((w) => roadmap.path(w.path))?.path) ?? roadmap.atlas?.paths[0]);
  const next = $derived.by(() => {
    const ids = (line?.topics ?? []).filter((t) => roadmap.topic(t));
    const at = Math.max(
      ids.indexOf(last?.topic ?? ""),
      last?.topic ? -1 : ids.findLastIndex((t) => standingOf(t).state !== "new"),
    );
    const open = [...ids.slice(at + 1), ...ids.slice(0, Math.max(0, at))].filter((t) => standingOf(t).state === "new");
    return [...(at >= 0 ? [ids[at]] : []), ...open].slice(0, 4).map((t) => roadmap.topic(t)!);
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
  /** What waits for you today: lines that belong together. */
  const waiting = $derived(slots.filter((s) => s.place === "home" && (s.when?.() ?? true)));
</script>

<div class={["home", { fresh, alone: !!roadmap.error }]}>
  <div class="spread">
    <div class="col">
      {#if list || error}
        {#if error}<div class="bad" role="alert">
            <CircleAlert size={16} />
            <p>Your workspaces did not load. {error}</p>
            <Button size="s" onclick={load}>Try again</Button>
          </div>{/if}
        {#if last}<section class="last" data-path={last.path || "none"} aria-label="Continue">
            <p class="when">
              {#if roadmap.path(last.path)}<span class="sign small">{roadmap.path(last.path)!.code}</span><span>
                  {roadmap.path(last.path)!.name}
                </span><i></i>{/if}<span>{ago(last.opened)}</span>
            </p>
            <h1>{last.name}</h1>
            <ul>
              {#if was}<li>
                  <Kind size={15} strokeWidth={1.75} /><span class="cut">{named(last, was)}</span>{#if place(was)}<span
                      class="num"
                    >
                      {place(was)}
                    </span>{/if}
                </li>{/if}{#if last.file}<li>
                  <FileCode size={15} strokeWidth={1.75} /><code class="cut">{last.file}</code>
                </li>{/if}{#if !was && !last.file}<li>
                  {#if ahead}<span class="cut">{ahead.verb} {ahead.title}</span>{:else}{inside(last).join(" · ") ||
                      "Nothing open in it yet"}{/if}
                </li>{/if}
            </ul>
            <Button look="path" size="l" onclick={resume}>Continue<kbd>↵</kbd></Button>
          </section>{:else if fresh}<h1 class="ask">What are you learning?</h1>{/if}
        <Start bind:this={start} list={list ?? []} big={fresh} onenter={resume} ondown={() => recent?.focus()} />
        {#if fresh}<section class="tries" aria-label="Things to try">
            <h2 class="label">Or try one of these</h2>
            <ul>
              {#each tries as t (t.url)}<li>
                  <button onclick={() => void openLink(t.url, t.title).catch(fail)}>
                    <span class="ic"><t.icon size={16} strokeWidth={1.75} /></span><span class="cut">
                      {t.title}
                    </span><small>{t.note}</small>
                  </button>
                </li>{/each}
              {#if first}<li data-path={first.paths[0]}>
                  <button onclick={() => void openTopic(first)}>
                    <span class="ic"><Station state="new" size={14} /></span><span class="cut">
                      {first.title}
                    </span><small>First station, {roadmap.path(first.paths[0])?.name}</small>
                  </button>
                </li>{/if}
            </ul>
          </section>
        {:else if line && next.length > 1}<section class="next" data-path={line.id} aria-label="Next on {line.name}">
            <h2 class="label">Next on <button onclick={() => go("/map/" + line.id)}>{line.name}</button></h2>
            <ol>
              {#each next as t, i (t.id)}{const s = $derived(standingOf(t.id).state)}
                <li class={{ past: !i && s !== "new" }}>
                  <button onclick={() => go("/topic/" + t.id)}>
                    <Station state={s} size={16} ground="var(--bg)" /><span>{t.title.replace(/ \(.*\)$/, "")}</span>
                  </button>
                </li>{/each}
            </ol>
          </section>{/if}
        {#if waiting.length}<div class="waiting">
            {#each waiting as s (s.id)}<Lazy load={s.load} />{/each}
          </div>{/if}
        {#if rest.length}<Recent bind:this={recent} list={rest} onchange={change} onup={() => start?.focus()} />{/if}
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
  .waiting {
    border-top: 1px solid var(--line);
  }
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
    gap: 34px;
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
    }
  }
  .when {
    display: flex;
    align-items: center;
    gap: 8px;
    color: var(--ink-3);
  }
  .when i {
    width: 3px;
    height: 3px;
    border-radius: 50%;
    background: var(--ink-4);
  }
  h1 {
    margin-top: 9px;
    font: 650 30px/1.16 var(--sans);
    letter-spacing: -0.026em;
    overflow-wrap: anywhere;
  }
  .ask {
    margin: 0 0 -10px;
    font-size: 34px;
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
    gap: 9px;
    min-width: 0;
    color: var(--ink-2);
    font: 400 14px/1.45 var(--sans);
  }
  .last li > :global(svg) {
    flex: none;
    color: var(--ink-4);
  }
  code {
    font-size: 13px;
  }
  .last .num {
    margin-left: 2px;
    white-space: nowrap;
  }
  kbd {
    margin-left: 3px;
    font: 500 13px/1 var(--mono);
    opacity: 0.7;
  }
  h2 button {
    font: inherit;
    letter-spacing: inherit;
    text-transform: inherit;
    color: var(--path);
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
  .tries ul {
    margin-top: 8px;
  }
  .tries li button {
    display: flex;
    align-items: center;
    gap: 12px;
    width: calc(100% + 20px);
    height: 42px;
    margin: 0 -10px;
    padding: 0 10px;
    border-radius: var(--r-3);
    color: var(--ink);
    font: 450 14px/1.4 var(--sans);
  }
  .tries li button:hover {
    background: var(--hover);
  }
  .ic {
    display: grid;
    place-items: center;
    flex: none;
    width: 18px;
    color: var(--ink-3);
  }
  small {
    margin-left: auto;
    padding-left: 12px;
    color: var(--ink-4);
    font-size: 12.5px;
    white-space: nowrap;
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
      font-size: 25px;
    }
    .next ol {
      grid-template-columns: repeat(2, minmax(0, 1fr));
      row-gap: 16px;
    }
    .next li:nth-child(2)::before {
      background: linear-gradient(90deg, var(--path) 30%, transparent);
    }
  }
</style>

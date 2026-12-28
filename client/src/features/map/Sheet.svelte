<script lang="ts">
  // A topic beside the map: what it is, what is in it, and the way in.
  import { ArrowRight, Route, X } from "@lucide/svelte";
  import type { Topic } from "../../../../shared/types";
  import { setsOf } from "../../../../shared/progress";
  import { mark, progress, roadmap, standingOf } from "../../core/atlas.svelte";
  import { go } from "../../core/router.svelte";
  import Button from "../../ui/Button.svelte";
  import Station from "../topic/Station.svelte";
  import { nextStep, openTopic, said } from "../topic/topic";
  let {
    topic,
    line,
    onclose,
    onway,
    ontopic,
  }: {
    topic: Topic;
    /** The line it was opened on. */ line: string;
    onclose: () => void;
    onway?: () => void;
    ontopic: (id: string) => void;
  } = $props();
  const home = $derived(topic.paths.includes(line) ? line : topic.paths[0]);
  const at = $derived(standingOf(topic.id));
  const known = $derived(at.state === "known" || at.state === "fading");
  const next = $derived(nextStep(topic, progress.marks));
  const others = $derived(topic.paths.filter((p) => p !== home));
  const list = (ids: string[]) => ids.map((i) => roadmap.topic(i)).filter((t) => !!t);
  const count = (n: number, one: string) => `${n} ${one}${n === 1 ? "" : "s"}`;
  const sets = $derived(setsOf(topic));
  const inside = $derived(
    [
      [
        topic.parts.length && "Learn",
        count(at.lessons, "lesson"),
        [...new Set(topic.parts.map((p) => p.courseTitle))].join(", "),
      ],
      [
        topic.projects.length && "Build",
        count(topic.projects.length, "project"),
        topic.projects.map((p) => p.title).join(", "),
      ],
      [
        topic.practice.length && "Practice",
        count(
          sets.reduce((n, s) => n + s.problems.length, 0),
          "problem",
        ),
        sets.length === 1 ? sets[0].problems.map((p) => p.title).join(" · ") : sets.map((s) => s.title).join(", "),
      ],
      [
        topic.resources.length && "Read and watch",
        count(topic.resources.length, "source"),
        topic.resources
          .filter((r) => r.role.startsWith("primary"))
          .map((r) => r.title)
          .join(", "),
      ],
    ].filter((r) => r[0]) as [string, string, string][],
  );
  /** What the button names, and nothing in between: the topic itself is a tab beside it. */
  const begin = async () => openTopic(topic, { path: home, ...(next && !known && { thing: await next.open() }) });
  function know() {
    const to = !known;
    mark(topic.id, { done: to });
    said(to, topic.title, () => mark(topic.id, { done: !to }));
  }
</script>

<aside class="sheet" data-path={home} aria-label={topic.title}>
  <header>
    <button class="line" onclick={() => go(`/map/${home}/${topic.id}`, { still: true })}>
      <span class="sign small">{roadmap.path(home)?.code}</span>{roadmap.path(home)?.short}
    </button>{#each others as p (p)}<button
        class="also"
        data-path={p}
        aria-label={roadmap.path(p)?.name}
        title={roadmap.path(p)?.name}
        onclick={() => go(`/map/${p}/${topic.id}`, { still: true })}
      >
        <span class="sign small">{roadmap.path(p)?.code}</span>
      </button>{/each}<span class="gap"></span><Button
      look="quiet"
      size="s"
      icon={X}
      label="Close"
      keys="Escape"
      onclick={onclose}
    />
  </header>
  <div class="body">
    <h2>{topic.title}</h2>
    <p class="scope">{topic.scope}</p>
    <button class="state" aria-pressed={known} onclick={know}>
      <Station state={at.state} size={16} ground="var(--raised)" /><span class="cut">{at.why}</span><em>
        {known ? "Not yet" : "I know this"}
      </em>
    </button>
    <dl>
      {#each inside as [what, n, names] (what)}<div>
          <dt>{what}<span class="num">{n}</span></dt>
          <dd class="cut">{names}</dd>
        </div>{/each}
    </dl>
    {#each [["Needs", list(topic.needs)], ["Helps", list(topic.helps)], ["Opens", list(topic.opens)]] as const as [label, topics] (label)}{#if topics.length}<div
          class="near"
        >
          <h3 class="label">{label}</h3>
          <ul>
            {#each topics as t (t.id)}<li>
                <button data-path={t.paths[0]} onclick={() => ontopic(t.id)}>
                  <Station state={standingOf(t.id).state} size={12} ground="var(--raised)" /><span class="cut">
                    {t.title}
                  </span>
                </button>
              </li>{/each}
          </ul>
        </div>{/if}{/each}
  </div>
  <footer>
    <Button look="path" size="l" class="open" onclick={begin}>
      {#if next && !known}<span>{next.verb}</span><small class="cut">{next.title}</small>{:else}Open{/if}<ArrowRight
        size={16}
        strokeWidth={2}
      />
    </Button>
    <div class="more">
      <Button look="line" onclick={() => go("/topic/" + topic.id)}>Everything in it</Button>{#if onway && !known}<Button
          look="line"
          icon={Route}
          onclick={onway}
        >
          Show me the way
        </Button>{/if}
    </div>
  </footer>
</aside>

<style>
  aside {
    display: flex;
    flex-direction: column;
    width: 100%;
    height: 100%;
    overflow: hidden;
  }
  header {
    display: flex;
    align-items: center;
    gap: 4px;
    padding: 10px 8px 0 12px;
  }
  .gap {
    flex: 1;
  }
  .line,
  .also {
    display: flex;
    align-items: center;
    gap: 8px;
    height: 26px;
    padding: 0 8px 0 5px;
    border-radius: var(--r-2);
    color: var(--ink-3);
    font: var(--t-control);
  }
  .also {
    padding: 0 5px;
  }
  .line:hover,
  .also:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .body {
    flex: 1;
    overflow: auto;
    padding: 10px 18px 18px;
  }
  h2 {
    font: 600 20px/1.25 var(--sans);
    letter-spacing: -0.018em;
  }
  .scope {
    margin-top: 8px;
    color: var(--ink-3);
    font: 400 13.5px/1.55 var(--sans);
    text-wrap: pretty;
  }
  .state {
    display: flex;
    align-items: center;
    gap: 9px;
    width: calc(100% + 16px);
    height: 34px;
    margin: 14px -8px 0;
    padding: 0 8px;
    border-radius: var(--r-2);
    color: var(--ink-2);
  }
  .state span {
    flex: 1;
  }
  .state em {
    font: var(--t-control);
    color: var(--ink-4);
  }
  .state:hover {
    background: var(--hover);
  }
  .state:hover em {
    color: var(--ink);
  }
  dl {
    margin-top: 8px;
    border-top: 1px solid var(--line-2);
  }
  dl div {
    padding: 9px 0;
    border-bottom: 1px solid var(--line-2);
  }
  dt {
    display: flex;
    justify-content: space-between;
    color: var(--ink);
    font: var(--t-strong);
  }
  dd {
    margin-top: 1px;
    color: var(--ink-4);
    font-size: 12.5px;
  }
  .near {
    margin-top: 16px;
  }
  .label {
    margin-bottom: 3px;
  }
  li button {
    display: flex;
    align-items: center;
    gap: 9px;
    width: calc(100% + 16px);
    height: 27px;
    margin: 0 -8px;
    padding: 0 8px;
    border-radius: var(--r-2);
    color: var(--ink-2);
  }
  li button:hover {
    background: var(--hover);
    color: var(--ink);
  }
  footer {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: 8px;
    padding: 12px 14px 14px;
    border-top: 1px solid var(--line-2);
  }
  footer :global(.open) {
    width: 100%;
    min-width: 0;
    justify-content: flex-start;
    font-size: 13.5px;
  }
  small {
    flex: 1;
    min-width: 0;
    text-align: left;
    font: 450 12px/1.3 var(--sans);
    letter-spacing: 0;
  }
  .more {
    display: flex;
    gap: 8px;
  }
  .more :global(.b) {
    flex: 1;
    padding: 0 8px;
  }
</style>

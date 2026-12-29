<script lang="ts">
  // Everything about one topic: where it sits, what it is, what to do next, and all there is to learn, build, solve, read and watch.
  import { calm } from "../../core/calm";
  import { ArrowRight, BookOpen, Check, ChevronRight, Circle, FileText, Globe, Play, Undo2 } from "@lucide/svelte";
  import type { Knowledge } from "../../../../shared/review";
  import type { Resource, Topic } from "../../../../shared/types";
  import { finished, made, setsOf } from "../../../../shared/progress";
  import { api } from "../../core/api";
  import { mark, markAll, progress, roadmap, standingOf } from "../../core/atlas.svelte";
  import { desk, identify } from "../../core/desk.svelte";
  import { go } from "../../core/router.svelte";
  import { fail } from "../../core/toast.svelte";
  import Button from "../../ui/Button.svelte";
  import { tip } from "../../ui/tip";
  import Mistakes from "../hunt/Topic.svelte";
  import { goal } from "../map/goal.svelte";
  import { onward } from "../map/graph";
  import { around, layers, links } from "../map/layout";
  import { openRoute, routeOf } from "../route/route.svelte";
  import Junction from "./Junction.svelte";
  import { pieces } from "./prose";
  import Station from "./Station.svelte";
  import {
    exercise,
    kinds,
    lesson,
    nextStep,
    openThing,
    openTopic,
    problem,
    resource,
    roles,
    said,
    type Thing,
  } from "./topic";
  let { topic, line, page = $bindable() }: { topic: Topic; line: string; page?: HTMLElement } = $props();
  type Row = { ref: string; no?: string; title: string; note?: string; thing: () => Thing };
  type Group = { id: string; no?: string; title: string; note?: string; rows: Row[] };
  const home = $derived(topic.paths.includes(line) ? line : topic.paths[0]);
  const path = $derived(roadmap.path(home));
  const at = $derived(standingOf(topic.id));
  const known = $derived(at.state === "known" || at.state === "fading");
  const next = $derived(nextStep(topic, progress.marks));
  const mine = $derived(desk.ws?.topic === topic.id);
  // Once this is known: the next station on the way to the goal, or where the line goes from here.
  const onto = $derived(
    known && roadmap.atlas
      ? roadmap.topic(
          goal.next.find((t) => t !== topic.id) ?? onward(roadmap.atlas, home, (t) => standingOf(t).state, topic.id)[0],
        )
      : undefined,
  );
  const stage = $derived.by(() => {
    const a = roadmap.atlas;
    if (!a) return 0;
    const { own, guests } = around(a, home);
    const ids = [...guests, ...own];
    return (layers(ids, links(a, ids, new Set(own))).get(topic.id) ?? -1) + 1;
  });
  const sections = $derived<{ id: string; title: string; groups: Group[] }[]>(
    [
      {
        id: "learn",
        title: "Learn",
        groups: topic.parts.map((p) => ({
          id: `${p.course}/${p.no}`,
          no: String(p.no),
          title: p.title,
          note: p.courseTitle,
          rows: p.lessons.map((l) => ({ ref: l.ref, no: l.no, title: l.title, thing: () => lesson(l) })),
        })),
      },
      {
        id: "build",
        title: "Build",
        groups: topic.projects.map((p) => ({
          id: p.ref,
          title: p.title,
          rows: p.steps.map((s) => ({
            ref: s.ref,
            title: s.title,
            note: s.final ? "Final project" : "",
            thing: () => exercise(s),
          })),
        })),
      },
      {
        id: "practice",
        title: "Practice",
        groups: setsOf(topic).map((s) => ({
          id: s.ref,
          title: s.title,
          rows: s.problems.map((p) => ({ ref: p.ref, title: p.title, note: p.level, thing: () => problem(p) })),
        })),
      },
    ].filter((s) => s.groups.length),
  );
  const ends = (section: string, ref: string) =>
    section === "learn" ? finished(progress.marks[ref]) : made(progress.marks[ref]);
  const tally = (section: string, g: Group) => g.rows.filter((r) => ends(section, r.ref)).length;
  // The part you are in is open; you decide about the others.
  let folds = $state<Record<string, boolean>>({});
  const current = $derived.by(() => {
    for (const s of sections)
      for (const g of s.groups)
        if (
          g.rows.some((r) => !ends(s.id, r.ref)) &&
          (s.id === "learn" ? tally(s.id, g) > 0 || g.rows.some((r) => progress.marks[r.ref]?.opened) : false)
        )
          return g.id;
    return sections[0]?.groups[0]?.id;
  });
  /** Few problems need no group with a name, and nothing to unfold. */
  const plain = (s: { id: string; groups: Group[] }) =>
    s.id === "practice" && s.groups.length === 1 && s.groups[0].rows.length <= 15;
  const digits = (rows: Row[]) => Math.max(...rows.map((r) => r.no?.length ?? 0));
  const isOpen = (id: string) => folds[id] ?? id === current;
  const act = (t: Thing, e?: MouseEvent) =>
    desk.ws
      ? openThing(t, !!e && (e.ctrlKey || e.metaKey || e.button === 1))
      : openTopic(topic, { path: home, thing: t });
  // What the answers to its questions say. Asked each time the page opens, since reviews change it.
  let recall = $state.raw<Knowledge | null>(null);
  $effect(() => {
    const id = topic.id;
    recall = null;
    void api.get<Knowledge>("/review/knowledge/" + id).then(
      (k) => {
        if (topic.id === id) recall = k;
      },
      () => {},
    );
  });
  const askable = $derived(topic.questions > 0);
  const start = async () => {
    try {
      const t = next && (await next.open());
      if (mine && t) openThing(t);
      else await openTopic(topic, { path: home, thing: t ?? undefined });
    } catch (e) {
      fail(e);
    }
  };
  const see = (id: string) =>
    desk.ws ? desk.add({ kind: "topic", ref: id, title: roadmap.topic(id)!.title }) : go("/topic/" + id);
  function know() {
    const to = !known;
    mark(topic.id, { done: to });
    said(to, topic.title, () => mark(topic.id, { done: !to }));
  }
  const tick = (section: string, r: Row) =>
    mark(r.ref, ends(section, r.ref) ? { read: false, done: false, passed: false } : { done: true });
  const whole = (section: string, g: Group) => {
    const all = tally(section, g) === g.rows.length;
    markAll(
      Object.fromEntries(
        g.rows.map((r) => [r.ref, all ? { read: false, done: false, passed: false } : { done: true }]),
      ),
    );
  };
  const icon = (r: Resource) =>
    /video/.test(r.type) ? Play : /book/.test(r.type) ? BookOpen : /paper|article/.test(r.type) ? FileText : Globe;
  async function read(e: MouseEvent, what: () => Promise<Thing | null>) {
    if (e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    try {
      const x = await what();
      if (x) await act(x);
    } catch (x) {
      fail(x);
    }
  }
  const shelves = $derived(
    [
      { title: "Read and watch", list: topic.resources.filter((r) => r.role.startsWith("primary")) },
      { title: "More", list: topic.resources.filter((r) => !r.role.startsWith("primary")) },
    ].filter((s) => s.list.length),
  );
  let wordy = $state<Record<string, boolean>>({});
  // With room for two columns, where it sits stands beside what it is, and the lessons begin higher up.
  /** To one of the parts of this page, and the keys go along. */
  function jump(title: string) {
    const s = page?.querySelector<HTMLElement>(`section[aria-label="${title}"]`);
    s?.scrollIntoView({ block: "start", behavior: calm() ? "instant" : "smooth" });
    s?.querySelector<HTMLElement>("button, a")?.focus({ preventScroll: true });
  }
  let w = $state(0);
  const two = $derived(sections.length > 0 && w >= 1080);
  // When the two are nearly of a height, what follows them begins on the same line.
  let left = $state(0);
  let right = $state(0);
  const level = $derived(two && Math.abs(left - right) < 72 ? right - left : 0);
</script>

{#snippet sits()}{#if topic.needs.length || topic.helps.length || topic.opens.length}<div
      class="sits"
      bind:clientHeight={right}
      style:margin-bottom="{Math.max(0, -level)}px"
    >
      <Junction {topic} onpick={see} onmore={() => go(`/map/${home}/${topic.id}`)} />
    </div>{/if}{/snippet}
<div bind:this={page} bind:clientWidth={w} class="page" data-path={home} tabindex="-1">
  <article class={{ two }}>
    <div class="side">
      <header bind:clientHeight={left} style:margin-bottom="{Math.max(0, level)}px">
        <div class="eyebrow">
          <button onclick={() => go(`/map/${home}/${topic.id}`)} {@attach tip("Show it on the map")}>
            <span class="sign small">{path?.code}</span>{path?.name}
          </button>{#if stage}<i></i><span>Stage {stage}</span>{/if}
        </div>
        <h1>{topic.title}</h1>
        <p class="scope">{topic.scope}</p>
        <div class="do">
          {#if next && !known}<Button look="path" size="l" class="next" onclick={start}>
              <span>{next.verb}</span><small class="cut">{next.title}</small><ArrowRight size={16} strokeWidth={2} />
            </Button>{:else if at.state === "fading"}<Button
              look="path"
              size="l"
              onclick={() => go("/review?topic=" + topic.id)}
            >
              Review it
            </Button>{:else if !mine}<Button look="path" size="l" onclick={() => openTopic(topic, { path: home })}>
              Open
            </Button>{:else if onto}<Button
              look="path"
              size="l"
              class="next"
              onclick={() => openTopic(onto, onto.paths.includes(home) ? { path: home } : {})}
            >
              <span>Next</span><small class="cut">{onto.title}</small><ArrowRight size={16} strokeWidth={2} />
            </Button>{/if}
        </div>
        <div class="stand">
          <p class="eyebrow">
            <Station state={at.state} size={16} ground="var(--surface)" /><span>
              {at.why}{#if recall?.asked}&nbsp;· {recall.remembered} of {recall.asked} answers remembered{/if}
            </span>
          </p>
          <Button size="s" class="state" icon={known ? Undo2 : Check} onclick={know}>
            {known ? "Not known yet" : "I know this"}
          </Button>{#if askable}<Button
              size="s"
              about="A few questions from all over it. Nothing is counted."
              onclick={() => go(`/review?check=${topic.id}${desk.ws ? `&in=${desk.ws.id}` : ""}`)}
            >
              Check what I know
            </Button>{/if}
        </div>
      </header>
      {#if !two}{@render sits()}{/if}
      {#if sections.length + (shelves.length && !two ? 1 : 0) > 1}<nav class="parts" aria-label="On this page">
          {#each sections as s (s.id)}{const all = $derived(s.groups.reduce((n, g) => n + g.rows.length, 0)),
              n = $derived(s.groups.reduce((n, g) => n + tally(s.id, g), 0))}<button onclick={() => jump(s.title)}>
              {s.title}<span class="num">{n ? `${n} of ` : ""}{all}</span><i style:scale="{n / all} 1"></i>
            </button>{/each}{#if shelves.length && !two}<button onclick={() => jump(shelves[0].title)}>
              {shelves[0].title}<span class="num">{shelves[0].list.length}</span>
            </button>{/if}
        </nav>{/if}
      {#if sections.length}<div class="main">
          {#each sections as s (s.id)}<section aria-label={s.title}>
              <h2>{s.title}</h2>
              {#each s.groups as g (g.id)}{const bare = $derived(plain(s)),
                  open = $derived(bare || isOpen(g.id)),
                  n = $derived(tally(s.id, g))}
                <div class={["group", { open, bare }]}>
                  {#if !bare}<button class="head" aria-expanded={open} onclick={() => (folds[g.id] = !open)}>
                      <span class={["chev", { down: open }]}><ChevronRight size={14} /></span><span class="cut">
                        {g.title}
                      </span>{#if g.note && new Set(topic.parts.map((p) => p.course)).size > 1}<small class="cut">
                          {g.note}
                        </small>{/if}<span class="num">{n ? `${n} of ` : ""}{g.rows.length}</span>
                    </button>{/if}
                  {#if open}<ol>
                      {#each g.rows as r (r.ref)}{const done = $derived(ends(s.id, r.ref))}
                        <li class={{ done }}>
                          <button
                            class="row"
                            onclick={(e) => act(r.thing(), e)}
                            onauxclick={(e) => e.button === 1 && act(r.thing(), e)}
                          >
                            {#if r.no}<span class="num" style:min-width="{digits(g.rows)}ch">{r.no}</span>{/if}<span
                              class="cut"
                              {@attach tip(r.title.length > 60 ? r.title : "")}
                            >
                              {r.title}
                            </span>{#if r.note}<small>{r.note}</small>{/if}
                          </button><button
                            class="tick"
                            aria-pressed={done}
                            aria-label={done ? `Not done: ${r.title}` : `Done: ${r.title}`}
                            onclick={() => tick(s.id, r)}
                          >
                            {#if done}<Check size={14} strokeWidth={2.25} />{:else}<Circle
                                size={13}
                                strokeWidth={1.75}
                              />{/if}
                          </button>
                        </li>{/each}
                      {#if s.id === "learn"}{const c = $derived(routeOf(g.id.split("/")[0]))}{#if c}<li class="whole">
                            <button onclick={() => (desk.ws ? void openRoute(c) : go("/route/" + c.id))}>
                              The whole course: {c.title}<ArrowRight size={13} strokeWidth={1.75} />
                            </button>
                          </li>{/if}{/if}
                      <li class="all">
                        <button onclick={() => whole(s.id, g)}>
                          {n === g.rows.length ? "Mark none of these as done" : "Mark all as done"}
                        </button>
                      </li>
                    </ol>{/if}
                </div>{/each}
            </section>{/each}
          <Mistakes {topic} />
        </div>{/if}
    </div>
    <div class="side">
      {#if two}{@render sits()}{/if}
      <div class="shelf">
        {#each shelves as s (s.title)}<section aria-label={s.title}>
            <h2>{s.title}</h2>
            <ul>
              {#each s.list as r (r.url + r.title)}{const Icon = $derived(icon(r)),
                  key = $derived(r.url + r.title)}
                <li>
                  <a href={r.url} target="_blank" rel="noopener" onclick={(e) => read(e, () => resource(r))}>
                    <Icon size={15} strokeWidth={1.75} /><b>{r.title}</b>
                  </a>
                  <p class="by">{[r.by, kinds[r.type] ?? "", r.free ? "" : "Paid"].filter(Boolean).join(" · ")}</p>
                  {#if r.use}<div class={["use", { full: wordy[key] }]}>
                      <button
                        aria-label={wordy[key] ? "Show less" : "Show all of it"}
                        aria-expanded={!!wordy[key]}
                        onclick={() => (wordy[key] = !wordy[key])}
                      ></button>
                      <p>
                        {#if !r.role.startsWith("primary")}<em>
                            {`${roles[r.role] ?? r.role}. `}
                          </em>{/if}{#each pieces(r.use) as x, i (i)}{#if x.url}<a
                              href={x.url}
                              target="_blank"
                              rel="noopener"
                              {@attach tip(x.url)}
                              onclick={(e) => read(e, () => identify(x.url!))}
                            >
                              {x.text}
                            </a>{:else if x.code}<code>{x.text}</code>{:else}{x.text}{/if}{/each}
                      </p>
                    </div>{/if}
                </li>{/each}
            </ul>
          </section>{/each}
      </div>
    </div>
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
  article,
  .side {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    align-content: start;
    gap: 36px;
  }
  article {
    max-width: 760px;
    margin: 0 auto;
    padding: 34px 36px 80px;
  }
  .two {
    grid-template-columns: minmax(0, 1fr) 384px;
    column-gap: 72px;
    max-width: 1200px;
    padding-top: 48px;
  }
  .two .sits {
    padding-top: 5px;
  }
  .eyebrow button {
    display: flex;
    align-items: center;
    gap: 8px;
    height: 26px;
    margin-left: -5px;
    padding: 0 8px 0 5px;
    margin-right: -8px;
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
    margin-top: 22px;
  }
  .do :global(.next) {
    max-width: 100%;
    min-width: 0;
  }
  .do :global(.next > svg) {
    flex: none;
  }
  small {
    font: 450 12.5px/1.3 var(--sans);
    letter-spacing: 0;
  }
  .do :global(.next small) {
    min-width: 0;
  }
  .stand {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    margin-top: 16px;
  }
  .stand p {
    margin-right: 10px;
  }
  article:not(.two) .sits {
    padding: 22px 0;
    border: solid var(--line);
    border-width: 1px 0;
  }
  h2 {
    margin-bottom: 8px;
    font: 600 17px/1.3 var(--sans);
    letter-spacing: -0.015em;
  }
  section + section {
    margin-top: 34px;
  }
  section {
    scroll-margin-top: 58px;
  }
  /* What there is here, and how much of it is done. It stays in sight on the way down. */
  .parts {
    position: sticky;
    z-index: 3;
    top: 0;
    display: flex;
    gap: 4px;
    margin: -6px -10px -18px;
    padding: 6px 0;
    background: var(--surface);
    border-bottom: 1px solid var(--line);
  }
  .parts button {
    position: relative;
    display: flex;
    align-items: center;
    gap: 8px;
    height: 32px;
    padding: 0 10px;
    border-radius: var(--r-2);
    color: var(--ink-2);
    font: var(--t-strong);
    white-space: nowrap;
  }
  .parts button:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .parts i {
    position: absolute;
    left: 10px;
    right: 10px;
    bottom: -7px;
    height: 2px;
    transform-origin: left;
    background: var(--path);
  }
  .group {
    border-top: 1px solid var(--line);
  }
  .group:last-child {
    border-bottom: 1px solid var(--line);
  }
  .bare ol {
    padding-top: 6px;
  }
  .bare .row {
    padding-left: 8px;
  }
  .head {
    display: flex;
    align-items: center;
    gap: 8px;
    width: 100%;
    height: 42px;
    color: var(--ink);
    font: 500 14px/1.4 var(--sans);
  }
  .head small {
    flex: 0 1 auto;
    color: var(--ink-4);
  }
  .head .num {
    margin-left: auto;
    padding-left: 8px;
    white-space: nowrap;
  }
  .head:hover .chev {
    color: var(--ink);
  }
  .chev {
    display: grid;
    place-items: center;
    width: 16px;
    margin-left: -2px;
    color: var(--ink-4);
    transition: rotate var(--fast);
  }
  .down {
    rotate: 90deg;
  }
  ol {
    padding-bottom: 10px;
  }
  li {
    position: relative;
  }
  ol li {
    display: flex;
    align-items: center;
    margin: 0 -8px;
    border-radius: var(--r-2);
  }
  ol li:hover {
    background: var(--hover);
  }
  .row {
    display: flex;
    align-items: center;
    gap: 12px;
    flex: 1;
    min-width: 0;
    min-height: 32px;
    padding: 0 4px 0 30px;
    color: var(--ink-2);
    font: 400 14px/1.4 var(--sans);
  }
  .row .num {
    flex: none;
  }
  .row small {
    margin-left: auto;
    color: var(--ink-4);
    white-space: nowrap;
  }
  li:hover .row {
    color: var(--ink);
  }
  .done .row {
    color: var(--ink-3);
  }
  .tick {
    display: grid;
    place-items: center;
    flex: none;
    width: 32px;
    height: 32px;
    border-radius: var(--r-2);
    color: var(--ink-4);
    opacity: 0;
  }
  li:hover .tick,
  .tick:focus-visible,
  .done .tick {
    opacity: 1;
  }
  .done .tick {
    color: var(--path);
  }
  .tick:hover {
    color: var(--ink);
  }
  .whole button {
    display: flex;
    align-items: center;
    gap: 7px;
    height: 30px;
    padding: 0 30px;
    color: var(--ink-3);
    font: 400 13px/1.4 var(--sans);
  }
  .whole button:hover {
    color: var(--ink);
  }
  .all {
    opacity: 0;
  }
  ol:hover .all,
  .all:focus-within {
    opacity: 1;
  }
  .all button {
    height: 28px;
    padding: 0 30px;
    color: var(--ink-4);
    font-size: 12.5px;
  }
  .all button:hover {
    color: var(--ink);
  }
  ol .all:hover,
  ol .whole:hover {
    background: none;
  }
  .shelf li {
    padding: 11px 0 12px;
    border-top: 1px solid var(--line);
  }
  .shelf li:last-child {
    border-bottom: 1px solid var(--line);
  }
  li > a {
    display: flex;
    align-items: baseline;
    gap: 9px;
    color: var(--ink-4);
    text-decoration: none;
  }
  li > a > :global(svg) {
    flex: none;
    translate: 0 2px;
  }
  b {
    color: var(--ink);
    font: 550 14px/1.45 var(--sans);
    letter-spacing: -0.005em;
  }
  li > a:hover b {
    text-decoration: underline;
    text-decoration-color: var(--path);
    text-underline-offset: 3px;
    text-decoration-thickness: 1.5px;
  }
  li > a:hover {
    color: var(--path);
  }
  .by {
    margin: 1px 0 0 24px;
    color: var(--ink-4);
    font-size: 12.5px;
  }
  /* A click on the text shows all of it, a click on a link in it follows the link: the button lies under the text. */
  .use {
    position: relative;
    margin: 5px 0 0 24px;
    color: var(--ink-3);
    font: 400 13px/1.55 var(--sans);
  }
  .use button {
    position: absolute;
    inset: 0;
  }
  .use p {
    position: relative;
    display: -webkit-box;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 3;
    line-clamp: 3;
    overflow: hidden;
    text-wrap: pretty;
    overflow-wrap: anywhere;
    pointer-events: none;
  }
  .full p {
    -webkit-line-clamp: none;
    line-clamp: none;
  }
  .use em {
    font-style: normal;
    color: var(--ink-2);
  }
  .use code {
    font: 12px var(--mono);
  }
  .use:hover {
    color: var(--ink-2);
  }
  .use a {
    color: var(--ink-2);
    text-decoration: underline;
    text-decoration-color: var(--ink-4);
    text-underline-offset: 3px;
    pointer-events: auto;
  }
  .use a:hover {
    color: var(--ink);
    text-decoration-color: currentColor;
  }
  @container (width < 560px) {
    article {
      gap: 26px;
      padding: 24px 18px 60px;
    }
    h1 {
      font-size: 24px;
    }
    .row {
      padding-left: 24px;
      gap: 9px;
    }
    .do :global(.next) {
      width: 100%;
      justify-content: flex-start;
    }
    .do :global(.next > svg) {
      margin-left: auto;
    }
  }
</style>

<script lang="ts">
  // The line you are on, with this topic open: a table of contents that always shows where you are.
  // The colored line runs through all of it. A dot on it marks the lesson in front of you.
  import { tick } from "svelte";
  import { Check, ChevronRight } from "@lucide/svelte";
  import type { Topic, WorkspaceCard } from "../../../../shared/types";
  import { finished, made, setsOf } from "../../../../shared/progress";
  import { api } from "../../core/api";
  import { loadProgress, progress, roadmap, standingOf } from "../../core/atlas.svelte";
  import { desk } from "../../core/desk.svelte";
  import { on } from "../../core/events.svelte";
  import { go } from "../../core/router.svelte";
  import { fail } from "../../core/toast.svelte";
  import { tip } from "../../ui/tip";
  import Station from "../topic/Station.svelte";
  import { exercise, lesson, openResource, openThing, problem, type Thing } from "../topic/topic";
  void roadmap.load();
  void loadProgress();
  const topic = $derived(roadmap.topic(desk.ws?.topic));
  const line = $derived(topic && topic.paths.includes(desk.ws?.path ?? "") ? desk.ws!.path! : topic?.paths[0]);
  const path = $derived(roadmap.path(line));
  const stops = $derived((path?.topics ?? []).map((t) => roadmap.topic(t)).filter((t) => !!t));
  const at = $derived(stops.findIndex((t) => t.id === topic?.id));
  const NEAR = 2;
  let all = $state({ before: false, after: false });
  let spaces = $state.raw(new Map<string, string>());
  let nav = $state<HTMLElement>();
  const look = () =>
    api.get<WorkspaceCard[]>("/workspaces").then(
      (l) => (spaces = new Map(l.filter((w) => w.topic).map((w) => [w.topic!, w.id]))),
      () => {},
    );
  void look();
  $effect(() => on("workspaces", look));
  const before = $derived(all.before ? stops.slice(0, at) : stops.slice(Math.max(0, at - NEAR), at));
  const after = $derived(all.after ? stops.slice(at + 1) : stops.slice(at + 1, at + 1 + NEAR));

  type Row = { ref: string; no?: string; title: string; thing: () => Thing };
  type Part = { id: string; title: string; note?: string; rows: Row[] };
  const sections = $derived(
    !topic
      ? []
      : [
          {
            id: "learn",
            title: "Learn",
            parts: topic.parts.map((p): Part => ({
              id: `${p.course}/${p.no}`,
              title: p.title,
              note: p.courseTitle,
              rows: p.lessons.map((l) => ({ ref: l.ref, no: l.no, title: l.title, thing: () => lesson(l) })),
            })),
          },
          {
            id: "build",
            title: "Build",
            parts: topic.projects.map((p): Part => ({
              id: p.ref,
              title: p.title,
              rows: p.steps.map((s) => ({ ref: s.ref, title: s.title, thing: () => exercise(s) })),
            })),
          },
          {
            id: "practice",
            title: "Practice",
            parts: setsOf(topic).map((s): Part => ({
              id: s.ref,
              title: s.title,
              rows: s.problems.map((p) => ({ ref: p.ref, title: p.title, thing: () => problem(p) })),
            })),
          },
        ].filter((s) => s.parts.length),
  );
  const ends = (section: string, ref: string) => (section === "learn" ? finished : made)(progress.marks[ref]);
  const done = (section: string, p: Part) => p.rows.filter((r) => ends(section, r.ref)).length;
  const front = $derived(desk.source?.ref ?? "");
  const where = $derived(sections.flatMap((s) => s.parts).find((p) => p.rows.some((r) => r.ref === front))?.id ?? "");
  const next = $derived(
    sections.flatMap((s) => s.parts.map((p) => ({ id: p.id, left: done(s.id, p) < p.rows.length }))).find((p) => p.left)
      ?.id ?? "",
  );
  // What is unfolded is remembered with the workspace. The part you are in unfolds by itself, and beside the topic's own
  // page the one to go on with. Beside anything else the list stays as it is.
  const idle = $derived(!desk.source || desk.source.kind === "topic");
  const isOpen = (id: string) => desk.ws?.folds?.[id] ?? id === (where || (idle ? next : ""));
  const fold = (id: string, open: boolean) => desk.set({ folds: { ...desk.ws?.folds, [id]: open } });
  /** What unfolds comes into view, as much of it as there is room for below its title. */
  const unfold = async (id: string, title: HTMLElement) => {
    fold(id, true);
    await tick();
    for (const e of [title.closest(".part"), title]) e?.scrollIntoView({ block: "nearest" });
  };
  let last = "";
  $effect(() => {
    const now = front;
    const part = where;
    if (!now || now === last || !nav) return;
    last = now;
    if (part && !isOpen(part)) fold(part, true);
    void tick().then(() => nav?.querySelector('[aria-current="true"]')?.scrollIntoView({ block: "nearest" }));
  });
  const digits = (p: Part) => Math.max(...p.rows.map((r) => r.no?.length ?? 0));
  function jump(t: Topic) {
    const id = spaces.get(t.id);
    if (id) go("/w/" + id);
    else desk.add({ kind: "topic", ref: t.id, title: t.title });
  }
  const open = (t: Thing, e: MouseEvent) => openThing(t, e.ctrlKey || e.metaKey || e.button === 1);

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
      else step(rows.findLastIndex((r, k) => k < i && r.hasAttribute("aria-expanded")));
    } else if (e.key.length === 1 && /\S/.test(e.key))
      step(
        ((n) => (n < 0 ? i : n))(
          [...rows.keys()].find(
            (k) =>
              k > i &&
              rows[k]
                .textContent!.trim()
                .replace(/^[\d.\s]+/, "")
                .toLowerCase()
                .startsWith(e.key.toLowerCase()),
          ) ?? -1,
        ),
      );
    else return;
    e.preventDefault();
    e.stopPropagation();
  }
</script>

{#snippet stop(t: Topic)}<li role="none">
    <button
      class="stop"
      data-row
      role="treeitem"
      aria-level={1}
      aria-selected={false}
      tabindex="-1"
      onclick={() => jump(t)}
    >
      <span class="dot"><Station state={standingOf(t.id).state} size={12} /></span><span class="cut">{t.title}</span>
    </button>
  </li>{/snippet}
{#if topic && path}
  <div class="rail" bind:this={nav} data-path={line}>
    <button class="line" onclick={() => go(`/map/${line}/${topic.id}`)} {@attach tip("Show it on the map")}>
      <span class="sign small">{path.code}</span><span class="cut">{path.name}</span>
    </button>
    <ol
      class={{ first: at <= 0, final: at === stops.length - 1 }}
      role="tree"
      tabindex="-1"
      aria-label="{path.name}, {topic.title}"
      onkeydown={key}
    >
      {#if at > NEAR}<li role="none">
          <button
            class="stop rest"
            data-row
            role="treeitem"
            aria-level={1}
            aria-selected={false}
            tabindex="-1"
            aria-expanded={all.before}
            onclick={() => (all.before = !all.before)}
          >
            <span class="dot"><i></i></span>{all.before ? "Fewer" : `${at - NEAR} earlier`}
          </button>
        </li>{/if}
      {#each before as t (t.id)}{@render stop(t)}{/each}
      <li class="now" role="none">
        <button
          class="stop here"
          data-row
          role="treeitem"
          aria-level={1}
          aria-selected={false}
          tabindex="0"
          onclick={() => desk.add({ kind: "topic", ref: topic.id, title: topic.title })}
        >
          <span class="dot"><Station state={standingOf(topic.id).state} size={16} /></span><span class="cut">
            {topic.title}
          </span>
        </button>
        {#each sections as s (s.id)}<div class="label">{s.title}</div>
          {#each s.parts as p (p.id)}{const wide = $derived(isOpen(p.id)),
              n = $derived(done(s.id, p))}
            <div class="part">
              <button
                class={["fold", { wide }]}
                data-row
                role="treeitem"
                aria-level={2}
                aria-selected={false}
                tabindex="-1"
                aria-expanded={wide}
                onclick={(e) => (wide ? fold(p.id, false) : unfold(p.id, e.currentTarget))}
                {@attach tip(p.note ?? "")}
              >
                <span class="two">{p.title}</span><small>
                  {n === p.rows.length
                    ? ""
                    : n
                      ? `${n}/${p.rows.length}`
                      : p.rows.length}{#if n === p.rows.length}<Check size={12} strokeWidth={2.25} />{/if}
                </small><ChevronRight size={12} />
              </button>
              {#if wide}{#each p.rows as r (r.ref)}{const here = $derived(r.ref === front),
                    did = $derived(ends(s.id, r.ref))}<button
                    class={["row", { did }]}
                    data-row
                    role="treeitem"
                    aria-level={3}
                    aria-selected={here}
                    tabindex="-1"
                    aria-current={here ? "true" : undefined}
                    onclick={(e) => open(r.thing(), e)}
                    onauxclick={(e) => e.button === 1 && open(r.thing(), e)}
                  >
                    {#if r.no}<span class="num" style:min-width="{digits(p)}ch">{r.no}</span>{/if}<span class="two">
                      {r.title}
                    </span>{#if did}<Check size={12} strokeWidth={2.25} aria-label="Done" />{/if}
                  </button>{/each}{/if}
            </div>{/each}{/each}
        {#if topic.resources.length}{const wide = $derived(isOpen("sources"))}
          <div class="label">Read and watch</div>
          <div class="part">
            {#each wide ? topic.resources : topic.resources.slice(0, 2) as r (r.url + r.title)}<button
                class="row"
                data-row
                role="treeitem"
                aria-level={2}
                aria-selected={desk.source?.url === r.url}
                tabindex="-1"
                aria-current={desk.source?.url === r.url ? "true" : undefined}
                onclick={() => openResource(r)}
              >
                <span class="two">{r.title}</span>
              </button>{/each}{#if topic.resources.length > 2}<button
                class="row more"
                data-row
                role="treeitem"
                aria-level={2}
                aria-selected={false}
                tabindex="-1"
                aria-expanded={wide}
                onclick={() => fold("sources", !wide)}
              >
                {wide ? "Fewer" : `${topic.resources.length - 2} more`}
              </button>{/if}
          </div>{/if}
      </li>
      {#each after as t (t.id)}{@render stop(t)}{/each}
      {#if stops.length - at - 1 > NEAR}<li role="none">
          <button
            class="stop rest"
            data-row
            role="treeitem"
            aria-level={1}
            aria-selected={false}
            tabindex="-1"
            aria-expanded={all.after}
            onclick={() => (all.after = !all.after)}
          >
            <span class="dot"><i></i></span>{all.after ? "Fewer" : `${stops.length - at - 1 - NEAR} later`}
          </button>
        </li>{/if}
    </ol>
  </div>
{:else if roadmap.error}<p>
    {roadmap.error} <button onclick={() => void roadmap.load().catch(fail)}>Try again</button>
  </p>{/if}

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
  ol {
    outline: none;
    position: relative;
    padding-top: 7px;
  }
  li {
    position: relative;
  }
  ol > li::before {
    content: "";
    position: absolute;
    left: 18px;
    top: 0;
    bottom: 0;
    width: 2px;
    background: var(--path);
  }
  ol > li:first-child::before {
    top: 15px;
  }
  ol > li:last-child::before {
    bottom: 15px;
  }
  ol > li:first-child:last-child::before {
    top: 20px;
  }
  .final > li:last-child::before {
    bottom: 0;
  }
  .now::before {
    opacity: 1;
  }
  .stop {
    position: relative;
    gap: 9px;
    height: 29px;
    padding: 0 12px 0 11px;
    color: var(--ink-4);
    font: 400 13px/1 var(--sans);
  }
  .stop:hover {
    color: var(--ink);
  }
  .stop .cut {
    line-height: 1.35;
  }
  .dot {
    display: grid;
    place-items: center;
    flex: none;
    width: 16px;
  }
  .dot i {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--path);
    box-shadow: 0 0 0 3px var(--bg);
  }
  .here {
    position: sticky;
    z-index: 3;
    top: var(--h-tabs);
    height: 40px;
    background: linear-gradient(var(--bg) 37px, transparent); /* as far as the headings that stay below it */
    color: var(--ink);
    font: 600 14px/1 var(--sans);
    letter-spacing: -0.012em;
  }
  .here::before {
    content: "";
    position: absolute;
    left: 18px;
    top: 0;
    bottom: 0;
    width: 2px;
    background: var(--path);
  }
  .first .here::before {
    top: 50%;
  }
  .here > * {
    position: relative;
  }
  .label {
    padding: 13px 12px 4px 36px;
  }
  .part {
    padding: 0 6px 0 28px;
  }
  .fold,
  .row {
    scroll-margin: 128px 0 40px;
    gap: 7px;
    min-height: 27px;
    padding: 5px 8px;
    border-radius: var(--r-2);
    color: var(--ink-2);
    font: 450 13px/1.32 var(--sans);
  }
  .fold {
    position: sticky;
    z-index: 2;
    top: 73px;
    background: var(--bg);
  }
  .fold:hover,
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
    text-align: left;
    text-wrap: pretty;
  }
  .fold > :global(svg) {
    flex: none;
    margin-right: -3px;
    color: var(--ink-4);
    transition: rotate var(--fast);
  }
  .wide > :global(svg) {
    rotate: 90deg;
  }
  small {
    display: flex;
    color: var(--ink-4);
    font: 400 11px/1 var(--mono);
  }
  small :global(svg),
  .did > :global(svg) {
    flex: none;
    color: var(--path);
  }
  .did > :global(svg) {
    align-self: center;
  }
  /* Titles, numbers and names of parts begin on one line; only what a number names is set in. */
  .row {
    position: relative;
    align-items: baseline;
    gap: 10px;
    color: var(--ink-3);
    font-weight: 400;
  }
  .row .num {
    flex: none;
    font-size: 11px;
  }
  .more {
    color: var(--ink-4);
  }
  .did {
    color: var(--ink-4);
  }
  [aria-current="true"],
  [aria-current="true"]:hover {
    background: var(--path-soft);
    color: var(--ink);
  }
  [aria-current="true"] .num {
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
    border-radius: 50%;
    background: var(--ink);
    border: 2.5px solid var(--path);
    box-shadow: 0 0 0 3px var(--bg);
  }
  p {
    padding: 14px;
    color: var(--ink-3);
  }
  p button {
    display: inline;
    width: auto;
    color: var(--ink);
    text-decoration: underline;
  }
</style>

<script lang="ts">
  // The stages and steps of a route to choose from: a tick at each, every name can be written in, and the links open below a step.
  // With `full` the reader builds: they can move, add and name whatever they like.
  import {
    ArrowDown,
    ArrowUp,
    Check,
    ChevronRight,
    Ellipsis,
    GripVertical,
    Link2,
    Minus,
    Plus,
    X,
  } from "@lucide/svelte";
  import { flushSync } from "svelte";
  import type { LinkKind } from "../../../../shared/course";
  import Button from "../../ui/Button.svelte";
  import { grab } from "../../ui/grab";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { tip } from "../../ui/tip";
  import { siteOf } from "./course.svelte";
  import { isOn, type Draft, type Link, type Stage, type Step } from "./draft.svelte";
  import { long, looks, room } from "./kinds";
  let { draft, full = false }: { draft: Draft; full?: boolean } = $props();
  // So many that nobody reads them one below the other: the first stage shows how it is, and a line of each what is in it.
  // svelte-ignore state_referenced_locally
  const many = draft.steps.length > 90 && draft.stages.length > 3;
  let folds = $state<Record<number, boolean>>({});
  const isOpen = (g: Stage) => folds[g.id] ?? (!many || g === draft.stages[0]);
  /** The step whose links are shown, and the one that gets another. */
  let wide = $state(0);
  let more = $state(0);
  let list: HTMLElement;

  const groups = (links: Link[]) =>
    [
      ...Map.groupBy(
        links.filter((l) => l.on),
        (l) => l.kind,
      ),
    ] as [LinkKind, Link[]][];
  const count = (l: Link[]) => (l.length > 1 ? String(l.length) : l[0].seconds ? long(l[0].seconds) : "");
  /** Enter goes to the next name, as in a list. */
  function key(e: KeyboardEvent & { currentTarget: HTMLElement }) {
    if (e.isComposing) return;
    const by =
      e.key === "Enter" || (e.key === "ArrowDown" && !e.altKey) ? 1 : e.key === "ArrowUp" && !e.altKey ? -1 : 0;
    if (e.key === "Escape") return e.currentTarget.blur();
    if (!by) return;
    e.preventDefault();
    const names = [...list.querySelectorAll<HTMLElement>(".name")];
    names[names.indexOf(e.currentTarget) + by]?.focus();
  }

  /* ── Moving: by its handle, with the pointer or the arrow keys ── */
  let held = $state(0);
  function hold(e: PointerEvent, s: Step) {
    if (e.button) return;
    e.preventDefault();
    (e.currentTarget as HTMLElement).focus();
    held = s.id;
    const page = list.closest<HTMLElement>(".page")!;
    let y = e.clientY;
    const over = () => {
      const x = list.getBoundingClientRect().left + 120;
      const at = document.elementsFromPoint(x, y).find((n) => n.closest("[data-step], [data-stage]"));
      const row = at?.closest<HTMLElement>("[data-step]");
      if (row) {
        const r = row.getBoundingClientRect();
        // Only past its middle: rows of different heights would jump back and forth.
        const self = list.querySelector(`[data-step="${held}"]`)!.getBoundingClientRect();
        const after = y > r.top + r.height / 2;
        if (self.top < r.top === after) draft.put(held, { step: Number(row.dataset.step), after });
      } else if (at) draft.put(held, { stage: Number(at.closest<HTMLElement>("[data-stage]")!.dataset.stage) });
    };
    // Near an edge the page rolls on by itself.
    const roll = setInterval(() => {
      const r = page.getBoundingClientRect();
      const by = y < r.top + 90 ? -12 : y > r.bottom - 60 ? 12 : 0;
      if (by) {
        page.scrollBy(0, by);
        over();
      }
    }, 16);
    const move = (e: PointerEvent) => {
      y = e.clientY;
      over();
    };
    const end = () => {
      held = 0;
      clearInterval(roll);
      removeEventListener("pointermove", move);
      for (const n of ["pointerup", "pointercancel", "blur"]) removeEventListener(n, end);
    };
    addEventListener("pointermove", move);
    for (const n of ["pointerup", "pointercancel", "blur"]) addEventListener(n, end);
  }
  function shove(e: KeyboardEvent, s: Step) {
    const by = { ArrowUp: -1, ArrowDown: 1 }[e.key] as 1 | -1 | undefined;
    if (!by) return;
    e.preventDefault();
    draft.move(s.id, by);
    flushSync();
    // Whoever moves loses the keys, and in another stage it is another row.
    const grip = list.querySelector<HTMLElement>(`[data-step="${s.id}"] .grip`);
    grip?.focus({ preventScroll: true });
    grip?.scrollIntoView({ block: "nearest" });
  }

  const menu = (s: Step, g: Stage): Item[] => [
    { label: "Add a link", icon: Link2, run: () => ((wide = s.id), (more = s.id)) },
    { label: "Move up", icon: ArrowUp, run: () => draft.move(s.id, -1) },
    { label: "Move down", icon: ArrowDown, run: () => draft.move(s.id, 1) },
    isOn(s)
      ? { label: "Leave it out", icon: X, run: () => draft.tick([s], false) }
      : { label: "Take it in", icon: Check, run: () => draft.tick([s], true) },
    ...(draft.stages.length > 1
      ? ([
          "line",
          { heading: "Move to" },
          ...draft.stages
            .filter((x) => x !== g)
            .slice(0, 12)
            .map((x) => ({ label: x.title || "Untitled", run: () => draft.put(s.id, { stage: x.id }) })),
        ] as Item[])
      : []),
  ];
  const stageMenu = (g: Stage): Item[] => [
    { label: "Move up", icon: ArrowUp, disabled: g === draft.stages[0], run: () => draft.shift(g, -1) },
    { label: "Move down", icon: ArrowDown, disabled: g === draft.stages.at(-1), run: () => draft.shift(g, 1) },
  ];

  /** What is written below a stage. Several lines are several steps. */
  function add(g: Stage, box: HTMLInputElement, text = box.value) {
    for (const t of text.split("\n").map((x) => x.trim())) if (t) draft.add(g, t);
    box.value = "";
    requestAnimationFrame(() => box.scrollIntoView({ block: "nearest" }));
  }
  function newStage() {
    const g = draft.stage();
    requestAnimationFrame(() => list.querySelector<HTMLElement>(`[data-stage="${g.id}"] .name`)?.focus());
  }
</script>

{#snippet tick(on: boolean, label: string, turn: () => void, some = false)}
  <button class="tick" role="checkbox" aria-checked={some ? "mixed" : on} aria-label={label} onclick={turn}>
    <i>
      {#if some}<Minus size={11} strokeWidth={3} />{:else if on}<Check size={11} strokeWidth={3} />{/if}
    </i>
  </button>
{/snippet}

<ol class={["stages", { full, held, many }]} style:--no={room(draft.steps)} bind:this={list}>
  {#each draft.stages as g (g.id)}{const on = $derived(g.steps.filter(isOn).length),
      open = $derived(isOpen(g))}
    <li class={["stage", { off: g.steps.length > 0 && !on }]}>
      <div class="head" data-stage={g.id}>
        {#if g.steps.length}{@render tick(
            on === g.steps.length,
            `All of ${g.title}`,
            () => draft.tick(g.steps, on < g.steps.length),
            on > 0 && on < g.steps.length,
          )}{:else if draft.stages.length < 2}<i></i>{:else}<button
            class="tick"
            aria-label="Remove this stage"
            onclick={() => draft.stages.splice(draft.stages.indexOf(g), 1)}
          >
            <X size={14} strokeWidth={1.75} />
          </button>{/if}
        <textarea
          class="name"
          rows="1"
          bind:value={g.title}
          maxlength="300"
          placeholder="Name of the stage"
          aria-label="Name of the stage"
          spellcheck="false"
          onkeydown={key}></textarea>
        {#if full}<span class="side">
            <Menu items={() => stageMenu(g)} align="end">
              {#snippet button({ toggle })}<Button
                  look="quiet"
                  size="s"
                  icon={Ellipsis}
                  label="More"
                  onclick={toggle}
                />{/snippet}
            </Menu>
          </span>{/if}
        <button class="fold" aria-expanded={open} onclick={() => (folds[g.id] = !open)}>
          <span class="num">{on < g.steps.length ? `${on} of ${g.steps.length}` : on || ""}</span><ChevronRight
            size={14}
            strokeWidth={1.75}
            aria-label={open ? "Fold" : "Unfold"}
          />
        </button>
        {#if !open}<button class="inside cut" tabindex="-1" onclick={() => (folds[g.id] = true)}>
            {g.steps
              .filter(isOn)
              .map((s) => s.title)
              .join(", ")}
          </button>{/if}
      </div>
      {#if open}<ol class="steps">
          {#each g.steps as s (s.id)}{const wanted = $derived(isOn(s))}
            <li class={["row", { off: !wanted, held: held === s.id }]} data-step={s.id}>
              {#if full}<button
                  class="grip"
                  aria-label="Move {s.title}. The arrow keys move it too"
                  onpointerdown={(e) => hold(e, s)}
                  onkeydown={(e) => shove(e, s)}
                >
                  <GripVertical size={14} strokeWidth={1.75} />
                </button>{/if}
              {@render tick(wanted, s.title, () => draft.tick([s], !wanted))}
              <span class="no">{s.no ?? ""}</span>
              <textarea
                class="name"
                rows="1"
                bind:value={s.title}
                maxlength="300"
                placeholder="Name of the step"
                aria-label="Name of the step"
                spellcheck="false"
                onkeydown={key}></textarea>
              {#if s.links.length}<button
                  class="links"
                  aria-expanded={wide === s.id}
                  aria-label="Links of {s.title}"
                  onclick={() => ((wide = wide === s.id ? 0 : s.id), (more = 0))}
                >
                  {#each groups(s.links) as [kind, l] (kind)}{const K = $derived(looks[kind])}<span
                      class={{ bare: !count(l) }}
                      {@attach tip(l.length > 1 ? K.many : K.one)}
                    >
                      <K.icon size={14} strokeWidth={1.75} aria-label={l.length > 1 ? K.many : K.one} />{count(l)}
                    </span>{/each}
                </button>{:else}<span class="none">{full ? "" : "Not there yet"}</span>{/if}
              {#if full}<span class="side">
                  <Menu items={() => menu(s, g)} align="end">
                    {#snippet button({ toggle })}<Button
                        look="quiet"
                        size="s"
                        icon={Ellipsis}
                        label="More"
                        onclick={toggle}
                      />{/snippet}
                  </Menu>
                </span>{/if}
              {#if wide === s.id}<ul class="all">
                  {#each s.links as l, i (i)}{const K = $derived(looks[l.kind])}
                    <li class={{ off: !l.on }}>
                      {@render tick(l.on, l.title || K.one, () => {
                        l.on = !l.on;
                        if (l.on) s.on = true;
                      })}
                      <K.icon size={14} strokeWidth={1.75} /><span class="cut">{l.title || K.one}</span><small
                        class="cut"
                      >
                        {l.url ? siteOf(l.url) : ""}
                      </small>
                    </li>{/each}
                  {#if more === s.id}<li class="another">
                      <Link2 size={14} strokeWidth={1.75} /><input
                        {@attach grab}
                        placeholder="Paste a link"
                        aria-label="One more link"
                        spellcheck="false"
                        onkeydown={(e) => {
                          if (e.key === "Escape") more = 0;
                          else if (e.key === "Enter") {
                            draft.attach(s, e.currentTarget.value);
                            e.currentTarget.value = "";
                          } else return;
                          e.stopPropagation();
                        }}
                        onblur={(e) => {
                          draft.attach(s, e.currentTarget.value);
                          more = 0;
                        }}
                      />
                    </li>{/if}
                </ul>{/if}
            </li>{/each}
          {#if full}<li class={["add", { always: !g.steps.length || g === draft.stages.at(-1) }]}>
              <Plus size={14} strokeWidth={1.75} /><input
                placeholder="Paste a link, or name something to do"
                aria-label="One more step in {g.title || 'this stage'}"
                spellcheck="false"
                onkeydown={(e) => {
                  if (e.key === "Enter" && !e.isComposing) add(g, e.currentTarget);
                }}
                onpaste={(e) => {
                  const text = e.clipboardData?.getData("text") ?? "";
                  if (!text.trim().includes("\n")) return;
                  e.preventDefault();
                  add(g, e.currentTarget, text);
                }}
                onblur={(e) => add(g, e.currentTarget)}
              />
            </li>{/if}
        </ol>{/if}
    </li>{/each}
  {#if full}<li><Button look="quiet" icon={Plus} class="new" onclick={newStage}>Add a stage</Button></li>{/if}
</ol>

<style>
  .stages {
    display: grid;
    gap: 18px;
    margin-left: -7px; /* The boxes stand below the title, not the room around them. */
  }
  .many {
    gap: 8px;
  }
  .many .steps {
    margin-bottom: 14px;
  }
  .stages.held {
    cursor: grabbing;
    user-select: none;
  }
  .head,
  .row {
    display: grid;
    align-items: start;
    border-radius: var(--r-3);
  }
  .head {
    grid-template-columns: 30px minmax(0, 1fr) auto auto;
    padding: 3px 0;
  }
  .row {
    grid-template-columns: 30px auto minmax(0, 1fr) auto;
    margin: 0 -10px 0 0;
    padding: 2px 10px 2px 0;
  }
  .full .row {
    grid-template-columns: 20px 30px auto minmax(0, 1fr) auto auto;
    margin-left: -20px;
  }
  .row:hover,
  .row:focus-within {
    background: var(--hover);
  }
  .row.held {
    background: var(--press);
    box-shadow: var(--shadow);
  }
  .held .row:not(.held):hover {
    background: none;
  }
  .tick {
    display: grid;
    place-items: center;
    width: 30px;
    height: 30px;
    color: var(--ink-4);
  }
  .tick i {
    display: grid;
    place-items: center;
    width: 16px;
    height: 16px;
    border: 1px solid var(--line-3);
    border-radius: 5px;
    color: var(--path);
  }
  /* All of them are ticked at first, so a tick is quiet, and what was left out is what one sees. */
  .tick:is([aria-checked="true"], [aria-checked="mixed"]) i {
    border-color: transparent;
    background: var(--path-soft);
  }
  .tick:hover i {
    border-color: var(--path);
  }
  .grip {
    display: grid;
    place-items: center;
    width: 20px;
    height: 30px;
    border-radius: var(--r-1);
    color: var(--ink-4);
    cursor: grab;
    opacity: 0;
    touch-action: none;
  }
  .row:hover .grip,
  .grip:focus-visible,
  .held .grip {
    opacity: 1;
  }
  .no {
    width: var(--no);
    overflow: hidden;
    padding-top: 6px;
    color: var(--ink-4);
    font: 400 12px/18px var(--mono);
    font-feature-settings: "tnum";
  }
  .name {
    width: 100%;
    min-width: 0;
    padding: 5px 6px 5px 0;
    border: 0;
    outline: none;
    background: none;
    color: var(--ink);
    font: 400 14px/20px var(--sans);
    letter-spacing: -0.005em;
    field-sizing: content;
    resize: none;
  }
  .head .name {
    padding-block: 4px;
    font: 600 15px/22px var(--sans);
    letter-spacing: -0.012em;
  }
  .name:focus {
    text-decoration: underline;
    text-decoration-color: var(--path);
    text-decoration-thickness: 1.5px;
    text-underline-offset: 4px;
  }
  .off > .name,
  .off > .no,
  .off > .head .name {
    color: var(--ink-4);
  }
  .inside {
    grid-column: 2 / 3;
    margin-top: -3px;
    padding-bottom: 6px;
    color: var(--ink-4);
    font: 400 13px/1.45 var(--sans);
    text-align: left;
  }
  .inside:hover {
    color: var(--ink-2);
  }
  .fold,
  .links {
    display: flex;
    align-items: center;
    height: 30px;
    border-radius: var(--r-2);
    color: var(--ink-4);
    font: 400 11.5px/1 var(--mono);
    font-feature-settings: "tnum";
  }
  .fold {
    gap: 8px;
    padding: 0 0 0 10px;
  }
  .fold :global(svg) {
    transition: rotate var(--fast);
  }
  .fold[aria-expanded="true"] :global(svg) {
    rotate: 90deg;
  }
  .fold:hover,
  .links:hover,
  .links[aria-expanded="true"] {
    color: var(--ink);
  }
  .links {
    gap: 12px;
    padding-left: 12px;
  }
  .links > span {
    display: flex;
    align-items: center;
    gap: 5px;
  }
  .none {
    align-self: center;
    color: var(--ink-4);
    font: 400 12.5px/1 var(--sans);
  }
  .side {
    padding: 2px 0 2px 6px;
    opacity: 0;
  }
  :is(.row, .head):is(:hover, :focus-within) > .side {
    opacity: 1;
  }
  .all {
    grid-column: 2 / -1;
    margin: 0 0 8px;
  }
  .full .all {
    grid-column: 3 / -1;
  }
  .all li {
    display: grid;
    grid-template-columns: 30px 22px minmax(0, auto) minmax(60px, 1fr);
    align-items: center;
    color: var(--ink-2);
    font: 400 13px/1.45 var(--sans);
  }
  .all .off {
    color: var(--ink-4);
  }
  .all small {
    margin-left: 12px;
    color: var(--ink-4);
    font-size: 12px;
    text-align: right;
  }
  .all .tick {
    height: 28px;
  }
  .add,
  .all .another {
    display: grid;
    grid-template-columns: 30px minmax(0, 1fr);
    align-items: center;
    height: 32px;
    color: var(--ink-4);
  }
  .add > :global(svg),
  .another > :global(svg) {
    justify-self: center;
  }
  /* Between the stages a plus is enough, until somebody comes near. */
  .stage:not(:hover, :focus-within) .add:not(.always) ::placeholder {
    color: transparent;
  }
  .add input,
  .another input {
    min-width: 0;
    height: 100%;
    padding: 0;
    border: 0;
    outline: none;
    background: none;
    color: var(--ink);
    font: 400 14px/1 var(--sans);
  }
  .stages :global(.new) {
    margin-left: -4px;
  }
  @container (width < 560px) {
    /* Where a step has several things, they go below its name, which needs the line for itself. */
    .links:has(span + span) {
      grid-column: 3 / -1;
      grid-row: 2;
      flex-wrap: wrap;
      justify-self: start;
      height: auto;
      min-height: 24px;
      margin-top: -4px;
      padding: 0 0 4px;
    }
    /* There is no room to take hold of a step. Its menu moves it as well. */
    .grip {
      display: none;
    }
    .full .row {
      grid-template-columns: 30px auto minmax(0, 1fr) auto auto;
      margin-left: 0;
    }
    .full .all {
      grid-column: 2 / -1;
    }
    .side {
      opacity: 1;
    }
  }
</style>

<script lang="ts">
  // "Where do you want to get?" A route that was put together by hand, a whole line, told by what one is able to do at its end, or a
  // single station found by its name.
  import { untrack } from "svelte";
  import { Flag, Milestone, Plus, Search } from "@lucide/svelte";
  import { roadmap } from "../../core/atlas.svelte";
  import { go } from "../../core/router.svelte";
  import Button from "../../ui/Button.svelte";
  import Dialog from "../../ui/Dialog.svelte";
  import { doneOn, placesOf } from "../route/route.svelte";
  import Station from "../topic/Station.svelte";
  import type { Route } from "../../../../shared/types";
  import { goal, isKnown } from "./goal.svelte";
  import { search } from "./search";
  let { onchoose, onclose }: { onchoose: (id: string) => void; onclose: () => void } = $props();
  let open = $state(true);
  let q = $state("");
  type Row = {
    id: string;
    path: string;
    title: string;
    text: string;
    sign?: string;
    own?: boolean;
    far: string;
    head?: string;
  };
  const togo = (n: number, one: string) => (n ? `${n} ${one}${n === 1 ? "" : "s"}` : "You are there");
  const byHand = (r: Route): Row => ({
    id: "route/" + r.id,
    path: r.path,
    title: r.asked ?? r.title,
    text: r.asked ? `${r.title}. ${r.text}` : r.gives || r.text,
    sign: roadmap.path(r.path)?.code,
    own: !!r.own,
    far: placesOf(r).length ? togo(placesOf(r).length - doneOn(r), "step") : "Nothing in it yet",
  });
  const row = (id: string): Row => {
    const line = roadmap.path(id);
    const t = roadmap.topic(id);
    return {
      id,
      path: line ? id : roadmap.home(id),
      title: line?.name ?? t!.title,
      text: line?.destination ?? t!.scope,
      sign: line?.code,
      far: togo(goal.to(id).filter((x) => !isKnown(x)).length, "station"),
    };
  };
  const rows = $derived.by((): Row[] => {
    const a = roadmap.atlas;
    if (!a) return [];
    const words = q.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const routes = roadmap.routes
      .map(byHand)
      .filter((r) => words.every((w) => `${r.title} ${r.text}`.toLowerCase().includes(w)));
    const rest = (words.length ? search(a, q, 9) : a.paths).map((m: { id: string }) => row(m.id));
    const head = (l: Row[], head: string) => l.map((r, i) => (i ? r : { ...r, head }));
    return words.length
      ? [...routes, ...rest]
      : [
          ...head(
            routes.filter((r) => r.own),
            "Your own routes",
          ),
          ...head(
            routes.filter((r) => !r.own),
            "Routes with few steps, and something made in each stage",
          ),
          ...head(rest, "Or a whole line"),
        ];
  });
  let at = $state(
    untrack(() =>
      Math.max(
        0,
        rows.findIndex((r) => r.id === goal.id),
      ),
    ),
  );
  const id = $props.id();
  let list = $state<HTMLElement>();
  const show = () =>
    requestAnimationFrame(() => list?.querySelector("[aria-selected=true]")?.scrollIntoView({ block: "nearest" }));
  function choose(r?: Row) {
    if (!r) return;
    goal.choose(r.id);
    onchoose(r.id);
  }
  function key(e: KeyboardEvent) {
    if (e.key === "ArrowDown") at = (at + 1) % (rows.length || 1);
    else if (e.key === "ArrowUp") at = (at - 1 + rows.length) % (rows.length || 1);
    else if (e.key === "Enter") return choose(rows[at]);
    else return;
    e.preventDefault();
    show();
  }
  $effect(() => void show());
</script>

{#snippet others()}{#if goal.id}<Button
      look="quiet"
      onclick={() => {
        goal.choose("");
        open = false;
      }}
    >
      Go on without a goal
    </Button>{/if}<Button look="quiet" icon={Plus} onclick={() => go("/follow")}>A route of your own</Button>{/snippet}
<Dialog bind:open title="Where do you want to get?" width={680} {onclose} footer={others}>
  <p class="about">
    The front page shows you the next step on the way, every day. You can choose another at any time, and what you have
    done stays done.
  </p>
  <label>
    <Search size={15} strokeWidth={1.75} />
    <!-- svelte-ignore a11y_autofocus -->
    <input
      autofocus
      bind:value={q}
      oninput={() => (at = 0)}
      onkeydown={key}
      placeholder="Choose a route or a line, or find a single station"
      aria-label="A route, a line or a station"
      spellcheck="false"
      autocomplete="off"
      role="combobox"
      aria-expanded="true"
      aria-controls="{id}-list"
      aria-activedescendant={rows.length ? `${id}-${at}` : undefined}
    />
  </label>
  <!-- svelte-ignore a11y_interactive_supports_focus -->
  <ul bind:this={list} id="{id}-list" role="listbox" aria-label="Goals">
    {#each rows as r, i (r.id)}{#if r.head}<li class="label" role="presentation">{r.head}</li>{/if}
      <!-- svelte-ignore a11y_click_events_have_key_events -->
      <li
        id="{id}-{i}"
        role="option"
        aria-selected={i === at}
        data-path={r.path}
        onpointermove={() => (at = i)}
        onclick={() => choose(r)}
      >
        {#if r.own}<span class="stop own"><Milestone size={17} strokeWidth={1.75} /></span>{:else if r.sign}<span
            class="sign"
          >
            {r.sign}
          </span>{:else}<span class="stop">
            <Station state={isKnown(r.id) ? "known" : "new"} size={14} ground="var(--raised)" />
          </span>{/if}<span class="text"><b>{r.title}</b><span>{r.text}</span></span><small class="num">
          {#if r.id === goal.id}<Flag size={13} strokeWidth={2} aria-label="Your goal" />{/if}{r.far}
        </small>
      </li>{:else}<li class="none">There is no route, line or station of that name.</li>{/each}
  </ul>
</Dialog>

<style>
  .about {
    margin: -4px 0 14px;
    color: var(--ink-3);
    font: 400 13.5px/1.5 var(--sans);
  }
  label {
    display: flex;
    align-items: center;
    gap: 10px;
    height: 38px;
    padding: 0 12px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-3);
    color: var(--ink-4);
  }
  label:focus-within {
    border-color: var(--info);
  }
  input {
    flex: 1;
    min-width: 0;
    padding: 0;
    border: 0;
    outline: none;
    background: none;
    color: var(--ink);
    font: 400 14px/1 var(--sans);
  }
  ul {
    max-height: min(56vh, 560px);
    margin: 10px -10px 0;
    overflow: auto;
  }
  li {
    display: flex;
    align-items: baseline;
    gap: 13px;
    padding: 9px 10px;
    border-radius: var(--r-3);
    cursor: default;
  }
  li[aria-selected="true"] {
    background: var(--hover);
  }
  li.label {
    padding: 14px 10px 6px;
  }
  li.label:first-child {
    padding-top: 6px;
  }
  .sign,
  .stop {
    flex: none;
    align-self: start;
    margin-top: 1px;
  }
  .stop {
    display: grid;
    place-items: center;
    width: 24px;
    height: 20px;
    color: var(--path);
  }
  .own {
    width: 20px;
  }
  .text {
    flex: 1;
    display: grid;
    gap: 2px;
    min-width: 0;
  }
  b {
    color: var(--ink);
    font: 550 14px/1.4 var(--sans);
  }
  .text span {
    display: -webkit-box;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    overflow: hidden;
    color: var(--ink-3);
    font: 400 13px/1.45 var(--sans);
  }
  small {
    display: flex;
    align-items: center;
    gap: 6px;
    color: var(--ink-4);
    white-space: nowrap;
  }
  small :global(svg) {
    color: var(--path);
  }
  .none {
    color: var(--ink-3);
    font: 400 13.5px/1.5 var(--sans);
  }
</style>

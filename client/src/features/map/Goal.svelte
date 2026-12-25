<script lang="ts">
  // "Where do you want to get?" A line, told by what one is able to do at its end, or a single station found by its name.
  import { Flag, Search } from "@lucide/svelte";
  import { roadmap } from "../../core/atlas.svelte";
  import Button from "../../ui/Button.svelte";
  import Dialog from "../../ui/Dialog.svelte";
  import Station from "../topic/Station.svelte";
  import { goal, isKnown } from "./goal.svelte";
  import { search } from "./search";
  let { onchoose, onclose }: { onchoose: (id: string) => void; onclose: () => void } = $props();
  let open = $state(true);
  let q = $state("");
  type Row = { id: string; path: string; title: string; text: string; line: boolean; far: number };
  const row = (id: string): Row => {
    const line = roadmap.path(id);
    const t = roadmap.topic(id);
    return {
      id,
      path: line ? id : roadmap.home(id),
      title: line?.name ?? t!.title,
      text: line?.destination ?? t!.scope,
      line: !!line,
      far: goal.to(id).filter((x) => !isKnown(x)).length,
    };
  };
  const rows = $derived(
    roadmap.atlas
      ? (q.trim() ? search(roadmap.atlas, q, 9) : roadmap.atlas.paths).map((m: { id: string }) => row(m.id))
      : [],
  );
  let at = $state(Math.max(0, roadmap.atlas?.paths.findIndex((p) => p.id === goal.id) ?? 0));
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

{#snippet none()}<Button
    look="quiet"
    onclick={() => {
      goal.choose("");
      open = false;
    }}
  >
    Go on without a goal
  </Button>{/snippet}
<Dialog bind:open title="Where do you want to get?" width={680} {onclose} footer={goal.id ? none : undefined}>
  <p class="about">
    The desk plans the way there, station by station, and shows you the next one each day. You can choose another at any
    time.
  </p>
  <label>
    <Search size={15} strokeWidth={1.75} />
    <!-- svelte-ignore a11y_autofocus -->
    <input
      autofocus
      bind:value={q}
      oninput={() => (at = 0)}
      onkeydown={key}
      placeholder="Choose a line, or find a single station"
      aria-label="A line or a station"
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
    {#each rows as r, i (r.id)}<!-- svelte-ignore a11y_click_events_have_key_events -->
      <li
        id="{id}-{i}"
        role="option"
        aria-selected={i === at}
        data-path={r.path}
        onpointermove={() => (at = i)}
        onclick={() => choose(r)}
      >
        {#if r.line}<span class="sign">{roadmap.path(r.id)?.code}</span>{:else}<span class="stop">
            <Station state={isKnown(r.id) ? "known" : "new"} size={14} ground="var(--raised)" />
          </span>{/if}<span class="text"><b>{r.title}</b><span>{r.text}</span></span><small class="num">
          {#if r.id === goal.id}<Flag size={13} strokeWidth={2} aria-label="Your goal" />{/if}{r.far
            ? `${r.far} station${r.far === 1 ? "" : "s"}`
            : "You are there"}
        </small>
      </li>{:else}<li class="none">There is no line or station of that name.</li>{/each}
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

<script lang="ts">
  // On the front page: the few steps of today, each with what it is, and one button for all of them.
  import { ArrowRight, Check, ChevronDown } from "@lucide/svelte";
  import { roadmap } from "../../core/atlas.svelte";
  import Button from "../../ui/Button.svelte";
  import Menu from "../../ui/Menu.svelte";
  import { pretty } from "../../ui/tip";
  import { today } from "./today.svelte";
  const all = $derived(today.steps.length > 0 && today.done === today.steps.length);
  const items = () =>
    roadmap.courses.map((r) => ({ label: r.title, checked: r.id === today.course?.id, run: () => today.choose(r) }));
</script>

{#if today.course && today.steps.length}<section aria-label="Today" data-path={today.course.path}>
    <h2 class="label">
      <span>Today</span><Menu {items} width={300}>
        {#snippet button({ toggle })}<button
            class="aside"
            onclick={toggle}
            aria-label="Choose another course for today"
          >
            {today.course!.title}<ChevronDown size={12} strokeWidth={1.75} />
          </button>{/snippet}
      </Menu>
    </h2>
    <ol>
      {#each today.steps as s (s.key)}{const done = $derived(today.isDone(s))}
        <li class={{ done, now: s === today.now }}>
          <button onclick={() => void today.open(s)}>
            <i aria-hidden="true">
              {#if done}<Check size={11} strokeWidth={3} />{/if}
            </i><b>{s.name}</b><span class="cut">{s.title}</span>
          </button>
        </li>{/each}
    </ol>
    <div class="do">
      {#if all}<p>All of it is done.</p>
        <Button icon={ArrowRight} onclick={() => today.more()}>One lesson more</Button>{:else}<Button
          look="path"
          size="l"
          icon={ArrowRight}
          onclick={() => void today.open(today.now!)}
        >
          {today.done ? "Go on" : "Start today"}<kbd aria-hidden="true">{pretty("Alt+G")}</kbd>
        </Button>{/if}
    </div>
  </section>{/if}

<style>
  h2 {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
  }
  .aside {
    display: flex;
    align-items: center;
    gap: 5px;
    color: var(--ink-3);
    font: inherit;
    letter-spacing: inherit;
    text-transform: inherit;
  }
  .aside:hover {
    color: var(--ink);
  }
  ol {
    margin: 6px 0 0;
    padding: 0;
    list-style: none;
  }
  li {
    position: relative;
  }
  /* The line that the steps stand on. */
  li + li::before {
    content: "";
    position: absolute;
    left: 7px;
    top: -9px;
    width: 2px;
    height: 18px;
    background: var(--line-2);
  }
  li.done + li::before {
    background: var(--path);
  }
  li button {
    display: flex;
    align-items: baseline;
    gap: 10px;
    width: 100%;
    min-height: 34px;
    padding: 6px 0;
    color: var(--ink-2);
    font: 450 14.5px/1.5 var(--sans);
    text-align: left;
  }
  li button:hover {
    color: var(--ink);
  }
  i {
    position: relative;
    z-index: 1;
    display: grid;
    flex: none;
    place-items: center;
    align-self: center;
    width: 16px;
    height: 16px;
    margin-right: 6px;
    border: 2px solid var(--ink-4);
    border-radius: 50%;
    background: var(--bg);
    color: var(--on-path);
  }
  .now i {
    border-color: var(--path);
  }
  .done i {
    border-color: var(--path);
    background: var(--path);
  }
  b {
    flex: none;
    color: var(--ink);
    font-weight: 600;
  }
  .done b,
  .done span {
    color: var(--ink-3);
    font-weight: 450;
  }
  .do {
    display: flex;
    align-items: center;
    gap: 14px;
    margin-top: 12px;
    color: var(--ink-3);
    font: 450 14px/1.5 var(--sans);
  }
  kbd {
    margin-left: 4px;
    opacity: 0.85;
  }
</style>

<script lang="ts">
  // Who calls this, and who calls them. Arrows move and unfold, and show each place in the editor; Enter goes there.
  import { ChevronRight, RotateCw } from "@lucide/svelte";
  import { untrack } from "svelte";
  import Button from "../../ui/Button.svelte";
  import Choice from "../../ui/Choice.svelte";
  import { calls, type Row } from "./calls.svelte";
  let { active }: { active: boolean } = $props();
  let list = $state<HTMLElement>();
  const rows = $derived(calls.rows);
  const at = $derived(rows.findIndex((r) => r.id === calls.now));
  const ways = $derived(
    calls.what === "calls"
      ? ([
          { value: "up", label: "Called by" },
          { value: "down", label: "Calls" },
        ] as const)
      : ([
          { value: "up", label: "Above it" },
          { value: "down", label: "Below it" },
        ] as const),
  );
  const none = $derived(
    calls.what === "calls"
      ? calls.way === "up"
        ? "No call of it was found."
        : "No call was found in it."
      : calls.way === "up"
        ? "No type stands above it."
        : "No type is made from it.",
  );
  $effect(() => {
    if (calls.asked && active) untrack(() => list?.focus());
  });
  function go(i: number) {
    const r = rows[Math.max(0, Math.min(rows.length - 1, i))];
    if (!r) return;
    void calls.show(r, false);
    list?.children[rows.indexOf(r)]?.scrollIntoView({ block: "nearest" });
  }
  function key(e: KeyboardEvent) {
    const r = rows[at];
    if (e.key === "ArrowDown") go(at + 1);
    else if (e.key === "ArrowUp") go(at - 1);
    else if (e.key === "Home") go(0);
    else if (e.key === "End") go(rows.length - 1);
    else if (e.key === "Enter" && r) void calls.show(r, true, e.ctrlKey);
    else if (e.key === " " && r) void calls.show(r, false);
    else if (e.key === "ArrowRight" && r) {
      if (r.open) go(at + 1);
      else void calls.toggle(r);
    } else if (e.key === "ArrowLeft" && r) {
      if (r.open) void calls.toggle(r);
      else go(rows.findLastIndex((x, i) => i < at && x.depth < r.depth));
    } else return;
    e.preventDefault();
    e.stopPropagation();
  }
  const place = (r: Row) => `${r.at[0]?.path.split("/").pop()}:${r.at[0]?.line}`;
</script>

<div class="calls">
  <div class="bar">
    <Choice
      size="s"
      label="Which way"
      options={ways}
      value={calls.way}
      onpick={(w) => {
        void calls.turn(w);
        list?.focus();
      }}
    />
    <span class={["said", { busy: calls.busy }]} role="status">
      {calls.busy ? "Reading …" : rows[0]?.bare ? none : ""}
    </span>
    <Button look="quiet" size="s" icon={RotateCw} label="Ask again" onclick={() => calls.turn(calls.way)} />
  </div>
  <!-- svelte-ignore a11y_interactive_supports_focus (one of its rows is current; the arrows move it) -->
  <div class="list" role="tree" tabindex="0" aria-label={rows[0]?.name} bind:this={list} onkeydown={key}>
    {#each rows as r, i (r.id)}<!-- svelte-ignore a11y_click_events_have_key_events (the list itself takes the keys) -->
      <div
        class={["row", { on: i === at }]}
        role="treeitem"
        tabindex="-1"
        aria-selected={i === at}
        aria-level={r.depth + 1}
        aria-expanded={r.bare ? undefined : r.open}
        style:padding-left={8 + r.depth * 16 + "px"}
        onclick={(e) => {
          list?.focus({ preventScroll: true });
          void calls.show(r, false, e.ctrlKey);
        }}
        ondblclick={() => void calls.show(r, true)}
      >
        <button
          class={["chev", { down: r.open, bare: r.bare }]}
          tabindex="-1"
          aria-label={r.open ? "Fold" : "Unfold"}
          onclick={(e) => {
            e.stopPropagation();
            void calls.toggle(r);
          }}
        >
          <ChevronRight size={13} />
        </button><b>{r.name}</b>{#if r.depth}<span class="where">{place(r)}</span>{#if r.again}<span class="where">
              again
            </span>{/if}{#if r.text}<code class="cut">{r.text}</code>{/if}{#if r.at.length > 1}<span class="n">
              {r.at.length} times
            </span>{/if}{/if}
      </div>{/each}
  </div>
</div>

<style>
  .calls {
    display: flex;
    flex-direction: column;
    height: 100%;
  }
  .bar {
    display: flex;
    align-items: center;
    gap: 10px;
    flex: none;
    padding: 7px 8px 5px 12px;
  }
  .said {
    flex: 1;
    color: var(--ink-3);
    font: 400 12px/1.4 var(--sans);
  }
  /* An answer that is quick is not announced. */
  .busy {
    color: var(--ink-4);
    animation: late 0s 400ms both;
  }
  @keyframes late {
    from {
      visibility: hidden;
    }
  }
  .list {
    flex: 1;
    min-height: 0;
    overflow: auto;
    outline: none;
    padding-bottom: 8px;
  }
  .row {
    display: flex;
    align-items: center;
    gap: 7px;
    height: 24px;
    padding-right: 12px;
    color: var(--ink-3);
    cursor: default;
    font: 400 12.5px/24px var(--mono);
  }
  .row:hover {
    background: var(--hover);
  }
  .on {
    background: var(--press);
  }
  .list:focus .on {
    box-shadow: inset 0 0 0 1px var(--line-3);
  }
  .chev {
    display: grid;
    place-items: center;
    flex: none;
    width: 16px;
    height: 20px;
    color: var(--ink-4);
    transition: rotate var(--fast);
  }
  .down {
    rotate: 90deg;
  }
  .bare {
    visibility: hidden;
  }
  b {
    flex: none;
    max-width: 50%;
    overflow: hidden;
    text-overflow: ellipsis;
    color: var(--ink);
    font-weight: 500;
  }
  .where {
    flex: none;
    color: var(--ink-4);
    font: 400 12px/24px var(--sans);
  }
  code {
    flex: 0 1 auto;
    min-width: 0;
    padding-left: 5px;
    font: inherit;
    font-variant-ligatures: none;
  }
  .n {
    flex: none;
    margin-left: auto;
    color: var(--ink-4);
    font: 400 12px/24px var(--sans);
  }
</style>

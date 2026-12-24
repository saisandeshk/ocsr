<script lang="ts">
  // Values as rows that unfold. What the last step changed is marked, and says what it was.
  import { ChevronRight } from "@lucide/svelte";
  import type { Value } from "../../../../shared/debug";
  import { fail } from "../../core/toast.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { tip } from "../../ui/tip";
  import { dbg } from "./debugger.svelte";
  import Self from "./Tree.svelte";
  import { showMemory } from "./memory";
  let {
    rows,
    depth = 0,
    fixed = false,
  }: { rows: Value[]; depth?: number; /** Only to look at. */ fixed?: boolean } = $props();
  let menu: Menu;
  let about = $state.raw<Value>();
  let editing = $state("");
  let text = $state("");
  const edit = (v: Value) => {
    if (!fixed && !v.remark) {
      editing = v.id;
      text = v.text;
    }
  };
  const save = async (v: Value) => {
    if (editing !== v.id) return;
    editing = "";
    if (text.trim() && text !== v.text) await dbg.set(v.id, text).catch(fail);
  };
  const items = (): Item[] => {
    const v = about!;
    const view = dbg.viewOf(v);
    const can = dbg.state.can;
    return [
      ...(!fixed ? [{ label: "Change it", run: () => edit(v) }] : []),
      ...(v.expr && !v.id.startsWith("watch") ? [{ label: "Keep an eye on it", run: () => dbg.watch(v.expr!) }] : []),
      ...(v.expr && can?.data
        ? [
            {
              label: "Stop when it changes",
              run: () =>
                dbg.put({
                  id: crypto.randomUUID().slice(0, 8),
                  kind: "data",
                  expr: v.expr,
                  lasting: v.id.startsWith("globals"),
                }),
            },
          ]
        : []),
      ...((v.expr || v.at) && can?.memory
        ? [
            {
              label: "Show its memory",
              run: () => showMemory(v.expr ? (v.to ? `&(${v.expr})` : v.expr) : v.at!, v.name),
            },
            ...(v.to && !v.null
              ? [{ label: "Show the memory it points to", run: () => showMemory(v.expr ?? v.to!, `*${v.name}`) }]
              : []),
          ]
        : []),
      "line",
      ...(can?.commands && !v.null
        ? [
            {
              label: "In hexadecimal",
              checked: view.format === "x",
              run: () => dbg.view(v, { format: view.format === "x" ? undefined : "x" }),
            },
            {
              label: "In binary",
              checked: view.format === "t",
              run: () => dbg.view(v, { format: view.format === "t" ? undefined : "t" }),
            },
            ...(v.to
              ? [
                  {
                    label: "As an array of 10",
                    checked: view.as === "10",
                    run: () => dbg.view(v, view.as ? { as: undefined } : { as: "10", open: true }),
                  },
                ]
              : []),
          ]
        : []),
      { label: "Copy the value", run: () => void navigator.clipboard.writeText(v.peek && !v.null ? v.peek : v.text) },
      ...(v.expr ? [{ label: "Copy its name", run: () => void navigator.clipboard.writeText(v.expr!) }] : []),
    ] as Item[];
  };
</script>

{#each rows as v (v.id)}{const open = $derived(!!v.inside)}
  <!-- svelte-ignore a11y_no_static_element_interactions -->
  <div
    class={["row", { changed: v.changed }]}
    style:padding-left="{8 + depth * 14}px"
    oncontextmenu={(e) => {
      e.preventDefault();
      about = v;
      menu.openAt(e.clientX, e.clientY);
    }}
  >
    {#if v.kids || open}<button
        class="fold"
        aria-expanded={open}
        aria-label={open ? "Fold" : "Unfold"}
        onclick={() => dbg.view(v, { open: !open })}
      >
        <ChevronRight size={12} />
      </button>{:else}<span class="fold"></span>{/if}
    <span class="name" {@attach tip(v.type ?? "")}>{v.name}</span>
    {#if editing === v.id}<!-- svelte-ignore a11y_autofocus --><input
        autofocus
        bind:value={text}
        spellcheck="false"
        aria-label="New value of {v.name}"
        onfocus={(e) => e.currentTarget.select()}
        onblur={() => (editing = "")}
        onkeydown={(e) => {
          if (e.key === "Enter") void save(v);
          else if (e.key === "Escape") {
            e.stopPropagation();
            editing = "";
          }
        }}
      />
    {:else}<button
        class={["value", { null: v.null, remark: v.remark, bad: v.bad }]}
        ondblclick={() => edit(v)}
        onclick={() => (v.kids || open) && dbg.view(v, { open: !open })}
        {@attach tip(v.why ?? (v.changed && v.was ? `It was ${v.was.slice(0, 200)}` : ""))}
      >
        {#if v.peek && !v.null}<span class="to">{v.text}</span> {v.peek}{:else}{v.text}{/if}
      </button>{/if}{#if v.note}<small>{v.note}</small>{/if}
  </div>
  {#if v.inside}<Self rows={v.inside} depth={depth + 1} {fixed} />{#if v.more}<button
        class="more"
        style:padding-left="{30 + depth * 14}px"
        onclick={() => dbg.view(v, { count: (dbg.viewOf(v).count ?? 100) + 200 })}
      >
        Show more
      </button>{/if}{/if}
{/each}
<Menu bind:this={menu!} {items} width={236} />

<style>
  .row {
    position: relative;
    display: flex;
    align-items: baseline;
    gap: 7px;
    min-height: 22px;
    padding-right: 8px;
    font: 400 12.5px/22px var(--mono);
  }
  .row:hover {
    background: var(--hover);
  }
  .fold {
    display: grid;
    place-items: center;
    flex: none;
    align-self: center;
    width: 14px;
    height: 16px;
    color: var(--ink-4);
  }
  .fold :global(svg) {
    transition: rotate var(--fast);
  }
  [aria-expanded="true"] :global(svg) {
    rotate: 90deg;
  }
  .name {
    flex: none;
    color: var(--s-function);
  }
  .value {
    flex: 0 1 auto;
    min-width: 0;
    overflow: hidden;
    color: var(--ink-2);
    text-align: left;
    text-overflow: ellipsis;
    white-space: pre;
  }
  .to {
    color: var(--ink-4);
  }
  .null {
    color: var(--s-constant);
  }
  .remark {
    color: var(--ink-4);
    font-style: italic;
  }
  .value.bad {
    color: var(--bad);
  }
  small {
    flex: none;
    color: var(--ink-4);
    font: 400 11px/1 var(--sans);
  }
  .changed .value {
    color: var(--ink);
  }
  .changed::before {
    content: "";
    position: absolute;
    left: 0;
    top: 3px;
    bottom: 3px;
    width: 2px;
    border-radius: 1px;
    background: var(--path);
  }
  input {
    flex: 1;
    min-width: 40px;
    height: 20px;
    padding: 0 5px;
    border: 1px solid var(--path-mid);
    border-radius: 4px;
    background: var(--bg);
    color: var(--ink);
    font: 400 12.5px/1 var(--mono);
    outline: none;
  }
  .more {
    display: block;
    width: 100%;
    height: 22px;
    color: var(--ink-3);
    font: 400 12px/1 var(--sans);
  }
  .more:hover {
    color: var(--ink);
  }
</style>

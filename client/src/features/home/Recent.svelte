<script lang="ts">
  // Workspaces you had open, told by what is in them. Rename with F2, delete with Delete, and take a deletion back.
  import { tick } from "svelte";
  import { File, Pencil, Trash2 } from "@lucide/svelte";
  import type { WorkspaceCard } from "../../../../shared/types";
  import { api } from "../../core/api";
  import { roadmap } from "../../core/atlas.svelte";
  import { sourceViews } from "../../core/registry";
  import { go } from "../../core/router.svelte";
  import { fail, toast } from "../../core/toast.svelte";
  import Button from "../../ui/Button.svelte";
  import { ago, front, inside } from "./words";
  let {
    list,
    onchange,
    onup,
  }: {
    list: WorkspaceCard[];
    /** Shows a change before the server has confirmed it. */ onchange: (
      id: string,
      change: Partial<WorkspaceCard> | null,
    ) => void;
    onup: () => void;
  } = $props();
  const FEW = 6;
  let all = $state(false);
  let naming = $state("");
  let name = $state("");
  let el = $state<HTMLElement>();
  const shown = $derived(all ? list : list.slice(0, FEW));
  // None when the last one was just deleted: the list goes with it.
  const rows = () => [...(el?.querySelectorAll<HTMLElement>(".row") ?? [])];
  export const focus = () => rows()[0]?.focus();
  function rename(w: WorkspaceCard) {
    naming = w.id;
    name = w.name;
  }
  async function keep(w: WorkspaceCard) {
    if (naming !== w.id) return;
    const to = name.trim();
    naming = "";
    if (!to || to === w.name) return;
    onchange(w.id, { name: to });
    await api.patch("/workspaces/" + w.id, { name: to }).catch((e) => {
      onchange(w.id, { name: w.name });
      fail(e);
    });
  }
  async function drop(w: WorkspaceCard) {
    const i = shown.indexOf(w);
    onchange(w.id, null);
    void tick().then(() => (rows()[Math.min(i, rows().length - 1)] ?? { focus: onup }).focus());
    try {
      const { trash } = await api.del<{ trash: string }>("/workspaces/" + w.id);
      toast(`Deleted ${w.name}`, {
        action: { label: "Undo", run: () => void api.post(`/trash/${trash}/restore`).catch(fail) },
      });
    } catch (e) {
      onchange(w.id, w);
      fail(e);
    }
  }
  function key(e: KeyboardEvent, w: WorkspaceCard) {
    const r = rows();
    const i = r.indexOf(e.currentTarget as HTMLElement);
    if (e.key === "ArrowDown") r[i + 1]?.focus();
    else if (e.key === "ArrowUp") {
      if (i) r[i - 1].focus();
      else onup();
    } else if (e.key === "Home") r[0].focus();
    else if (e.key === "End") r.at(-1)!.focus();
    else if (e.key === "F2") rename(w);
    else if (e.key === "Delete") void drop(w);
    else return;
    e.preventDefault();
  }
  const edit = (node: HTMLInputElement) => {
    node.focus();
    node.select();
  };
</script>

<section bind:this={el} aria-label="Recent">
  <h2 class="label">Recent</h2>
  <ul>
    {#each shown as w (w.id)}{const what = $derived(inside(w)),
        code = $derived(roadmap.path(w.path)?.code),
        Icon = $derived(sourceViews.get(front(w)?.kind ?? "")?.icon ?? File)}
      <li data-path={w.path || "none"}>
        {#if naming === w.id}<div class="row">
            <span class="sign">{code ?? ""}</span>
            <div class="text">
              <input
                {@attach edit}
                bind:value={name}
                maxlength="120"
                aria-label="New name"
                spellcheck="false"
                onblur={() => keep(w)}
                onkeydown={(e) => {
                  if (e.key === "Enter") void keep(w);
                  else if (e.key === "Escape") naming = "";
                  else return;
                  e.preventDefault();
                  e.stopPropagation();
                  void tick().then(() => rows()[shown.indexOf(w)]?.focus());
                }}
              /><small class="cut">{what.join(" · ")}</small>
            </div>
          </div>
        {:else}<button class="row" onclick={() => go("/w/" + w.id)} onkeydown={(e) => key(e, w)}>
            {#if code}<span class="sign">{code}</span>{:else}<span class="sign lang">
                <Icon size={12} strokeWidth={2} />
              </span>{/if}<span class="text">
              <b class="cut">{w.name}</b><small class="cut">{what.length ? what.join(" · ") : "Empty"}</small>
            </span><time>{ago(w.opened)}</time>
          </button>
          <div class="do">
            <Button
              look="quiet"
              size="s"
              icon={Pencil}
              label="Rename"
              keys="F2"
              tabindex={-1}
              onclick={() => rename(w)}
            /><Button
              look="quiet"
              size="s"
              icon={Trash2}
              label="Delete"
              keys="Delete"
              tabindex={-1}
              onclick={() => drop(w)}
            />
          </div>{/if}
      </li>{/each}
  </ul>
  {#if list.length > FEW}<button class="more" onclick={() => (all = !all)}>
      {all ? "Show fewer" : `Show all ${list.length}`}
    </button>{/if}
</section>

<style>
  h2 {
    margin-bottom: 6px;
  }
  li {
    position: relative;
    margin: 0 -10px;
    border-radius: var(--r-3);
  }
  li:hover,
  li:focus-within {
    background: var(--hover);
  }
  .row {
    display: flex;
    align-items: center;
    gap: 12px;
    width: 100%;
    height: 50px;
    padding: 0 10px;
    border-radius: var(--r-3);
  }
  .row:focus-visible {
    outline-offset: -2px;
  }
  .text {
    display: grid;
    gap: 1px;
    flex: 1;
    min-width: 0;
  }
  b {
    color: var(--ink);
    font: 500 14px/1.45 var(--sans);
    letter-spacing: -0.005em;
  }
  small {
    color: var(--ink-4);
    font: 400 12.5px/1.45 var(--sans);
  }
  time {
    flex: none;
    color: var(--ink-4);
    font: 400 12.5px/1 var(--sans);
  }
  input {
    width: 100%;
    padding: 0;
    border: 0;
    border-bottom: 1px solid var(--path);
    margin-bottom: -1px;
    background: none;
    outline: none;
    color: var(--ink);
    font: 500 14px/1.45 var(--sans);
    letter-spacing: -0.005em;
  }
  .do {
    position: absolute;
    right: 8px;
    top: 12px;
    display: flex;
    opacity: 0;
    background: var(--hover);
    box-shadow: -10px 0 8px var(--hover);
  }
  li:hover .do,
  li:has(.row:focus-visible) .do {
    opacity: 1;
  }
  li:hover time,
  li:has(.row:focus-visible) time {
    visibility: hidden;
  }
  .more {
    height: 32px;
    margin-top: 2px;
    color: var(--ink-3);
  }
  .more:hover {
    color: var(--ink);
  }
</style>

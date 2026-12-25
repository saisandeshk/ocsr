<script lang="ts">
  // One level of values. A pointer unfolds into what it leads to. A click shows the life of a value on the track; the
  // button behind it goes to the line that gave it what it holds.
  import { ChevronRight, History } from "@lucide/svelte";
  import type { Obj, Value } from "../../../../shared/trace/timeline";
  import { tip } from "../../ui/tip";
  import { machine, touched } from "./machine.svelte";
  import { said } from "./say";
  import Self from "./Values.svelte";
  let {
    rows,
    way,
    depth = 0,
  }: {
    rows: Value[];
    /** The names that lead here, for remembering what is unfolded. */ way: string;
    depth?: number;
  } = $props();

  const s = $derived(machine.now!);
  const object = (v: Value): Obj | undefined =>
    v.kind === "pointer" && v.to?.id && v.to.state === "ok" ? s.objects.find((o) => o.id === v.to!.id) : undefined;
  /** What a row unfolds into: its own parts, or those of what it points at. */
  function parts(v: Value): Value[] | undefined {
    if (v.kind === "pointer") {
      const o = object(v);
      if (!o || v.text.startsWith('"')) return;
      const at =
        v.to!.into && v.to!.into !== o.value.place ? o.value.items?.find((x) => x.place === v.to!.into) : o.value;
      return at?.items ?? (at ? [{ ...at, name: "" }] : undefined);
    }
    if (v.kind === "text" && !v.items?.length) return;
    if (v.kind === "table" && v.items?.every((x) => x.items?.length === 2))
      return v.items.map((x) => ({ ...x.items![1], name: x.name }));
    return v.items?.length ? v.items : undefined;
  }
</script>

{#each rows as v, i (v.name + i)}{const key = $derived(`${way}/${v.name || i}`)}{const inside = $derived(
    parts(v),
  )}{const open = $derived(!!machine.open[key] && !!inside)}{const t = $derived(said(v, s))}
  <div
    class={["row", { changed: touched(v, machine.changed), picked: machine.focus?.place === v.place }]}
    style:padding-left="{8 + depth * 14}px"
  >
    {#if inside}<button
        class="fold"
        aria-expanded={open}
        aria-label={open ? "Fold" : "Unfold"}
        onclick={() => (machine.open[key] = !open)}
      >
        <ChevronRight size={12} />
      </button>{:else}<span class="fold"></span>{/if}
    <button
      class="it"
      onclick={() => (machine.focus = machine.focus?.place === v.place ? null : { place: v.place, name: v.name })}
      ondblclick={() => inside && (machine.open[key] = !open)}
    >
      <span class="name" {@attach tip(v.type)}>{v.name}</span><span class={["value", t.tone]}>
        {#if t.tone === "to"}<i>→&nbsp;</i>{/if}{t.text}
      </span>
    </button>
    {#if v.set}<button
        class="when"
        aria-label="Go to the line that set {v.name}"
        {@attach tip("Where it got this value")}
        onclick={() => machine.origin(v.place)}
      >
        <History size={12} />
      </button>{/if}
  </div>
  {#if open && depth < 12}<Self rows={inside!.slice(0, 200)} way={key} depth={depth + 1} />{/if}
{/each}

<style>
  .row {
    position: relative;
    display: flex;
    align-items: center;
    min-height: 22px;
    padding-right: 6px;
    font: 400 12.5px/22px var(--mono);
  }
  .row:hover {
    background: var(--hover);
  }
  .fold {
    position: relative;
    display: grid;
    place-items: center;
    flex: none;
    width: 14px;
    height: 16px;
    color: var(--ink-4);
  }
  .fold::after {
    content: "";
    position: absolute;
    inset: -3px -5px;
  }
  .fold :global(svg) {
    transition: rotate var(--fast);
  }
  [aria-expanded="true"] :global(svg) {
    rotate: 90deg;
  }
  .it {
    flex: 1;
    display: flex;
    gap: 8px;
    min-width: 0;
    padding-left: 5px;
    text-align: left;
    font: inherit;
  }
  .name {
    flex: none;
    color: var(--s-function);
  }
  .value {
    min-width: 0;
    overflow: hidden;
    color: var(--ink-2);
    text-overflow: ellipsis;
    white-space: pre;
  }
  i {
    color: var(--ink-4);
    font-style: normal;
  }
  .none {
    color: var(--s-constant);
  }
  .faint {
    color: var(--ink-4);
    font-style: italic;
  }
  .bad {
    color: var(--bad);
  }
  .changed .value {
    color: var(--ink);
    font-weight: 600;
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
  .picked {
    background: var(--path-soft);
  }
  .when {
    display: grid;
    place-items: center;
    flex: none;
    width: 20px;
    height: 18px;
    border-radius: 4px;
    color: var(--ink-4);
    opacity: 0;
  }
  .row:hover .when,
  .when:focus-visible {
    opacity: 1;
  }
  .when:hover {
    background: var(--press);
    color: var(--ink);
  }
</style>

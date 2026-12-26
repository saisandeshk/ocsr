<script lang="ts">
  // One result, and what can be done with it: quiet until the pointer or the keyboard comes near.
  import { Check, Copy, NotebookPen, Table2 } from "@lucide/svelte";
  import type { Output } from "../../../../shared/cells";
  import { fail } from "../../core/toast.svelte";
  import Button from "../../ui/Button.svelte";
  import { prefs } from "../../core/prefs.svelte";
  import Curved from "./Curved.svelte";
  import Failed from "./Failed.svelte";
  import Printed from "./Printed.svelte";
  import { copy, keep, type Host } from "./results";
  import Shown from "./Shown.svelte";
  let { o, host }: { o: Output; host: Host } = $props();
  let copied = $state(false);
  const table = $derived(o.t === "show" && host.table ? o.table : undefined);
  const take = async () => {
    try {
      await copy(o);
      copied = true;
      setTimeout(() => (copied = false), 1200);
    } catch (e) {
      fail(e);
    }
  };
</script>

<div class="one">
  {#if o.t === "text"}<Printed {o} />{#if !o.err && prefs.curves}<Curved
        lines={o.lines}
        program={host.program}
      />{/if}{:else if o.t === "error"}<Failed {o} {host} />{:else}<Shown {o} {host} />{/if}
  {#if table}<p>
      <button onclick={() => host.table!(table.id, table.about)}>
        <Table2 size={13} strokeWidth={1.75} />{table.about}
      </button>
    </p>{/if}
  {#if !(o.t === "show" && (o.live || o.control))}<span class="acts">
      <Button look="quiet" size="s" icon={copied ? Check : Copy} label="Copy" onclick={take} /><Button
        look="quiet"
        size="s"
        icon={NotebookPen}
        label="Keep it in the notes"
        onclick={() => keep(o, host.from).catch(fail)}
      />
    </span>{/if}
</div>

<style>
  .one {
    position: relative;
  }
  .one + :global(.one) {
    margin-top: 8px;
  }
  .acts {
    position: absolute;
    top: -3px;
    right: 0;
    display: flex;
    border-radius: var(--r-2);
    background: var(--bg);
    opacity: 0;
    transition: opacity var(--fast);
  }
  .one:hover > .acts,
  .acts:focus-within {
    opacity: 1;
  }
  p {
    margin-top: 4px;
  }
  p button {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    margin-left: -6px;
    padding: 5px 6px;
    border-radius: var(--r-1);
    color: var(--ink-3);
    font: 500 11.5px/1 var(--mono);
    letter-spacing: -0.015em;
  }
  p button:hover {
    background: var(--hover);
    color: var(--ink);
  }
</style>

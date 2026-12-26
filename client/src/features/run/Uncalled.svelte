<script lang="ts">
  // A file that only defines functions does nothing that can be seen when it runs. This says why, and what one can do.
  import { CircleCheck, History, TextCursorInput } from "@lucide/svelte";
  import type { Defined } from "../../../../shared/python";
  import { can, run } from "../../core/commands.svelte";
  import Button from "../../ui/Button.svelte";
  import { callIt } from "./call";
  let { path, list, trace = false }: { path: string; list: Defined[]; trace?: boolean } = $props();
  const shown = $derived(list.length > 3 ? list.slice(0, 2) : list);
  /** The one it is about: helpers mostly stand before it. */
  const main = $derived(list.findLast((f) => f.name[0] !== "_") ?? list.at(-1)!);
</script>

<div class="uncalled">
  <p>
    {#each shown as f, i}{i ? (i === list.length - 1 ? " and " : ", ") : ""}<code>
        {f.name}
      </code>{/each}{#if list.length > shown.length}{" "}and {list.length - shown.length} more{/if}
    {list.length > 1 ? "are" : "is"} defined here, and nothing calls {list.length > 1 ? "them" : "it"}.
  </p>
  {#if trace && can("check.trace")}<Button size="s" look="path" icon={History} onclick={() => run("check.trace")}>
      Watch a test
    </Button>{:else if can("check.watch")}<Button size="s" look="path" icon={CircleCheck} onclick={() => run("check")}>
      Check
    </Button>{/if}<Button size="s" icon={TextCursorInput} onclick={() => callIt(path, main)}>Write a call</Button>
</div>

<style>
  .uncalled {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px 8px;
    flex: none;
    padding: 7px 8px 7px 29px;
    border-bottom: 1px solid var(--line);
    background: var(--surface);
  }
  p {
    flex: 1 1 240px;
    margin-right: 4px;
  }
  code {
    color: var(--ink);
  }
</style>

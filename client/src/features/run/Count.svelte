<script lang="ts">
  // How many problems there are, in the status bar.
  import { CircleAlert, TriangleAlert } from "@lucide/svelte";
  import { ide } from "../../ide/ide.svelte";
  import { tip } from "../../ui/tip";
  import { problems } from "./problems.svelte";
  const say = (n: number, what: string) => `${n} ${what}${n === 1 ? "" : "s"}`;
</script>

<button
  aria-label={[problems.errors && say(problems.errors, "error"), problems.warnings && say(problems.warnings, "warning")]
    .filter(Boolean)
    .join(", ")}
  onclick={() => ide.toggle("problems")}
  {@attach tip("Go to the next one", "F8")}
>
  {#if problems.errors}<span class="bad">
      <CircleAlert size={12} />{problems.errors}
    </span>{/if}{#if problems.warnings}<span class="warn"><TriangleAlert size={12} />{problems.warnings}</span>{/if}
</button>

<style>
  button {
    display: flex;
    align-items: center;
    gap: 9px;
    height: 100%;
    padding: 0 7px;
    font: 500 11px/1 var(--mono);
    color: var(--ink-3);
  }
  button:hover {
    background: var(--hover);
    color: var(--ink);
  }
  span {
    display: flex;
    align-items: center;
    gap: 4px;
  }
  .bad :global(svg) {
    color: var(--bad);
  }
  .warn :global(svg) {
    color: var(--warn);
  }
</style>

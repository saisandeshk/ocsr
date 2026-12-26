<script lang="ts">
  import { Check } from "@lucide/svelte";
  import { run } from "../../core/commands.svelte";
  import Button from "../../ui/Button.svelte";
  import { checker } from "./checker.svelte";
  const done = $derived(!!checker.now?.total && checker.now.passed === checker.now.total && !checker.stale);
</script>

<span class={{ done }}>
  <Button look="line" size="s" icon={Check} label="Check" keys="Alt+T" busy={checker.busy} onclick={() => run("check")}>
    Check
  </Button>
</span>

<style>
  span {
    display: contents;
  }
  .done :global(.b svg) {
    color: var(--ok);
  }
</style>

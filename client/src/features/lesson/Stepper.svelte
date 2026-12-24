<script lang="ts">
  // "Step through it", one step at a time: say what happens next, then look.
  import Button from "../../ui/Button.svelte";
  let { list }: { list: HTMLElement } = $props();
  const items = [...(() => list)().children] as HTMLElement[];
  const n = items.length;
  let at = $state(0);
  $effect(() => {
    const on = at > 0 && at < n;
    list.classList.toggle("stepping", on);
    items.forEach((li, i) => {
      li.classList.toggle("later", on && i >= at);
      li.classList.toggle("now", on && i === at - 1);
    });
  });
</script>

<div class="stepper" data-ours>
  {#if at === 0 || at >= n}<Button size="s" look="line" onclick={() => (at = 1)}>
      One step at a time
    </Button>{:else}<Button size="s" look="line" onclick={() => at++}>Next step</Button><Button
      size="s"
      look="quiet"
      onclick={() => (at = n)}
    >
      Show all
    </Button><span class="num">{at} of {n}</span>{/if}
</div>

<style>
  .stepper {
    display: flex;
    align-items: center;
    gap: 6px;
    margin: 0 0 1em;
  }
  .num {
    margin-left: 6px;
  }
</style>

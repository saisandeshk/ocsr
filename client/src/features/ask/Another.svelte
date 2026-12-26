<script lang="ts">
  // Beside "Try again", when whoever helps has reached the end of their plan: another account goes on, and helps from now on.
  import { ChevronDown } from "@lucide/svelte";
  import { untrack } from "svelte";
  import { settled } from "../../core/prefs.svelte";
  import Button from "../../ui/Button.svelte";
  import Menu from "../../ui/Menu.svelte";
  import { asking } from "./ask.svelte";
  let { error, again }: { error?: string; /** Does once more what did not work. */ again: () => unknown } = $props();
  const limit = $derived(/\blimit\b/i.test(error ?? ""));
  $effect(() => {
    if (!limit) return;
    untrack(() => {
      asking.tired(asking.using, error!);
      if (!asking.who) void asking.look();
    });
  });
  const others = $derived(limit ? asking.people.filter((p) => p.value !== asking.using) : []);
  async function go(using: string) {
    asking.choose({ using });
    await settled();
    await again();
  }
</script>

{#if others.length === 1}<Button onclick={() => go(others[0].value)}>Ask {others[0].label}</Button>
{:else if others.length}<Menu
    items={() => others.map((p) => ({ label: p.label, note: asking.spent[p.value], run: () => void go(p.value) }))}
  >
    {#snippet button({ toggle, open })}<Button pressed={open} onclick={toggle}>
        Ask another<ChevronDown size={12} strokeWidth={1.75} />
      </Button>{/snippet}
  </Menu>{/if}

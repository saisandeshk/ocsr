<script lang="ts">
  // In the top bar while today's steps are under way: how far they are, and all of them behind it.
  import { ArrowRight, Check, Circle, SkipForward, X } from "@lucide/svelte";
  import type { Item } from "../../ui/Menu.svelte";
  import Menu from "../../ui/Menu.svelte";
  import Ring from "../../ui/Ring.svelte";
  import { tip } from "../../ui/tip";
  import { today } from "./today.svelte";
  const items = (): Item[] => [
    ...today.steps.map((s) => ({
      label: `${s.name}${s.kind === "review" ? "" : ": " + s.title}`,
      icon: today.isDone(s) ? Check : s === today.here ? ArrowRight : Circle,
      run: () => void today.open(s),
    })),
    "line" as const,
    ...(today.now ? [{ label: "Leave this one out", icon: SkipForward, run: () => today.leaveOut(today.now!) }] : []),
    { label: "That is enough for today", icon: X, run: () => today.end() },
  ];
</script>

<Menu {items} width={360}>
  {#snippet button({ toggle })}<button
      class="today"
      onclick={toggle}
      {@attach tip(today.now ? `Today: ${today.now.name}` : "Today is done", "Alt+G")}
      aria-label="Today, {today.done} of {today.steps.length} done"
    >
      <Ring share={today.done / Math.max(1, today.steps.length)} size={15} /><span class="num">
        {today.done}/{today.steps.length}
      </span>
    </button>{/snippet}
</Menu>

<style>
  .today {
    display: flex;
    align-items: center;
    gap: 7px;
    height: 30px;
    padding: 0 9px;
    border-radius: var(--r-2);
    color: var(--ink-2);
  }
  .today:hover {
    background: var(--hover);
    color: var(--ink);
  }
</style>

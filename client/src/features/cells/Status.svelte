<script lang="ts">
  // The session of the file in front: which Python it is, whether it works, and what can be done with all cells at once.
  import { Eraser, FastForward, RotateCcw, Square, Variable } from "@lucide/svelte";
  import { can, keysOf, run } from "../../core/commands.svelte";
  import { ide } from "../../ide/ide.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { tip } from "../../ui/tip";
  import { front } from "./front.svelte";
  const s = $derived(front.book?.session ?? { phase: "none" as const });
  const left = $derived.by(() => {
    front.book?.busy;
    s;
    return front.book?.cells.filter((c) => c.facts.phase === "waiting").length ?? 0;
  });
  const says = $derived(
    s.phase === "starting"
      ? "Starting Python"
      : s.phase === "busy"
        ? left
          ? `Running, ${left} waiting`
          : "Running"
        : s.phase === "idle"
          ? `Python ${s.python}`
          : s.phase === "ended"
            ? "The session has ended"
            : "No session yet",
  );
  const items = (): Item[] => [
    { heading: s.python ? `Python ${s.python}` : "Cells" },
    { label: "Run all cells", icon: FastForward, run: () => void run("cells.all") },
    {
      label: "Stop",
      icon: Square,
      keys: keysOf("cells.stop"),
      disabled: !can("cells.stop"),
      run: () => void run("cells.stop"),
    },
    { label: "Start afresh", icon: RotateCcw, disabled: !can("cells.afresh"), run: () => void run("cells.afresh") },
    "line",
    { label: "Names and values", icon: Variable, run: () => ide.show("names") },
    { label: "Clear all results", icon: Eraser, run: () => void run("cells.clear") },
  ];
</script>

<Menu {items} align="end" width={230}>
  {#snippet button({ toggle })}<button
      class={{ bad: s.phase === "ended" }}
      onclick={toggle}
      {@attach tip(s.why ?? s.exe ?? "It begins with the first cell that is run")}
    >
      {#if s.phase === "busy" || s.phase === "starting"}<i></i>{/if}{says}
    </button>{/snippet}
</Menu>

<style>
  button {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    height: 100%;
    padding: 0 8px;
    color: var(--ink-3);
    font: 400 11.5px/1 var(--sans);
    font-feature-settings: "tnum";
    white-space: nowrap;
  }
  button:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .bad {
    color: var(--warn);
  }
  i {
    width: 5px;
    height: 5px;
    border-radius: 50%;
    background: var(--path);
    animation: breathe 1.1s var(--ease) infinite alternate;
  }
  @keyframes breathe {
    from {
      opacity: 0.25;
    }
  }
</style>

<script lang="ts">
  // After an answer: how well did you know it? The reviews bring it back when it is about to fade.
  import { onMount } from "svelte";
  import { api } from "../../core/api";
  import { emit } from "../../core/events.svelte";
  import { sure } from "../../core/sure";
  import { fail } from "../../core/toast.svelte";
  import { tip } from "../../ui/tip";
  let { id, ref }: { id: string; ref: string } = $props();
  let grade = $state(0);
  let back = $state("");
  const names = ["Missed", "Hard", "Good", "Easy"];
  // Whoever comes back to the lesson finds what they said today, and can still change it.
  onMount(() => {
    void api.get<{ grade?: number; in?: string }>("/review/given?id=" + encodeURIComponent(id)).then(
      (r) => {
        if (grade || !r.grade) return;
        grade = r.grade;
        back = r.in ?? "";
      },
      () => {},
    );
  });
  export function give(n: number) {
    // The same one once more takes it back.
    if (n === grade) {
      grade = 0;
      back = "";
      void sure("del", "/review/given?id=" + encodeURIComponent(id)).catch(fail);
      return;
    }
    grade = n;
    back = "";
    emit("graded", { id, ref, grade: n, told: (r: { in: string }) => (back = r.in) });
  }
</script>

<div class="grade" data-ours role="group" aria-label="How well did you know it?">
  <span>
    {grade ? (back ? `Back in ${back}` : "It will come back") : "Did you know it?"}
  </span>{#each names as n, i}<button
      aria-pressed={grade === i + 1}
      onclick={() => give(i + 1)}
      {@attach tip(grade === i + 1 ? "Take it back" : "", String(i + 1))}
    >
      {n}
    </button>{/each}
</div>

<style>
  .grade {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 2px;
    margin: 0.8em 0 0 -1px;
  }
  span {
    margin-right: 9px;
    color: var(--ink-4);
    font: 400 12.5px/1.4 var(--sans);
  }
  button {
    height: 25px;
    padding: 0 9px;
    border-radius: var(--r-2);
    color: var(--ink-3);
    font: var(--t-control);
  }
  button:hover {
    background: var(--hover);
    color: var(--ink);
  }
  button[aria-pressed="true"] {
    background: var(--path-soft);
    color: var(--ink);
  }
</style>

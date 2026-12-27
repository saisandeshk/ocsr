<script lang="ts">
  // At the end of a lesson: the problems that train what it teaches (content/practice.yaml). Those that are left stand first.
  import { Check, Circle } from "@lucide/svelte";
  import Button from "../../ui/Button.svelte";
  import { gym, isMade } from "./gym.svelte";
  let { lesson }: { lesson: string } = $props();
  const FEW = 4;
  const all = $derived(gym.forLesson(lesson));
  const left = $derived(all.filter((x) => !isMade(x)));
  let whole = $state(false);
  const shown = $derived(whole || all.length <= FEW + 1 ? all : left.slice(0, FEW));
</script>

{#if all.length}<section aria-label="Practice">
    <h2 id="practice">Practise this</h2>
    <p>
      {all.length === 1
        ? "A problem that trains what this lesson teaches."
        : left.length === all.length
          ? `${all.length} problems train what this lesson teaches.`
          : left.length
            ? `You have solved ${all.length - left.length} of ${all.length}.`
            : `You have solved all ${all.length}.`}
    </p>
    {#if shown.length}<ul>
        {#each shown as x (x.ref)}{const did = $derived(isMade(x))}
          <li>
            <button class={{ did }} onclick={() => void gym.open(x)}>
              {#if did}<Check size={15} strokeWidth={2.25} />{:else}<Circle size={15} strokeWidth={1.75} />{/if}
              <b class="cut">{x.title}</b><small>{x.level}</small>
            </button>
          </li>{/each}
      </ul>{/if}
    {#if shown.length < all.length || whole}<Button look="quiet" size="s" onclick={() => (whole = !whole)}>
        {whole ? "Show fewer" : left.length ? `Show all ${all.length}` : "Show them"}
      </Button>{/if}
  </section>{/if}

<style>
  section {
    max-width: 36.5em;
    margin-top: 3em;
  }
  h2 {
    font: 640 1.36em/1.25 var(--sans);
    letter-spacing: -0.02em;
  }
  p {
    margin: 0.5em 0 0.9em;
    color: var(--ink-3);
    font: 400 1em/1.55 var(--sans);
  }
  ul {
    margin: 0 0 8px;
    padding: 0;
    list-style: none;
    border-bottom: 1px solid var(--line);
  }
  button {
    display: flex;
    align-items: center;
    gap: 11px;
    width: 100%;
    min-height: 42px;
    padding: 0 6px 0 2px;
    border-top: 1px solid var(--line);
    color: var(--ink-2);
    text-align: left;
  }
  button:hover {
    background: var(--hover);
    color: var(--ink);
  }
  button :global(svg) {
    flex: none;
    color: var(--ink-4);
  }
  b {
    flex: 1;
    min-width: 0;
    font: 530 0.97em/1.4 var(--sans);
  }
  small {
    flex: none;
    color: var(--ink-4);
    font: 400 0.84em/1.4 var(--sans);
  }
  .did b {
    color: var(--ink-3);
    font-weight: 450;
  }
  .did :global(svg) {
    color: var(--path);
  }
</style>

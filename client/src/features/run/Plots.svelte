<script lang="ts">
  // What a Python program draws with matplotlib, beside its code. A figure that is drawn again changes in place.
  import { desk } from "../../core/desk.svelte";
  import { runner } from "./run.svelte";
  const p = $derived(runner.plots);
  const src = (name: string, at: number) => `/api/run/${desk.ws!.id}/plots/${name}?at=${at}`;
</script>

{#if p}
  <div class="room">
    {#each p.list as { name, at }, i (name)}<img
        srcset="{src(name, at)} 2x"
        alt="Figure {i + 1} of {p.path}"
        draggable="false"
      />{/each}
  </div>
{:else}<p class="none">What your program draws with matplotlib appears here.</p>{/if}

<style>
  .room {
    flex: 1;
    min-height: 0;
    container-type: size;
    display: grid;
    place-content: safe center;
    justify-items: center;
    gap: 16px;
    overflow: auto;
    padding: 24px;
    background: radial-gradient(var(--dot) 1px, transparent 1px) 0 0 / 16px 16px;
  }
  img {
    max-width: 100%;
    max-height: 100cqh;
    border-radius: var(--r-1);
  }
  .none {
    margin: auto;
    padding: 24px;
    color: var(--ink-3);
    text-align: center;
  }
</style>

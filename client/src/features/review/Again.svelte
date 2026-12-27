<script lang="ts">
  // Something solved weeks ago, offered once more. On the front page it is a line; after a review, `large`, a proposal.
  import { Hammer, X } from "@lucide/svelte";
  import { fail } from "../../core/toast.svelte";
  import Button from "../../ui/Button.svelte";
  import { review, solvedOn } from "./review.svelte";
  let { large = false }: { large?: boolean } = $props();
  const b = $derived(review.build);
  let busy = $state(false);
  async function start() {
    if (!b || busy) return;
    busy = true;
    try {
      await (await import("./again")).buildAgain(b);
    } catch (e) {
      fail(e);
    } finally {
      busy = false;
    }
  }
</script>

{#if b}{#if large}<div class="large">
      <p class="label">One to build again</p>
      <h2>{b.title}</h2>
      <p>
        {b.begun
          ? "You have begun it."
          : `You solved it on ${solvedOn(b.last)}. This time from the empty starter, without looking. Your solution is kept.`}
      </p>
      <div>
        <Button look="path" size="l" icon={Hammer} {busy} onclick={start}>
          {b.begun ? "Go on" : "Build it again"}
        </Button><Button look="quiet" size="l" onclick={() => review.put("later")}>Not today</Button><Button
          look="quiet"
          size="l"
          onclick={() => review.put("never")}
        >
          Not this one
        </Button>
      </div>
    </div>
  {:else}<div class="line" data-quick>
      <button class="entry" data-walk onclick={start} aria-busy={busy}>
        <Hammer size={16} strokeWidth={1.75} /><span class="cut">
          {b.begun ? "Go on building" : "Build"} <b>{b.title}</b>{b.begun ? "" : " again"}
        </span><small>{b.begun ? "" : `Solved on ${solvedOn(b.last)}`}</small>
      </button><Button look="quiet" size="s" icon={X} label="Not today" onclick={() => review.put("later")} />
    </div>{/if}{/if}

<style>
  /* "Not today" takes the place of the date under the pointer, as Delete does for a workspace. */
  .line {
    position: relative;
  }
  .line > :global(.b) {
    position: absolute;
    right: -2px;
    top: 7px;
    opacity: 0;
  }
  .line:is(:hover, :focus-within) > :global(.b) {
    opacity: 1;
  }
  .line:is(:hover, :focus-within) small {
    visibility: hidden;
  }
  .large {
    margin-top: 40px;
    padding-top: 26px;
    border-top: 1px solid var(--line);
  }
  .large h2 {
    margin: 8px 0 6px;
    font: 600 20px/1.3 var(--sans);
    letter-spacing: -0.015em;
  }
  .large div {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 6px;
    margin-top: 18px;
  }
</style>

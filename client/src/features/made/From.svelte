<script lang="ts">
  // Under an exercise that was made for the reader: what it was made from, and another one of the kind.
  import type { MadeLang } from "../../../../shared/made";
  import type { Doc } from "../../../../shared/types";
  import { fail } from "../../core/toast.svelte";
  import Button from "../../ui/Button.svelte";
  import { openAbout } from "../quiz/quiz.svelte";
  import { openDoc } from "../search/open";
  import { makings } from "./made.svelte";
  let { doc }: { doc: Doc } = $props();
  const about = $derived(doc.made!);
  const lang = $derived<MadeLang>(doc.files?.[0].path.endsWith(".c") ? "c" : "python");
  const more = (level: "same" | "easier" | "harder") => () =>
    void makings.like(doc.ref, about, lang, level).catch(fail);
</script>

<div class="more">
  <Button onclick={more("same")}>Another one</Button><Button look="quiet" onclick={more("easier")}>
    Easier
  </Button><Button look="quiet" onclick={more("harder")}>Harder</Button>
</div>
{#if about.also?.length}<p class="also">
    About the same, from the collection:{#each about.also as x, i (x.ref)}{i ? "," : ""}
      <button onclick={() => void openDoc(x.ref).catch(fail)}>{x.title}</button>{/each}.
  </p>{/if}
<p>
  Made by Claude from <button onclick={() => openAbout(about, about.at)}>{about.title}</button>, {about.of}. Its tests
  were tried on a solution before you saw it.
</p>

<style>
  .more {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    padding: 1.2em 0 0;
  }
  p {
    margin-top: 1em;
    color: var(--ink-4);
    font-size: 12.5px;
    line-height: 1.55;
  }
  p button {
    display: inline;
    color: var(--ink-3);
    font: inherit;
    text-align: left;
    text-decoration: underline;
    text-decoration-color: var(--line-3);
    text-underline-offset: 3px;
  }
  p button:hover {
    color: var(--ink);
  }
  .also {
    color: var(--ink-3);
    font-size: 13.5px;
  }
  .also button {
    color: var(--ink);
  }
</style>

<script lang="ts">
  // What has come, day by day: what it does, and something real to try it with.
  import { fail } from "../../core/toast.svelte";
  import Button from "../../ui/Button.svelte";
  import { pretty } from "../../ui/tip";
  import { editions, news, type Thing } from "./news.svelte";
  news.seen();
  let busy = $state<Thing>();
  async function go(t: Thing) {
    busy = t;
    try {
      await t.try!.run();
    } catch (e) {
      fail(e);
    } finally {
      busy = undefined;
    }
  }
  const named = (day: string) =>
    new Date(day).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
</script>

<div class="new">
  <article>
    <h1>What is new</h1>
    {#each editions as e (e.day)}<section aria-label={named(e.day)}>
        <h2 class="label">{named(e.day)}</h2>
        <ul>
          {#each e.things as t (t.title)}<li>
              <h3>
                {t.title}{#if t.keys}<kbd>{pretty(t.keys)}</kbd>{/if}
              </h3>
              <p>{t.text}</p>
              {#if t.try}<Button size="s" busy={busy === t} onclick={() => go(t)}>{t.try.label}</Button>{/if}
            </li>{/each}
        </ul>
        {#if e.note}<p class="note">{e.note}</p>{/if}
      </section>{/each}
  </article>
</div>

<style>
  .new {
    height: 100%;
    overflow: hidden auto;
    background: var(--surface);
    container-type: inline-size;
  }
  article {
    width: min(720px, 100% - 48px);
    margin: 0 auto;
    padding: clamp(28px, 7cqw, 72px) 0 96px;
  }
  h1 {
    font: var(--t-title);
    letter-spacing: -0.026em;
  }
  section {
    margin-top: 36px;
  }
  li {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    align-items: start;
    gap: 5px 24px;
    padding: 18px 0;
    border-top: 1px solid var(--line);
  }
  ul {
    margin-top: 12px;
  }
  h3 {
    grid-column: 1 / -1;
    display: flex;
    align-items: baseline;
    gap: 12px;
    color: var(--ink);
    font: 600 15.5px/1.45 var(--sans);
    letter-spacing: -0.011em;
  }
  kbd {
    color: var(--ink-3);
    font: 400 12px/1 var(--mono);
  }
  li p {
    max-width: 62ch;
    color: var(--ink-2);
    font: 400 14.5px/1.6 var(--sans);
    text-wrap: pretty;
  }
  .note {
    margin-top: 8px;
    padding-top: 18px;
    border-top: 1px solid var(--line);
    color: var(--ink-3);
    font: 400 13.5px/1.6 var(--sans);
  }
  @container (max-width: 560px) {
    li {
      grid-template-columns: minmax(0, 1fr);
    }
    li :global(.b) {
      justify-self: start;
      margin-top: 6px;
    }
  }
</style>

<script lang="ts">
  // "#/courses": everything that is gone through from beginning to end. The courses of the material, those from elsewhere that one follows,
  // and the short ways through the map.
  import { ArrowRight, Milestone } from "@lucide/svelte";
  import { many } from "../../../../shared/progress";
  import { loadProgress, roadmap } from "../../core/atlas.svelte";
  import { run } from "../../core/commands.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import { quick } from "../../ui/quick";
  import Ring from "../../ui/Ring.svelte";
  import Said from "../route/Said.svelte";
  import { goOn, see, shelf, type Row } from "./shelf.svelte";
  void roadmap.load();
  void loadProgress();
  let page = $state<HTMLElement>();
  $effect(() => page?.focus({ preventScroll: true }));
  const ways = $derived(roadmap.atlas?.routes ?? []);
  /** Those that are under way come first, the last one before the others. */
  const courses = $derived([...shelf.courses].sort((a, b) => b.last - a.last));
  const lessons = $derived(shelf.courses.reduce((n, r) => n + r.all, 0));
  const read = $derived(shelf.courses.reduce((n, r) => n + r.done, 0));
</script>

{#snippet line(r: Row, one: string)}<li data-path={r.route.path || "none"} data-quick>
    <button class="what" data-walk onclick={() => see(r.route)}>
      <Ring share={r.all ? r.done / r.all : 0} size={22} /><span class="text">
        <b>{r.route.title}</b>{#if r.route.text}<span class="about">
            {#if r.route.course}<Said text={r.route.text} plain />{:else}{r.route.text}{/if}
          </span>{/if}<small>
          {r.route.stages.length > 1 ? many(r.route.stages.length, r.route.course ? "part" : "stage") + ", " : ""}{many(
            r.all,
            one,
          )}{r.done ? `, ${r.done} ${one === "lesson" ? "read" : "done"}` : ""}
        </small>
      </span>
    </button>
    {#if r.now}<Button look={r.last ? "path" : "line"} size="s" onclick={() => goOn({ ...r, last: 1 })}>
        <span class="cut">{r.last ? `Go on: ${r.now.at.no ?? r.now.at.title}` : "Start"}</span>{#if r.last}<ArrowRight
            size={13}
            strokeWidth={1.75}
          />{/if}
      </Button>{/if}
  </li>{/snippet}

<div class="page" bind:this={page} tabindex="-1" {@attach quick()}>
  <article>
    <header>
      <h1>Courses</h1>
      {#if lessons}<p class="scope">
          {shelf.courses.length} courses with {lessons.toLocaleString("en")} lessons, each from its beginning to its end{read
            ? `. You have read ${read.toLocaleString("en")} of them.`
            : "."} What you read here counts on the map as well.
        </p>{/if}
    </header>
    {#if roadmap.error}<Blank alert title="The courses did not load">
        {roadmap.error}{#snippet action()}<Button onclick={() => void roadmap.load()}>Try again</Button>{/snippet}
      </Blank>{/if}
    {#if shelf.courses.length}<section aria-label="Your courses">
        <ul>
          {#each courses as r (r.route.id)}{@render line(r, "lesson")}{/each}
        </ul>
      </section>{/if}
    {#if roadmap.own}<section aria-label="Courses you follow">
        <h2>Courses you follow</h2>
        {#if shelf.followed.length}<ul>
            {#each shelf.followed as r (r.route.id)}{@render line(r, "step")}{/each}
          </ul>{/if}
        <p class="more">
          <span> Any course can stand here: open its page, a playlist or a book, and choose Follow. </span><Button
            size="s"
            icon={Milestone}
            onclick={() => run("palette.open")}
          >
            Paste a link
          </Button>
        </p>
      </section>{/if}
    {#if ways.length}<section aria-label="Routes">
        <h2>Short ways through the map</h2>
        {#each ways as r (r.id)}<button class="entry" data-walk data-path={r.path} onclick={() => see(r)}>
            <span class="sign small">{roadmap.path(r.path)?.code}</span><b class="cut">{r.title}</b>{#if r.asked}<small
                class="cut"
              >
                {r.asked}
              </small>{/if}
          </button>{/each}
      </section>{/if}
  </article>
</div>

<style>
  .page {
    height: 100%;
    overflow: hidden auto;
    outline: none;
    container-type: inline-size;
  }
  article {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: 36px;
    max-width: 800px;
    margin: 0 auto;
    padding: 44px 40px 96px;
  }
  h1 {
    font: var(--t-title);
    letter-spacing: -0.026em;
  }
  .scope {
    max-width: 66ch;
    margin-top: 8px;
    color: var(--ink-3);
    font: 400 14px/1.55 var(--sans);
    text-wrap: pretty;
  }
  h2 {
    margin-bottom: 8px;
    font: 600 17px/1.4 var(--sans);
    letter-spacing: -0.015em;
  }
  ul {
    display: grid;
    gap: 2px;
    margin: 0 -12px;
  }
  li {
    display: flex;
    align-items: center;
    gap: 14px;
    padding-right: 12px;
    border-radius: var(--r-3);
  }
  li:hover {
    background: var(--hover);
  }
  .what {
    display: flex;
    flex: 1;
    min-width: 0;
    gap: 14px;
    padding: 11px 0 12px 12px;
    text-align: left;
    border-radius: inherit;
  }
  .what > :global(svg) {
    margin-top: 1px;
  }
  .text {
    display: grid;
    gap: 2px;
    min-width: 0;
  }
  b {
    color: var(--ink);
    font: 550 15px/1.45 var(--sans);
    letter-spacing: -0.008em;
  }
  .about {
    display: -webkit-box;
    overflow: hidden;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    color: var(--ink-3);
    font: 400 13.5px/1.55 var(--sans);
    text-wrap: pretty;
  }
  .what small {
    color: var(--ink-4);
    font: 400 12.5px/1.5 var(--sans);
  }
  li > :global(.b) {
    max-width: 220px;
  }
  .more {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    margin-top: 6px;
    color: var(--ink-3);
    font: 400 14px/1.55 var(--sans);
  }
  .entry b {
    font-size: 14px;
  }
  @container (width < 560px) {
    article {
      gap: 28px;
      padding: 24px 18px 60px;
    }
    li {
      flex-wrap: wrap;
      padding-bottom: 10px;
    }
    li > :global(.b) {
      margin-left: 48px;
    }
    .more {
      flex-wrap: wrap;
    }
  }
</style>

<script lang="ts">
  // One question at a time, large and quiet. Space turns it over, 1 to 4 say how it went, and it comes back when it is about to fade.
  import "katex/dist/katex.min.css";
  import "../lesson/lesson.css";
  import { untrack } from "svelte";
  import { ArrowRight, BookOpenText, Check, EyeOff, Undo2 } from "@lucide/svelte";
  import { grades, type Grade } from "../../../../shared/review";
  import { mark, progress, roadmap, standingOf } from "../../core/atlas.svelte";
  import { command } from "../../core/commands.svelte";
  import { look } from "../../core/prefs.svelte";
  import { go, route } from "../../core/router.svelte";
  import { fail, toast } from "../../core/toast.svelte";
  import { due } from "../../ui/ago";
  import Button from "../../ui/Button.svelte";
  import { tip } from "../../ui/tip";
  import { openDoc } from "../search/open";
  import { review, sitting } from "./review.svelte";
  /** Whether there is a lesson behind it to go back to. */
  const placed = (c: { ref: string }) => !!c.ref && !c.ref.startsWith("atlas/");
  const check = $derived(route.query.get("check") ?? "");
  const topic = $derived(route.query.get("topic") ?? "");
  /** Where a check leads back to: the workspace it was asked from, or the topic's page. */
  const from = $derived(route.query.get("in") ? "/w/" + route.query.get("in") : "/topic/" + check);
  const s = $derived.by(() => {
    const o = { check, topic };
    return untrack(() => sitting(o));
  });
  void roadmap.load();
  $effect(() => {
    const now = s;
    untrack(() => now.now || void now.begin());
  });
  const about = $derived(roadmap.topic(check || topic));
  const total = $derived(s.cards.length);
  const over = $derived(s.ready && !s.now && !s.failed && s.at >= total);
  // What was missed is asked twice; the first answer is the one that counts.
  const asked = $derived(s.done.filter((d, i) => s.done.findIndex((x) => x.card.id === d.card.id) === i));
  const right = $derived(asked.filter((d) => d.grade >= 3).length);
  const hard = $derived([
    ...new Map(s.done.filter((d) => d.grade <= 2 && placed(d.card)).map((d) => [d.card.ref, d.card])).values(),
  ]);
  let field = $state<HTMLTextAreaElement>();
  let box = $state<HTMLElement>();
  let end = $state<HTMLElement>();
  const grow = (t: HTMLTextAreaElement) => {
    t.style.height = "0";
    t.style.height = t.scrollHeight + "px";
  };
  $effect(() => {
    void s.now;
    box?.scrollTo({ top: 0 });
  });
  const dark = (h: string) => (look.dark ? h.replace(/(<img src="\/api\/figure\/[^"?]+)"/g, '$1?theme=dark"') : h);
  function key(e: KeyboardEvent) {
    const typing = (e.target as HTMLElement).closest?.("textarea, input, dialog, [popover]");
    if (e.ctrlKey || e.metaKey || e.altKey) {
      if (e.key === "Enter" && typing === field && !s.open) {
        e.preventDefault();
        s.turnOver();
        field?.blur();
      }
      return;
    }
    if (typing) {
      if (e.key === "Escape") {
        field?.blur();
        e.preventDefault();
      }
      return;
    }
    const act = (f: () => unknown) => {
      e.preventDefault();
      void f();
    };
    if (over) {
      if (e.key === "Enter" && !(e.target as HTMLElement).closest("button, a"))
        act(() => end?.querySelector<HTMLElement>(".acts button")?.click());
      return;
    }
    if (e.key === " " || e.key === "Enter") act(() => (s.open ? s.grade(3) : s.turnOver()));
    else if (/^[1-4]$/.test(e.key) && s.open) act(() => s.grade(+e.key as Grade));
    else if (e.key === "u" || e.key === "z") act(() => s.undo().catch(fail));
    else if (e.key === "e") act(lesson);
    else if (e.key === "s") act(() => s.later_());
    else if (e.key === "w") act(() => field?.focus());
  }
  const lesson = () => {
    const c = s.now;
    if (c && placed(c)) void openDoc(c.ref.split("#")[0], c.anchor).catch(fail);
  };
  $effect(() =>
    command({
      id: "review.undo",
      title: "Take the last answer back",
      group: "Review",
      keys: "Mod+Z",
      when: () => s.done.length > 0 && document.activeElement !== field,
      run: () => s.undo(),
    }),
  );
  const known = () => {
    mark(check, { done: true });
    toast(`Marked ${about?.title ?? "it"} as known`, {
      action: { label: "Undo", run: () => mark(check, { done: false }) },
    });
    go(from);
  };
</script>

<svelte:window onkeydown={key} />
<div class="review" data-path={s.now?.path ?? about?.paths[0]}>
  {#if s.ready && total}<div
      class="line"
      role="progressbar"
      aria-valuenow={s.at}
      aria-valuemax={total}
      aria-label="Questions done"
    >
      <i style:width="{(s.at / total) * 100}%"></i>
    </div>{/if}
  {#if s.now}{const c = $derived(s.now)}
    <div class="scroll" bind:this={box}>
      <article>
        <p class="from">
          <span>
            {#if placed(c)}<button onclick={lesson} {@attach tip("Open it in its lesson", "E")}>
                {c.no ? `${c.no} ` : ""}{c.title}
              </button>{:else}{c.title}{/if}
          </span>{#if s.second}<em>Once more</em>{:else if c.fresh && !check}<em>New</em>{:else if c.leech}<em
              class="leech"
              {@attach tip("You have missed this often. Reading its lesson again helps more than another try.")}
            >
              Keeps slipping
            </em>{/if}
        </p>
        <div class="lesson q">{@html dark(c.q)}</div>
        {#if !s.open}<textarea
            bind:this={field}
            bind:value={s.words}
            rows="1"
            placeholder="Think of the answer, or write it"
            aria-label="Your answer"
            spellcheck="false"
            {@attach (t: HTMLTextAreaElement) => {
              void s.words;
              grow(t);
            }}></textarea>
        {:else}<div class="answer">
            {#if s.words.trim()}<p class="label">You wrote</p>
              <p class="mine">{s.words}</p>{/if}
            <div class="lesson a">{@html dark(c.a)}</div>
          </div>{/if}
      </article>
    </div>
    <footer>
      {#if s.open}<div class="grades">
          {#each grades as g, i}<button class={{ usual: i === 2 }} onclick={() => s.grade((i + 1) as Grade)}>
              <b>{g}</b><small>{check || (s.second && i) ? i + 1 : !i ? "again today" : c.next[i]}</small>
            </button>{/each}
        </div>{:else}<Button look="path" size="l" onclick={() => s.turnOver()} keys="Space">
          Show the answer
        </Button>{/if}
      <div class="aside">
        <span class="num">{s.at + 1} of {total}</span>{#if s.said}<span class="said">
            The last one is back in {s.said}
          </span>{/if}<span class="push"></span>{#if s.done.length}<Button
            look="quiet"
            size="s"
            icon={Undo2}
            label="Take the last answer back"
            keys="U"
            onclick={() => s.undo().catch(fail)}
          />{/if}{#if placed(c)}<Button
            look="quiet"
            size="s"
            icon={BookOpenText}
            label="Open its lesson"
            keys="E"
            onclick={lesson}
          />{/if}{#if !check}<Button
            look="quiet"
            size="s"
            icon={EyeOff}
            label="Do not ask this again"
            keys="S"
            onclick={() => s.later_()}
          />{/if}
      </div>
    </footer>
  {:else if s.failed}<div class="say">
      <h1>{s.failed}</h1>
      <Button onclick={() => s.begin()}>Try again</Button>
    </div>
  {:else if over}<div class="say" bind:this={end}>
      {#if check}<h1>{right} of {total} known</h1>
        <p>
          {right >= total - 1
            ? `You know ${about?.title ?? "this"} well enough to go on.`
            : right >= total / 2
              ? "Much of it is there. The lessons of what you missed will fill the rest."
              : "This one is worth learning from the start."}
        </p>
        <div class="acts">
          {#if right >= total - 1}<Button look="path" size="l" icon={Check} onclick={known}>
              Mark it as known
            </Button>{/if}<Button look={right >= total - 1 ? "quiet" : "path"} size="l" onclick={() => go(from)}>
            Open {about?.title ?? "the topic"}
          </Button>
        </div>
      {:else if s.done.length}<h1>Done for now</h1>
        <p>
          {asked.length}
          {asked.length === 1 ? "question" : "questions"}, {right} of them known.{#if s.later}
            {s.later} more can wait: they are spread over the coming days.{/if}
        </p>
        <div class="acts">
          <Button look="solid" size="l" onclick={() => go("/")}>
            Back to the desk
          </Button>{#if s.later || (review.summary?.fresh ?? 0)}<Button
              look="quiet"
              size="l"
              onclick={() => s.begin(true)}
            >
              A few more
            </Button>{/if}
        </div>
      {:else}<h1>Nothing to review</h1>
        <p>
          {review.summary?.total
            ? "Everything you have learned is still fresh."
            : "When you have read a lesson, its questions come here, a few a day, just before you would forget them."}{#if review.summary?.next}{" "}The
            next one is due {due(review.summary.next)}.{/if}
        </p>
        <div class="acts"><Button look="solid" size="l" onclick={() => go("/")}>Back to the desk</Button></div>{/if}
      {#if hard.length}<div class="hard">
          <p class="label">Worth another look</p>
          {#each hard.slice(0, 6) as c (c.ref)}<button
              onclick={() => openDoc(c.ref.split("#")[0], c.anchor).catch(fail)}
            >
              <span class="cut">{c.no ? `${c.no} ` : ""}{c.title}</span><ArrowRight size={14} />
            </button>{/each}
        </div>{/if}
    </div>{/if}
</div>

<style>
  .review {
    position: relative;
    display: flex;
    flex-direction: column;
    height: 100%;
    background: var(--surface);
    container-type: inline-size;
  }
  .line {
    flex: none;
    height: 2px;
    background: var(--line);
  }
  .line i {
    display: block;
    height: 100%;
    background: var(--path);
    transition: width var(--move) var(--ease);
  }
  .scroll {
    flex: 1;
    min-height: 0;
    overflow: auto;
  }
  article {
    width: min(680px, 100% - 48px);
    margin: 0 auto;
    padding: max(40px, 17vh) 0 40px;
  }
  .from {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 18px;
    color: var(--ink-4);
    font: 450 13px/1.4 var(--sans);
  }
  .from button {
    color: inherit;
    text-align: left;
  }
  .from button:hover {
    color: var(--ink-2);
    text-decoration: underline;
    text-decoration-color: var(--path);
    text-underline-offset: 4px;
  }
  em {
    color: var(--path);
    font: var(--t-label);
  }
  .leech {
    color: var(--warn);
  }
  .q {
    font-size: 20px;
    line-height: 1.55;
    letter-spacing: -0.008em;
  }
  .q :global(p) {
    color: var(--ink);
  }
  .q :global(p:last-child) {
    margin-bottom: 0;
  }
  .a {
    font-size: 16.5px;
  }
  textarea {
    display: block;
    width: 100%;
    margin-top: 26px;
    padding: 12px 0;
    border: 0;
    border-top: 1px solid var(--line-2);
    background: none;
    outline: none;
    resize: none;
    overflow: hidden;
    color: var(--ink-2);
    font: 400 16px/1.6 var(--sans);
  }
  textarea:focus {
    border-color: var(--path-mid);
  }
  textarea::placeholder {
    color: var(--ink-4);
  }
  .answer {
    margin-top: 26px;
    padding-top: 22px;
    border-top: 1px solid var(--line-2);
  }
  @media (prefers-reduced-motion: no-preference) {
    .answer {
      animation: come var(--move) var(--ease);
    }
    @keyframes come {
      from {
        opacity: 0;
        transform: translateY(6px);
      }
    }
  }
  .mine {
    margin: 4px 0 18px;
    color: var(--ink-3);
    font: 400 15px/1.6 var(--sans);
    white-space: pre-wrap;
  }
  footer {
    flex: none;
    display: grid;
    gap: 12px;
    justify-items: center;
    width: min(680px, 100% - 32px);
    margin: 0 auto;
    padding: 14px 0 16px;
  }
  .grades {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    width: 100%;
  }
  .grades button {
    display: grid;
    justify-items: center;
    gap: 3px;
    padding: 11px 0 10px;
    border: 1px solid var(--line-2);
    border-radius: 10px;
    transition:
      background var(--fast),
      border-color var(--fast);
  }
  .grades button:hover {
    background: var(--hover);
    border-color: var(--line-3);
  }
  .grades .usual {
    border-color: var(--path-mid);
    background: var(--path-soft);
  }
  .grades b {
    color: var(--ink);
    font: 550 14.5px/1.3 var(--sans);
  }
  small {
    color: var(--ink-4);
    font: 400 11.5px/1.3 var(--mono);
  }
  .aside {
    display: flex;
    align-items: center;
    gap: 4px;
    width: 100%;
    min-height: 26px;
  }
  .said {
    margin-left: 12px;
    color: var(--ink-4);
    font-size: 12.5px;
  }
  .push {
    flex: 1;
  }
  .say {
    flex: 1;
    display: grid;
    align-content: center;
    justify-items: center;
    gap: 14px;
    padding: 24px;
    text-align: center;
  }
  .say h1 {
    font: 650 28px/1.2 var(--sans);
    letter-spacing: -0.024em;
  }
  .say > p {
    max-width: 46ch;
    color: var(--ink-3);
    font: var(--t-read);
    text-wrap: balance;
  }
  .acts {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 8px;
    margin-top: 8px;
  }
  .hard {
    width: min(440px, 100%);
    margin-top: 26px;
    text-align: left;
  }
  .hard button {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    width: 100%;
    padding: 11px 2px;
    border-top: 1px solid var(--line);
    color: var(--ink-2);
    font: 500 14px/1.4 var(--sans);
  }
  .hard button:hover {
    color: var(--ink);
  }
  .hard .label {
    padding-bottom: 8px;
  }
  @container (width < 520px) {
    .q {
      font-size: 18px;
    }
    article {
      width: calc(100% - 36px);
      padding-top: 28px;
    }
    .said {
      display: none;
    }
  }
</style>

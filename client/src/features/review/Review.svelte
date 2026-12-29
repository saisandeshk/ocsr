<script lang="ts">
  // One question at a time, large and quiet. Space turns it over, 1 to 4 say how it went, and it comes back when it is about to fade.
  // Who would rather write begins to type; then Enter turns it over.
  import Again from "./Again.svelte";
  import Ahead from "./Ahead.svelte";
  import "katex/dist/katex.min.css";
  import "../lesson/lesson.css";
  import { untrack } from "svelte";
  import { ArrowRight, BookOpenText, Check, EyeOff, Undo2 } from "@lucide/svelte";
  import { grades, type Asked, type Card, type Grade } from "../../../../shared/review";
  import { mark, progress, roadmap, standingOf } from "../../core/atlas.svelte";
  import { command } from "../../core/commands.svelte";
  import { look } from "../../core/prefs.svelte";
  import { go, route } from "../../core/router.svelte";
  import { fail, toast } from "../../core/toast.svelte";
  import { due } from "../../ui/ago";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import { pretty, tip } from "../../ui/tip";
  import { openDoc } from "../search/open";
  import { today } from "../today/today.svelte";
  import { review, sitting } from "./review.svelte";
  /** Whether there is a lesson behind it to go back to, or something of the reader's own that explains it. */
  const placed = (c: Pick<Card, "ref"> & Partial<Asked>) => !!c.about || (!!c.ref && !c.ref.startsWith("atlas/"));
  const back = (c: Pick<Card, "ref"> & Partial<Asked>) =>
    (c.about
      ? import("../quiz/quiz.svelte").then((q) => q.openFrom(c.about!))
      : openDoc(c.ref.split("#")[0], c.anchor)
    ).catch(fail);
  const check = $derived(route.query.get("check") ?? "");
  const topic = $derived(route.query.get("topic") ?? "");
  const of = $derived(route.query.get("of") ?? "");
  /** Where a check leads back to: the workspace it was asked from, or the topic's page. */
  const from = $derived(route.query.get("in") ? "/w/" + route.query.get("in") : "/topic/" + check);
  const s = $derived.by(() => {
    const o = { check, topic, of };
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
    ...new Map(
      s.done.filter((d) => d.grade <= 2 && placed(d.card)).map((d) => [d.card.ref || d.card.about!.scope, d.card]),
    ).values(),
  ]);
  let field = $state<HTMLTextAreaElement>();
  let writing = $state(false);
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
    if (typing && typing === field && !e.isComposing) {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        s.turnOver();
      } else if (e.key === "Escape") {
        e.preventDefault();
        field.blur();
      }
    }
    if (typing || e.ctrlKey || e.metaKey || e.altKey) return;
    // Reached with Tab, a button is what Enter and Space are meant for.
    if (/^( |Enter)$/.test(e.key) && (e.target as HTMLElement).closest?.(".review :is(button, a)")) return;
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
    else if (e.key === "u") act(() => s.undo().catch(fail));
    else if (e.key === "e") act(lesson);
    else if (e.key === "s") act(() => s.later_());
    // Any other letter begins the answer.
    else if (/^\S$/u.test(e.key)) field?.focus({ preventScroll: true });
  }
  const lesson = () => {
    const c = s.now;
    if (c && placed(c)) void back(c);
  };
  $effect(() =>
    command({
      id: "review.undo",
      title: "Take the last answer back",
      group: "Review",
      keys: "Mod+Z",
      when: () => s.done.length > 0 && (document.activeElement !== field || !s.words),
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
{#snippet onward()}{#if today.running && today.here}<Button
      look="path"
      size="l"
      icon={ArrowRight}
      onclick={() => void today.on()}
    >
      {today.after ? `On to: ${today.after.name}` : "Finish today"}<kbd aria-hidden="true">{pretty("Alt+G")}</kbd>
    </Button>{/if}{/snippet}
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
        <h1 class="sr">Review</h1>
        <p class="eyebrow">
          {#if placed(c)}<button
              class="cut"
              onclick={lesson}
              {@attach tip(c.about ? "Open what explains it" : "Open it in its lesson", "E")}
            >
              {c.no ? `${c.no} ` : ""}{c.title}
            </button>{:else}<span class="cut">{c.title}</span>{/if}{#if s.second}<i></i><span class="said">
              Once more
            </span>{:else if c.fresh && !check}<i></i><span class="said">New</span>{:else if c.leech}<i></i><span
              class="said leech"
              {@attach tip("You have missed this often. Reading its lesson again helps more than another try.")}
            >
              Keeps slipping
            </span>{/if}
        </p>
        <div class="lesson q">{@html dark(c.q)}</div>
        {#if !s.open}<textarea
            bind:this={field}
            bind:value={s.words}
            rows="1"
            placeholder="Think of the answer, or write it"
            aria-label="Your answer"
            spellcheck="false"
            onfocus={() => (writing = true)}
            onblur={() => (writing = false)}
            {@attach (t: HTMLTextAreaElement) => {
              if (s.writes) t.focus({ preventScroll: true });
              return () => (writing = false);
            }}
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
      {#if s.open}<div class="grades turn">
          {#each grades as g, i}<button class={{ usual: i === 2 }} onclick={() => s.grade((i + 1) as Grade)}>
              <b>{g}</b>{#if !check && !(s.second && i)}<small>{i ? c.next[i] : "again today"}</small>{/if}<kbd>
                {i + 1}
              </kbd>
            </button>{/each}
        </div>{:else}<div class="turn">
          <Button look="path" size="l" onclick={() => s.turnOver()}>
            Show the answer<kbd>{writing ? pretty("Enter") : "Space"}</kbd>
          </Button>
        </div>{/if}
      <!-- Clicked, a button here leaves the keys where they were: Space goes on with the review. -->
      <div
        class="aside"
        role="toolbar"
        tabindex="-1"
        aria-label="This question"
        onmousedown={(e) => e.preventDefault()}
      >
        <span class="num">{s.at + 1} of {total}</span>{#if s.said}<span class="back">
            The last one {s.said}
          </span>{/if}<span class="push"></span>{#if s.done.length}<Button
            look="quiet"
            size="s"
            icon={Undo2}
            label="Take the last answer back"
            keys={writing ? "Mod+Z" : "U"}
            onclick={() => s.undo().catch(fail)}
          />{/if}{#if placed(c)}<Button
            look="quiet"
            size="s"
            icon={BookOpenText}
            label={c.about ? "Open what explains it" : "Open its lesson"}
            keys={writing ? undefined : "E"}
            onclick={lesson}
          />{/if}{#if !check}<Button
            look="quiet"
            size="s"
            icon={EyeOff}
            label="Do not ask this again"
            keys={writing ? undefined : "S"}
            onclick={() => s.later_()}
          />{/if}
      </div>
    </footer>
  {:else if s.failed}<Blank page alert title="The questions did not load">
      {s.failed}{#snippet action()}<Button onclick={() => s.begin()}>Try again</Button>{/snippet}
    </Blank>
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
          {@render onward()}<Button look={today.here ? "quiet" : "solid"} size="l" onclick={() => go("/")}>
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
        <div class="acts">
          {@render onward()}<Button look={today.here ? "quiet" : "solid"} size="l" onclick={() => go("/")}>
            Back to the desk
          </Button>
        </div>{/if}
      {#if hard.length}<div class="hard">
          <p class="label">Worth another look</p>
          {#each hard.slice(0, 6) as c (c.ref || c.about!.scope)}<button onclick={() => back(c)}>
              <span class="cut">{c.no ? `${c.no} ` : ""}{c.title}</span><ArrowRight size={14} />
            </button>{/each}
        </div>{/if}
      {#if !check}<Ahead /><Again large />{/if}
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
  /* It grows along the line under the bar. */
  .line {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 2px;
  }
  .line i {
    display: block;
    height: 100%;
    background: var(--path);
    transition: width var(--move) var(--ease);
  }
  /* The buttons stay in one place from question to question, near what they are about however tall the window is.
     Only an answer longer than that room moves them. */
  .scroll {
    flex: 0 1 auto;
    min-height: min(100% - 130px, 62vh);
    overflow: auto;
  }
  article {
    width: min(680px, 100% - 48px);
    margin: 0 auto;
    padding: max(32px, 16vh) 0 36px;
  }
  .eyebrow {
    margin-bottom: 14px;
  }
  .eyebrow button:hover {
    color: var(--ink);
    text-decoration: underline;
    text-decoration-color: var(--path);
    text-underline-offset: 4px;
  }
  .said {
    flex: none;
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
    border-color: var(--path-line);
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
  .turn {
    display: grid;
    place-items: center;
    width: 100%;
    height: 58px;
  }
  .grades {
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
  }
  .grades button {
    position: relative;
    display: grid;
    align-content: center;
    justify-items: center;
    gap: 3px;
    width: 100%;
    height: 100%;
    border: 1px solid var(--line-2);
    border-radius: var(--r-3);
    transition:
      background var(--fast),
      border-color var(--fast);
  }
  .grades button:hover {
    background: var(--hover);
    border-color: var(--line-3);
  }
  .grades kbd {
    position: absolute;
    top: 7px;
    right: 9px;
    color: var(--ink-4);
    font: 450 11px/1 var(--mono);
  }
  .grades .usual {
    border-color: var(--path-mid);
    background: var(--path-soft);
    --ink-4: var(--ink-3);
  }
  .grades .usual:hover {
    border-color: var(--path-line);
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
  .back {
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
    font: var(--t-title);
    letter-spacing: -0.026em;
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
    .back {
      display: none;
    }
  }
</style>

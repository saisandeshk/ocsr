<script lang="ts">
  // One question at a time about what was just read or watched. What one answers is read and judged, and comes back in Review.
  import { onMount, tick, untrack } from "svelte";
  import { ArrowRight, BookOpenText, Check, Hammer, Play, RotateCw, X } from "@lucide/svelte";
  import { placeOf, type Item, type Quiz, type Verdict } from "../../../../shared/quiz";
  import type { Source } from "../../../../shared/types";
  import { api } from "../../core/api";
  import { desk } from "../../core/desk.svelte";
  import { emit, on } from "../../core/events.svelte";
  import { newest } from "../../core/newest";
  import { prefs } from "../../core/prefs.svelte";
  import { sight } from "../../core/sights.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import { pretty, tip } from "../../ui/tip";
  import { onColor, paint } from "../notes/color";
  import { told } from "../notes/markdown";
  import { onMath } from "../notes/math";
  import "../notes/prose.css";
  import { fail } from "../../core/toast.svelte";
  import Another from "../ask/Another.svelte";
  import { makings } from "../made/made.svelte";
  import { openAbout, sourceOf } from "./quiz.svelte";
  let { source, active }: { source: Source; active: boolean } = $props();
  // svelte-ignore state_referenced_locally
  const id = source.ref!;
  const ws = desk.ws!.id;
  const url = `/quiz/${ws}/${id}`;
  let quiz = $state.raw<Quiz | null>(null);
  let gone = $state("");
  /** The question in front; one past the last is the end. */
  let at = $state(-1);
  let words = $state<Record<number, string>>({});
  /** What was sent and is being read. One may go on meanwhile. */
  let sent = $state<Record<number, string>>({});
  let wrong = $state<Record<number, string>>({});
  let root: HTMLElement;
  let page = $state<HTMLElement>();
  let field = $state<HTMLTextAreaElement>();
  const items = $derived(quiz?.items ?? []);
  const item = $derived<Item | undefined>(items[at]);
  /** Those that are being answered once more, after a second look. */
  let anew = $state<Record<number, boolean>>({});
  const given = $derived(sent[at] ?? (anew[at] ? undefined : item?.given));
  const over = $derived(!!quiz && !quiz.making && items.length > 0 && at >= items.length);
  const right = $derived(items.filter((i) => i.verdict === "right").length);
  /** Where something was missing. */
  const short = $derived(items.flatMap((i, n) => (i.verdict && i.verdict !== "right" ? [n] : [])));
  /** After a second look only those are asked again. */
  const next = $derived(Object.keys(anew).length ? (short.find((n) => n > at && anew[n]) ?? items.length) : at + 1);
  const reading = $derived(Object.keys(sent).length);
  const about = $derived(quiz?.about);
  const word: Record<Verdict, string> = { right: "Right.", partly: "Partly.", missed: "Not quite." };

  const load = newest(async () => {
    try {
      quiz = await api.get<Quiz>(url);
      if (at < 0) {
        const n = quiz.items.findIndex((i) => !i.verdict);
        at = n < 0 ? quiz.items.length : n;
      }
    } catch (e: any) {
      gone = e.message;
    }
  });
  onMount(() => {
    void load();
    const again = () => version++;
    const off = [
      on("quiz", (e: { id: string }) => e.id === id && void load()),
      on("reconnected", () => void load()),
      onColor(again),
      onMath(again),
    ];
    return () => off.forEach((f) => f());
  });

  let version = $state(0);
  const draw = (text: string) => (node: HTMLElement) => {
    void version;
    node.innerHTML = told(text, ws);
    paint(node);
  };
  const asked = (i: Item) => i.q + (i.code ? `\n\n\`\`\`${i.lang ?? ""}\n${i.code}\n\`\`\`` : "");
  /** The way back to where it was explained. */
  const spot = (i: Item) => {
    const p = placeOf(i.where);
    if (!p || !about) return;
    return p.page !== undefined
      ? {
          label: `Explained on page ${p.page}`,
          at: `page ${p.page}`,
          icon: BookOpenText,
          go: () => openAbout(about, { printed: String(p.page) }),
        }
      : {
          label: `Explained at ${i.where}`,
          at: i.where!,
          icon: Play,
          go: () => {
            openAbout(about, { seconds: Math.max(0, p.seconds! - 3) });
            emit("resume", sourceOf(about)?.id);
          },
        };
  };

  async function answer(text: string) {
    const n = at;
    if (!items[n] || given !== undefined) return;
    sent[n] = text;
    delete wrong[n];
    page?.focus({ preventScroll: true });
    try {
      const got = await api.post<Item>(`${url}/${n}`, { answer: text });
      quiz = { ...quiz!, items: quiz!.items.map((x, i) => (i === n ? got : x)) };
      delete anew[n];
    } catch (e: any) {
      wrong[n] = e.message;
    } finally {
      delete sent[n];
    }
  }
  async function go(n: number) {
    at = Math.max(0, Math.min(n, items.length));
    await tick();
    page?.scrollTo({ top: 0 });
    (field ?? page)?.focus({ preventScroll: true });
  }
  function again(list: number[]) {
    for (const n of list) {
      anew[n] = true;
      words[n] = "";
    }
    void go(list[0]);
  }
  async function more() {
    quiz = { ...quiz!, making: true, error: undefined };
    quiz = await api.post<Quiz>(url + "/more").catch((e) => ({ ...quiz!, making: false, error: e.message }));
  }
  function back() {
    if (!about) return;
    openAbout(about);
    if (about.kind === "video") emit("resume", sourceOf(about)?.id);
  }
  // A question that has just been written takes the cursor, unless one is busy elsewhere.
  $effect(() => {
    if (!active || !item) return;
    const takes = desk.takes(source.id);
    untrack(() => {
      if (takes || root.contains(document.activeElement)) (field ?? page)?.focus({ preventScroll: true });
    });
  });
  const grow = (t: HTMLTextAreaElement) => {
    void words[at];
    t.style.height = "0";
    t.style.height = t.scrollHeight + "px";
  };
  function key(e: KeyboardEvent) {
    if (e.ctrlKey || e.metaKey || e.altKey || e.isComposing) return;
    const typing = e.target === field;
    if (e.key === "Enter" && !e.shiftKey) {
      if ((e.target as HTMLElement).closest("button")) return;
      e.preventDefault();
      if (field) words[at]?.trim() && void answer(words[at]);
      else if (given !== undefined) void go(next);
      else if (over) back();
      return;
    }
    if (typing) return;
    // The page has one field. Letters typed after a click beside it are meant for that.
    if (field && /^\S$/u.test(e.key)) return field.focus({ preventScroll: true });
    const n = Number(e.key) - 1;
    if (item?.kind === "pick" && given === undefined && n >= 0 && n < 4) {
      e.preventDefault();
      void answer(String(n));
    } else if (e.key === "ArrowLeft" && at > 0) void go(at - 1);
    else if (e.key === "ArrowRight" && at < items.length) void go(at + 1);
  }
  // A question about the question sees it, and what was answered.
  $effect(() => {
    if (!active) return;
    return sight({
      id: "reading",
      kind: "page",
      order: 10,
      title: () => item && `question ${at + 1}`,
      get: () =>
        item &&
        [
          `They are answering questions about “${about!.title}” from “${about!.of}”. The question in front of them:\n${asked(item)}`,
          item.options && `The options:\n${item.options.map((o) => "- " + o).join("\n")}`,
          given === undefined
            ? "They have not answered it yet: help them to think, and do not give the answer away."
            : `They answered: ${item.kind === "pick" ? (item.options![Number(given)] ?? "nothing") : given || "nothing"}\nA good answer: ${item.a}`,
        ]
          .filter(Boolean)
          .join("\n\n"),
      offers: () =>
        given === undefined
          ? ["Give me a hint"]
          : item?.verdict === "right"
            ? ["Give me an example"]
            : ["Explain it another way", "Give me an example"],
    });
  });
  const goOn = $derived(about?.kind === "video" ? "Go on watching" : "Go on reading");
</script>

<!-- It can hold the focus itself: a click on its margin does not take the keys away. -->
<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<section
  class="quiz"
  aria-label="Questions"
  tabindex="-1"
  bind:this={root}
  onkeydown={key}
  style:--read="{prefs.readSize}px"
>
  {#if gone}<Blank title="These questions are gone" alert>{gone}</Blank>
  {:else if quiz && !items.length && quiz.error}<Blank title="No questions came" alert>
      {quiz.error}{#snippet action()}<Button icon={RotateCw} onclick={more}>Try again</Button><Another
          error={quiz!.error}
          again={more}
        />{/snippet}
    </Blank>
  {:else if quiz}
    <header>
      <p class="eyebrow">
        <button class="cut" onclick={back} {@attach tip("Back to it")}>
          {about!.of}
        </button>{#if about!.title !== about!.of}<i></i><span class="cut">{about!.title}</span>{/if}
      </p>
      <div class="steps" role="group" aria-label="Questions">
        {#each items as i, n (n)}<button
            class={[!anew[n] && i.verdict, { at: n === at, sent: sent[n] !== undefined }]}
            aria-label="Question {n + 1}{i.verdict ? ', ' + i.verdict : ''}"
            aria-current={n === at || undefined}
            onclick={() => go(n)}
          ></button>{/each}{#if quiz.making}<i></i>{/if}
      </div>
    </header>
    <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
    <div class="page" bind:this={page} tabindex="0" role="group" aria-label={item ? `Question ${at + 1}` : "The end"}>
      {#if item}{const i = $derived(item)}{const place = $derived(spot(i))}
        <article>
          <div class="q prose" {@attach draw(asked(i))}></div>
          {#if i.kind === "pick"}<ol class="options">
              {#each i.options! as o, n (n)}{const chosen = $derived(given === String(n))}
                <li>
                  <button
                    class={{ right: given !== undefined && n === i.right, wrong: chosen && n !== i.right }}
                    disabled={given !== undefined}
                    aria-pressed={chosen}
                    onclick={() => answer(String(n))}
                  >
                    <kbd>{n + 1}</kbd><span class="prose" {@attach draw(o)}
                    ></span>{#if given !== undefined && n === i.right}<Check size={16} />{:else if chosen}<X
                        size={16}
                      />{/if}
                  </button>
                </li>{/each}
            </ol>
          {:else if given === undefined}<textarea
              class={{ code: i.kind === "predict" }}
              bind:this={field}
              bind:value={words[at]}
              rows="1"
              placeholder={i.kind === "predict" ? "What it prints" : "In your own words"}
              aria-label="Your answer"
              spellcheck="false"
              {@attach grow}></textarea>{#if wrong[at]}<p class="bad" role="alert">{wrong[at]}</p>{/if}
          {:else if given.trim()}<p class={["mine", { code: i.kind === "predict" }]}>{given}</p>{/if}
          {#if given !== undefined}
            <div class={["said", { none: !given.trim() }]} role="status">
              {#if sent[at] !== undefined}<p class="wait">Reading your answer</p>
              {:else if i.verdict && given.trim()}<div
                  class={["prose", i.verdict]}
                  {@attach draw(`**${word[i.verdict]}** ${[i.have, i.missing].filter(Boolean).join(" ")}`)}
                ></div>{/if}
            </div>
            {#if i.kind === "predict"}<p class="label">It prints</p>
              <pre>{i.out}</pre>{/if}
            <p class="label">{i.kind === "say" ? "A good answer" : "Why"}</p>
            <div class="prose good" {@attach draw(i.a)}></div>
            {#if place}<p class="place">
                <Button size="s" icon={place.icon} onclick={place.go}>{place.label}</Button>
              </p>{/if}
          {/if}
        </article>
      {:else if over}
        <article class="end">
          <h2>
            {right === items.length
              ? "You have understood this"
              : right
                ? `${right} of ${items.length} understood`
                : "Worth a second look"}
          </h2>
          <p class="text">
            {right === items.length ? "" : "Look again where something was missing, then try once more. "}The questions
            come back in Review, just before you would forget them.
          </p>
          <ul>
            {#each items as i, n (n)}{const place = $derived(spot(i))}
              <li class={i.verdict}>
                <button class="to" aria-label={i.q} onclick={() => go(n)}>
                  <i></i><span class="prose" {@attach draw(i.q)}></span>
                </button>{#if place && i.verdict !== "right"}<Button
                    look="quiet"
                    size="s"
                    icon={place.icon}
                    about={place.label}
                    onclick={place.go}
                  >
                    {place.at}
                  </Button>{/if}
              </li>{/each}
          </ul>
          {#if reading}<p class="wait">Reading your last answer</p>{/if}
          <div class="more">
            {#if short.length}<Button size="l" onclick={() => again(short)}>
                {short.length === 1 ? "Try that one again" : `Try those ${short.length} again`}
              </Button>{/if}<Button look={short.length ? "quiet" : "line"} size="l" onclick={more}>
              More questions
            </Button><Button look="quiet" size="l" icon={Hammer} onclick={() => makings.after(id, about!).catch(fail)}>
              An exercise for this
            </Button>
          </div>
          {#if quiz.error}<p class="bad" role="alert">{quiz.error}</p>
            <div class="more"><Another error={quiz.error} again={more} /></div>{/if}
        </article>
      {:else}<article>
          <p class="wait" role="status">
            {items.length ? "Writing another question" : `Reading “${about!.title}”`}
          </p>
        </article>{/if}
    </div>
    <footer>
      {#if item}<span class="num">{at + 1} of {items.length}{quiz.making ? "…" : ""}</span><span class="push"></span>
        {#if given !== undefined}{#if short.includes(at) && sent[at] === undefined}<Button
              look="quiet"
              size="l"
              onclick={() => again([at])}
            >
              Try again
            </Button>{/if}<Button look="path" size="l" onclick={() => go(next)}>
            {next < items.length || quiz.making ? "Next" : "Done"}<kbd>{pretty("Enter")}</kbd>
          </Button>
        {:else}<Button look="quiet" size="l" onclick={() => answer("")}>
            I don't know
          </Button>{#if item.kind !== "pick"}<Button
              look="path"
              size="l"
              disabled={!words[at]?.trim()}
              onclick={() => answer(words[at])}
            >
              Answer<kbd>{pretty("Enter")}</kbd>
            </Button>{/if}{/if}
      {:else if over}<span class="push"></span><Button look="path" size="l" icon={ArrowRight} onclick={back}>
          {goOn}
        </Button>{/if}
    </footer>
  {/if}
</section>

<style>
  .quiz {
    display: flex;
    flex-direction: column;
    height: 100%;
    background: var(--surface);
    outline: none;
    container-type: size;
  }
  header {
    flex: none;
    display: grid;
    gap: 12px;
    padding: 18px 24px 0;
  }
  header,
  footer {
    width: min(100%, 700px);
    margin: 0 auto;
  }
  .eyebrow button:hover {
    color: var(--ink);
    text-decoration: underline;
    text-decoration-color: var(--path);
    text-underline-offset: 4px;
  }
  .eyebrow button {
    flex: 0 1 auto;
  }
  .eyebrow span {
    flex: 0 2 auto;
    color: var(--ink-2);
  }
  .steps {
    display: flex;
    gap: 4px;
  }
  .steps > * {
    display: grid;
    flex: 1;
    align-items: center;
    max-width: 72px;
    height: 12px;
  }
  .steps button::before,
  .steps i::before {
    content: "";
    height: 3px;
    border-radius: 2px;
    background: var(--line-3);
    transition: background var(--move);
  }
  .steps .at::before {
    background: var(--path);
  }
  .steps button:hover::before {
    height: 5px;
  }
  .steps .right::before {
    background: var(--ok);
  }
  .steps .partly::before {
    background: var(--warn);
  }
  .steps .missed::before {
    background: var(--bad);
  }
  .steps button.at:is(.right, .partly, .missed)::before {
    height: 5px;
  }
  .steps i::before,
  .steps .sent::before {
    animation: breathe 1s var(--ease) infinite alternate;
  }
  .page {
    flex: 1;
    min-height: 0;
    overflow: auto;
    scrollbar-gutter: stable both-edges; /* the text stands under the line above it, whether it scrolls or not */
    outline: none;
  }
  article {
    width: min(652px, 100cqw - 48px);
    margin: 0 auto;
    padding: clamp(12px, 7cqh, 64px) 0 32px;
  }
  .q {
    font-size: calc(var(--read) + 3px);
    line-height: 1.55;
    letter-spacing: -0.008em;
  }
  .q :global(p) {
    color: var(--ink);
  }
  .q :global(pre) {
    font-size: 13.5px;
  }
  textarea {
    display: block;
    width: 100%;
    margin-top: 24px;
    padding: 12px 0;
    border: 0;
    border-top: 1px solid var(--line-2);
    background: none;
    outline: none;
    resize: none;
    overflow: hidden;
    color: var(--ink);
    font: 400 var(--read) / 1.6 var(--sans);
  }
  textarea:focus {
    border-color: var(--path-line);
  }
  textarea.code,
  .mine.code {
    font-family: var(--mono);
    font-size: 14px;
  }
  .mine {
    margin-top: 24px;
    padding: 12px 0 0;
    border-top: 1px solid var(--line-2);
    color: var(--ink-3);
    font: 400 var(--read) / 1.6 var(--sans);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .options {
    display: grid;
    gap: 6px;
    margin-top: 22px;
  }
  .options button {
    display: flex;
    align-items: baseline;
    gap: 12px;
    width: 100%;
    padding: 10px 13px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-3);
    color: var(--ink-2);
    text-align: left;
    transition: border-color var(--fast);
  }
  .options button:hover:not(:disabled) {
    border-color: var(--path-line);
    background: var(--hover);
  }
  .options .prose {
    flex: 1;
    min-width: 0;
    font-size: var(--read);
    line-height: 1.5;
  }
  .options kbd {
    color: var(--ink-4);
    font: 500 12px/1 var(--mono);
  }
  .options :global(svg) {
    flex: none;
    align-self: center;
  }
  .options .right {
    border-color: var(--ok);
    color: var(--ok);
  }
  .options .wrong {
    border-color: var(--bad);
    color: var(--bad);
  }
  .options :is(.right, .wrong) .prose {
    color: var(--ink);
  }
  .options button:disabled {
    opacity: 1;
  }
  .options button:disabled:not(.right, .wrong) .prose {
    color: var(--ink-4);
  }
  .said {
    margin-top: 14px;
    min-height: 1.68em;
  }
  .said.none {
    min-height: 0;
    margin: 0;
  }
  .said .prose {
    font-size: var(--read);
  }
  .said :global(strong) {
    color: var(--ok);
  }
  .said .partly :global(strong) {
    color: var(--warn);
  }
  .said .missed :global(strong) {
    color: var(--bad);
  }
  .label {
    margin: 24px 0 7px;
  }
  .good {
    font-size: var(--read);
  }
  pre {
    padding: 11px 14px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-3);
    background: var(--bg);
    color: var(--ink);
    font: 400 13.5px/1.6 var(--mono);
    white-space: pre-wrap;
  }
  .place {
    margin-top: 16px;
  }
  .wait {
    color: var(--ink-4);
    font: 400 var(--read) / 1.68 var(--sans);
    animation: breathe 1.2s var(--ease) infinite alternate;
  }
  @keyframes breathe {
    from {
      opacity: 0.4;
    }
  }
  .bad {
    margin-top: 10px;
    color: var(--bad);
    font: var(--t-ui);
    line-height: 1.5;
  }
  .end h2 {
    font: 650 24px/1.25 var(--sans);
    letter-spacing: -0.02em;
  }
  .end .text {
    margin-top: 8px;
    max-width: 52ch;
    color: var(--ink-3);
    font: 400 var(--read) / 1.6 var(--sans);
    text-wrap: pretty;
  }
  .end ul {
    margin: 22px -10px 18px;
  }
  .more {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }
  .end li {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .to {
    display: flex;
    flex: 1;
    align-items: baseline;
    gap: 12px;
    min-width: 0;
    padding: 9px 10px;
    border-radius: var(--r-2);
    text-align: left;
  }
  .to:hover {
    background: var(--hover);
  }
  .to i {
    flex: none;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--line-3);
  }
  .right > .to i {
    background: var(--ok);
  }
  .partly > .to i {
    background: var(--warn);
  }
  .missed > .to i {
    background: var(--bad);
  }
  .to .prose {
    font-size: calc(var(--read) - 1px);
    line-height: 1.5;
  }
  footer {
    display: flex;
    align-items: center;
    gap: 8px;
    flex: none;
    min-height: 70px;
    padding: 0 24px 6px;
  }
  .push {
    flex: 1;
  }
  @container (width < 460px) {
    header,
    footer {
      padding-left: 16px;
      padding-right: 16px;
    }
    article {
      width: calc(100cqw - 32px);
      padding-top: 22px;
    }
  }
</style>

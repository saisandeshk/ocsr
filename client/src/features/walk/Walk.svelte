<script lang="ts">
  // One place in the code at a time: its lines are marked in the editor, and here stands what they do.
  import { onMount, tick, untrack } from "svelte";
  import { Check, CircleQuestionMark, FileCode, Footprints, Hammer, RotateCw } from "@lucide/svelte";
  import type { Source } from "../../../../shared/types";
  import { lastName, type Stop, type Walk } from "../../../../shared/walk";
  import { api } from "../../core/api";
  import { desk } from "../../core/desk.svelte";
  import { on } from "../../core/events.svelte";
  import { newest } from "../../core/newest";
  import { prefs } from "../../core/prefs.svelte";
  import { sight, type Scope } from "../../core/sights.svelte";
  import { fail } from "../../core/toast.svelte";
  import { ide } from "../../ide/ide.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import { pretty, tip } from "../../ui/tip";
  import Another from "../ask/Another.svelte";
  import { makings } from "../made/made.svelte";
  import { onColor, paint } from "../notes/color";
  import { told } from "../notes/markdown";
  import { onMath } from "../notes/math";
  import "../notes/prose.css";
  import { quizzes } from "../quiz/quiz.svelte";
  import "./walk.css";
  import { CHANGED, walks } from "./walk.svelte";
  let { source, active }: { source: Source; active: boolean } = $props();
  // svelte-ignore state_referenced_locally
  const id = source.ref!;
  const ws = desk.ws!.id;
  const url = `/walks/${ws}/${id}`;
  let walk = $state.raw<Walk | null>(null);
  let gone = $state("");
  /** What is wrong with the place in front: its file is gone, or its lines are. */
  let lost = $state("");
  /** Where its lines are by now. */
  let now = $state.raw<{ from: number; to: number } | null>(null);
  let shown = $state<Record<number, boolean>>({});
  let root: HTMLElement;
  let page = $state<HTMLElement>();
  const stops = $derived(walk?.stops ?? []);
  /** The stop in front. Before the first is what this program is, and after the last what one can do now. */
  const at = $derived(Math.min(source.at?.stop ?? -1, walk && !walk.making ? stops.length : Infinity));
  const stop = $derived<Stop | undefined>(stops[at]);
  const over = $derived(!!walk && !walk.making && stops.length > 0 && at >= stops.length);
  const been = $derived(stops.filter((s) => s.seen).length);
  const name = $derived(walk ? walks.name(walk.root) : "");
  const title = $derived(walk ? walk.wish || `Around ${name}` : source.title);

  const load = newest(() =>
    api.get<Walk>(url).then(
      (w) => void (walk = w),
      (e) => void (walk || (gone = e.message)),
    ),
  );
  /** Where somebody has been: that is all there is to know. */
  const saw = (n: number) =>
    void (walk = { ...walk!, stops: walk!.stops.map((s, i) => (i === n ? { ...s, seen: true } : s)) });
  onMount(() => {
    void load();
    const anew = () => version++;
    const off = [
      on("walk", (e: { id: string; seen?: number }) => {
        if (e.id === id) void (e.seen !== undefined && walk ? saw(e.seen) : load());
      }),
      on("reconnected", () => {
        void load();
        if (late) turn++;
      }),
      onColor(anew),
      onMath(anew),
    ];
    return () => off.forEach((f) => f());
  });

  /** Somebody goes from stop to stop. A tab that has only come back with the desk leaves the editor as it is. */
  let moved = false;
  /** Counts how often they have asked for a place, so that the same one can be asked for again. */
  let turn = $state(0);
  /** The file of this stop, when it was not there. */
  let missing = $state("");
  /** There was no line when its text was asked for. */
  let late = false;
  const front = $derived(active);
  const spot = $derived(stop && `${at} ${stop.path} ${stop.from}`);
  $effect(() => {
    void turn;
    if (!front || !spot || !ide.settled) return;
    const s = untrack(() => stop!);
    let here = true;
    untrack(() => {
      if (!s.seen) void api.post(`${url}/${at}`).catch(() => {});
      now = walks.place(s);
      void walks.show(s, { still: !moved, here: () => here }).then((wrong) => {
        if (!here) return;
        late = wrong === null;
        lost = wrong ?? "";
        missing = wrong && !ide.known.has(s.path) ? s.path : "";
        now = walks.place(s);
        version++; // now it is known which words of the text stand in these lines
      }, fail);
    });
    const off = ide.onChange((path) => {
      if (path !== s.path) return;
      now = walks.follow(s);
      lost = now ? "" : CHANGED;
    });
    return () => {
      here = false;
      off();
      walks.leave();
    };
  });
  // It was thrown away by mistake, and has been brought back.
  $effect(() => {
    if (!missing || !ide.tree || !ide.known.has(missing)) return;
    missing = "";
    turn++;
  });
  async function go(n: number) {
    moved = true;
    turn++;
    lost = missing = "";
    desk.patch(source.id, { at: { stop: Math.max(-1, Math.min(n, stops.length)) } });
    await tick();
    page?.scrollTo({ top: 0 });
    page?.focus({ preventScroll: true });
  }
  /** The answer takes the place of its button, which had the keys. */
  async function reveal() {
    shown[at] = true;
    await tick();
    page?.focus({ preventScroll: true });
    page?.querySelector(".answer")?.scrollIntoView({ block: "nearest" });
  }
  /** On from the beginning to where they have not been yet. */
  const begin = () => {
    const n = stops.findIndex((s) => !s.seen);
    void go(n < 0 ? 0 : n);
  };
  function key(e: KeyboardEvent) {
    if (e.ctrlKey || e.metaKey || e.altKey || e.shiftKey || !walk) return;
    const forth = e.key === "ArrowRight" || (e.key === "Enter" && !(e.target as HTMLElement).closest("button, a"));
    if (forth && at < stops.length && (stops[at + 1] || !walk.making)) at < 0 ? begin() : void go(at + 1);
    else if (e.key === "ArrowLeft" && at >= 0) void go(at - 1);
    else return;
    e.preventDefault();
  }
  // A walk that was just asked for takes the keys, unless one is busy elsewhere.
  $effect(() => {
    if (active && page && desk.takes(source.id)) page.focus({ preventScroll: true });
  });
  async function again() {
    walk = { ...walk!, stops: [], what: "", making: true, error: undefined };
    walk = await api.post<Walk>(url + "/again").catch((e) => ({ ...walk!, making: false, error: e.message }));
  }

  let version = $state(0);
  const draw = (text: string) => (node: HTMLElement) => {
    void version;
    node.innerHTML = told(text, ws);
    paint(node);
    // What stands between backticks and in the marked lines as well can be pointed at.
    const s = untrack(() => stop);
    for (const c of node.querySelectorAll("code"))
      if (s && !c.closest("pre") && walks.word(s, c.textContent!)) c.classList.add("spot");
  };
  const point = (e: Event) => {
    const c = (e.target as HTMLElement).closest("code.spot");
    walks.point(stop, e.type === "pointerleave" || !c ? "" : c.textContent!, e.type === "click");
  };

  const text = (n?: number) =>
    api.get<{ text: string }>(`${url}/text${n === undefined ? "" : "?stop=" + n}`).then((r) => r.text);
  const scopes = (): Scope[] => {
    if (!stops.length || walk?.making) return [];
    const each = stops.map((s, n): Scope => ({
      id: `walk/${id}/${n}`,
      title: s.title,
      note: lastName(s.path),
      at: { stop: n },
      text: () => text(n),
    }));
    return [
      { id: `walk/${id}`, title, note: `${stops.length} stops`, at: { stop: -1 }, text: () => text() },
      ...(each[at] ? [each[at], ...each.filter((_, n) => n !== at)] : each),
    ];
  };
  $effect(() => {
    if (!active) return;
    return sight({
      id: "reading",
      kind: "page",
      order: 10,
      title: () => walk && (stop?.title ?? title),
      get: async () =>
        `They are shown around in “${name}”${walk?.wish ? `, to understand: ${walk.wish}` : ""}. ${
          stop
            ? `They are at stop ${at + 1} of ${stops.length}, and its lines are marked in the editor:\n\n${await text(at)}`
            : await text()
        }`,
      offers: () =>
        stop
          ? ["Why is it written like this?", "What would go wrong without it?", "Show it with small numbers"]
          : ["What should I read first?"],
      scopes,
      none: () => (walk?.making ? "The walk is still being made." : "There is nothing to read here yet."),
    });
  });
  const ask = (wish: string) => void walks.start(walk!.root, wish).catch(fail);
</script>

<!-- It can hold the focus itself: a click on its margin does not take the keys away. -->
<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<section
  class="walk"
  aria-label="A walk through the code"
  tabindex="-1"
  bind:this={root}
  onkeydown={key}
  style:--read="{prefs.readSize}px"
>
  {#if gone}<Blank title="This walk is gone" alert>{gone}</Blank>
  {:else if walk && !stops.length && !walk.making}<Blank title="This walk is not written yet" alert>
      {walk.error}{#snippet action()}<Button icon={RotateCw} onclick={again}>Try again</Button><Another
          error={walk!.error}
          {again}
        />{/snippet}
    </Blank>
  {:else if walk}
    <!-- The first page has all of this in it. -->
    {#if at >= 0}<header>
        <p class="eyebrow">
          <button class="cut" onclick={() => go(-1)} {@attach tip("All stops")}>{name}</button>{#if walk.wish}<i
            ></i><span class="cut">
              {walk.wish}
            </span>{/if}
        </p>
        <div class="steps" role="group" aria-label="Stops">
          {#each stops as s, n (n)}<button
              class={{ at: n === at, seen: s.seen }}
              aria-label="Stop {n + 1}: {s.title}"
              aria-current={n === at || undefined}
              onclick={() => go(n)}
              {@attach tip(s.title)}
            ></button>{/each}{#if walk.making}<i></i>{/if}
        </div>
      </header>{/if}
    <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
    <div class="page" bind:this={page} tabindex="0" role="group" aria-label={stop ? `Stop ${at + 1}` : title}>
      {#if stop}{const s = $derived(stop)}{const on = $derived(now ?? s)}
        <article>
          <button class="place" onclick={() => go(at)} {@attach tip("Show it in the editor")}>
            <FileCode size={14} strokeWidth={1.75} /><b>{lastName(s.path)}</b><span>
              {on.from}{on.to > on.from ? `–${on.to}` : ""}
            </span>
          </button>
          <h2>{s.title}</h2>
          {#if lost}<p class="bad" role="alert">{lost}</p>{/if}
          <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
          <div class="prose" onpointerover={point} onpointerleave={point} onclick={point} {@attach draw(s.text)}></div>
          {#if s.ask}<div class="ask">
              <p class="label">Look, and think</p>
              <div class="prose" {@attach draw(s.ask)}></div>
              {#if shown[at]}<div class="prose answer" role="status" {@attach draw(s.answer!)}></div>
              {:else}<Button size="s" onclick={reveal}>Show the answer</Button>{/if}
            </div>{/if}
        </article>
      {:else if over}
        <article class="end">
          <h2>You have seen how it works</h2>
          {#if walk.tries.length}<p class="label">Now change something</p>
            <ul class="tries">
              {#each walk.tries as t (t)}<li class="prose" {@attach draw(t)}></li>{/each}
            </ul>{/if}
          {#if walk.next.length}<p class="label">Or walk on</p>
            {#each walk.next as n (n)}<button class="entry" onclick={() => ask(n)}>
                <Footprints size={16} strokeWidth={1.75} /><b class="cut">{n}</b>
              </button>{/each}{/if}
          <div class="more">
            <Button size="l" icon={CircleQuestionMark} onclick={() => quizzes.start({ ...scopes()[0] }).catch(fail)}>
              Quiz me on this
            </Button><Button
              look="quiet"
              size="l"
              icon={Hammer}
              onclick={() => makings.start({ ...scopes()[0] }).catch(fail)}
            >
              An exercise for this
            </Button>
          </div>
        </article>
      {:else if at >= stops.length}<article>
          <p class="wait" role="status">Writing the next stop</p>
        </article>
      {:else}<article class="start">
          {#if walk.wish}<p class="eyebrow"><span class="cut">{name}</span></p>{/if}
          <h2>{title}</h2>
          {#if walk.what}<div class="prose" {@attach draw(walk.what)}></div>
          {:else}<p class="wait" role="status">
              {walk.reads.length
                ? `Reading ${walk.reads
                    .slice(0, 4)
                    .map(lastName)
                    .join(", ")}${walk.reads.length > 4 ? ` and ${walk.reads.length - 4} more` : ""}`
                : "Looking through the files"}
            </p>{/if}
          {#if stops.length}<ol>
              {#each stops as s, n (n)}<li>
                  <button class={["to", { seen: s.seen }]} onclick={() => go(n)}>
                    <i>
                      {#if s.seen}<Check size={13} strokeWidth={2.5} />{:else}{n + 1}{/if}
                    </i><b class="cut">{s.title}</b><small class="cut">{lastName(s.path)}</small>
                  </button>
                </li>{/each}
            </ol>{/if}
          {#if walk.making && walk.what}<p class="wait" role="status">Writing the way through it</p>
          {:else if walk.error}<p class="bad" role="alert">{walk.error}</p>
            <div class="more">
              <Button icon={RotateCw} onclick={again}>Write it again</Button><Another error={walk.error} {again} />
            </div>
          {:else if walk.of > walk.reads.length && stops.length}<p class="read">
              {walk.reads.length} of its {walk.of} files were read for this.
            </p>{/if}
        </article>{/if}
    </div>
    <footer>
      {#if stop}<span class="num">{at + 1} of {stops.length}{walk.making ? "…" : ""}</span>{/if}<span class="push"
      ></span>
      {#if at >= 0}<Button look="quiet" size="l" onclick={() => go(at - 1)}>Back</Button>{/if}
      {#if !over && stops.length}<Button
          look="path"
          size="l"
          disabled={!stops[at + 1] && walk.making}
          onclick={() => (at < 0 ? begin() : go(at + 1))}
        >
          {at >= 0 ? (at + 1 < stops.length || walk.making ? "Next" : "Done") : been ? "Go on" : "Start"}<kbd>
            {pretty("Enter")}
          </kbd>
        </Button>{/if}
    </footer>
  {/if}
</section>

<style>
  .walk {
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
  .eyebrow button {
    flex: 0 1 auto;
  }
  .eyebrow button:hover {
    color: var(--ink);
    text-decoration: underline;
    text-decoration-color: var(--path);
    text-underline-offset: 4px;
  }
  .eyebrow span {
    flex: 0 2 auto;
    color: var(--ink-2);
  }
  .steps {
    display: flex;
    gap: 4px;
    min-height: 12px;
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
  .steps .seen::before {
    background: color-mix(in srgb, var(--path) 45%, var(--line-3));
  }
  .steps .at::before {
    height: 5px;
    background: var(--path);
  }
  .steps button:hover::before {
    height: 5px;
  }
  .steps i::before {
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
    padding: clamp(12px, 6cqh, 56px) 0 32px;
  }
  h2 {
    font: 650 24px/1.25 var(--sans);
    letter-spacing: -0.02em;
    text-wrap: balance;
  }
  .place {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    height: 26px;
    margin: 0 0 8px -8px;
    padding: 0 8px;
    border-radius: var(--r-2);
    color: var(--ink-3);
    font: 400 13px/1 var(--mono);
  }
  .place:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .place b {
    color: var(--path);
    font-weight: 500;
  }
  .prose {
    margin-top: 14px;
    font-size: var(--read);
  }
  .prose :global(code.spot) {
    cursor: pointer;
    text-decoration: underline;
    text-decoration-color: color-mix(in srgb, var(--path) 55%, transparent);
    text-underline-offset: 4px;
  }
  .prose :global(code.spot:hover) {
    color: var(--path);
    text-decoration-color: var(--path);
  }
  .ask {
    margin-top: 28px;
    padding-top: 18px;
    border-top: 1px solid var(--line-2);
  }
  .ask .prose {
    margin: 0 0 14px;
  }
  .ask .answer {
    margin: 0;
    color: var(--ink-3);
    scroll-margin-bottom: 24px;
  }
  .label {
    margin: 0 0 7px;
  }
  .start {
    padding-top: clamp(28px, 11cqh, 110px);
  }
  .start .eyebrow {
    margin-bottom: 6px;
  }
  .start ol {
    margin: 24px -10px 0;
  }
  .to {
    display: flex;
    align-items: center;
    gap: 12px;
    width: 100%;
    height: 40px;
    padding: 0 10px;
    border-radius: var(--r-3);
    color: var(--ink-2);
    font: 400 14.5px/1.4 var(--sans);
    text-align: left;
  }
  .to:hover {
    background: var(--hover);
  }
  .to i {
    display: grid;
    flex: none;
    place-items: center;
    width: 22px;
    height: 22px;
    border: 1px solid var(--line-3);
    border-radius: 50%;
    color: var(--ink-3);
    font: 500 11.5px/1 var(--mono);
  }
  .to.seen i {
    border-color: transparent;
    background: color-mix(in srgb, var(--path) 18%, transparent);
    color: var(--path);
  }
  .to b {
    color: var(--ink);
    font-weight: 500;
  }
  .to small {
    flex: none;
    max-width: 40%;
    margin-left: auto;
    color: var(--ink-4);
    font: 400 12.5px/1.4 var(--mono);
  }
  .end .label {
    margin: 28px 0 7px;
  }
  .tries {
    display: grid;
    gap: 10px;
    padding-left: 18px;
    list-style: disc;
  }
  .tries li {
    display: list-item;
    margin: 0;
  }
  .tries li::marker {
    color: var(--path);
  }
  .more {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 28px;
  }
  .wait {
    margin-top: 14px;
    color: var(--ink-4);
    font: 400 var(--read) / 1.68 var(--sans);
    animation: breathe 1.2s var(--ease) infinite alternate;
  }
  @keyframes breathe {
    from {
      opacity: 0.4;
    }
  }
  .read {
    margin-top: 18px;
    color: var(--ink-4);
    font: var(--t-ui);
  }
  .bad {
    margin: 10px 0;
    color: var(--bad);
    font: var(--t-ui);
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

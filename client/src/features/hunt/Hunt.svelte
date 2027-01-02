<script lang="ts">
  // The page of a program with one mistake: what it should do, help in steps for whoever asks, and at the end what it was.
  import "katex/dist/katex.min.css";
  import "../lesson/lesson.css";
  import { untrack } from "svelte";
  import { ArrowRight, Bug, Check, ChevronRight, Play } from "@lucide/svelte";
  import { markOf, type HuntHelp, type HuntPage } from "../../../../shared/hunts";
  import { langName } from "../../../../shared/syntax";
  import type { Source } from "../../../../shared/types";
  import { api, enc } from "../../core/api";
  import { progress } from "../../core/atlas.svelte";
  import { command, run } from "../../core/commands.svelte";
  import { desk, openLink } from "../../core/desk.svelte";
  import { on } from "../../core/events.svelte";
  import { look, prefs } from "../../core/prefs.svelte";
  import { sight } from "../../core/sights.svelte";
  import { fail } from "../../core/toast.svelte";
  import { ide } from "../../ide/ide.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import { checker } from "../practice/checker.svelte";
  import { here } from "../route/route.svelte";
  import { openDoc } from "../search/open";
  import { openIn } from "../topic/topic";
  import Change from "./Change.svelte";
  import { clueOf } from "./clue";
  import { openHunt, thing } from "./hunts.svelte";
  import Said from "../../ui/Said.svelte";
  let { source, active }: { source: Source; active: boolean } = $props();
  const ref = untrack(() => source.ref!);
  let h = $state.raw<HuntPage>();
  let failed = $state("");
  let gone = $state(false);
  let busy = $state("");
  let view = $state<HTMLElement>();
  let body = $state<HTMLElement>();

  async function load() {
    failed = "";
    try {
      const was = h?.state;
      h = await api.get<HuntPage>(`/hunt/${enc(ref)}?in=${desk.ws?.id ?? ""}`);
      // It has just been found: that is said at the top.
      if (was && was !== h.state && h.end) view?.scrollTo({ top: 0 });
    } catch (e: any) {
      if (!h) failed = e.message;
      gone = e.status === 404;
    }
  }
  void load();
  $effect(() => {
    const stops = [
      on("progress", ({ marks }) => markOf(ref) in marks && void load()),
      on("reconnected", () => void load()),
    ];
    return () => stops.forEach((f) => f());
  });
  const over = $derived(!!h?.end);
  /** Whoever has found one knows how it goes. */
  const practiced = $derived(
    Object.keys(progress.marks).some((r) => r.startsWith("hunt/") && progress.marks[r].passed),
  );
  const begun = $derived(!!h?.path && h.state !== "new");
  /** One thing at a time: a second click waits for nothing and does nothing. */
  async function once(what: string, f: () => Promise<unknown>) {
    if (busy) return;
    busy = what;
    try {
      await f();
    } catch (e) {
      fail(e);
    } finally {
      busy = "";
    }
  }
  /** Puts the program into the workspace, where it is not there yet, and into the editor. */
  async function open(at?: { line: number }) {
    const { path } = await api.post<{ path: string }>("/hunt/begin/" + enc(ref), { workspace: desk.ws!.id });
    if (h!.path !== path) await load();
    await ide.open(path, at);
    if (desk.ws?.view === "read") desk.set({ view: "both" });
    return path;
  }
  const start = () =>
    once("open", async () => {
      desk.mark(source.id, { help: 0, clue: undefined });
      help = undefined;
      await open();
    });
  // It may take its time, or never end: nobody waits for it here.
  const check = () => once("check", async () => void checker.check(await open()));

  /* ── Help ────────────────────────────────────────────────────────────── */
  let help = $state.raw<HuntHelp>();
  const steps = $derived<number>(source.at?.help ?? 0);
  const result = $derived(h?.path ? checker.results[h.path] : undefined);
  // What the last check said, or what was seen before the page was opened again.
  const clue = $derived(clueOf(result) ?? (result ? undefined : source.at?.clue));
  const ask = async () => {
    help = await api.post<HuntHelp>("/hunt/help/" + enc(ref), { workspace: desk.ws!.id });
  };
  // The lines move with every change that is saved.
  $effect(() => {
    if (steps < 1 || over || !begun) return;
    void ask().catch(() => {});
    return on("saved", ({ path }) => path === h?.path && void ask().catch(() => {}));
  });
  /** A program that is one function needs no step for which. */
  const next = $derived(steps === 1 && help && !help.inside ? 3 : steps + 1);
  const offer = $derived(["What goes wrong", "Which function it is in", "Which lines to look at"][next - 1]);
  const go = () =>
    once("help", async () => {
      const to = next;
      if (to === 1) {
        const path = await open();
        if (!checker.holds(path)) await checker.check(path, false);
        // Nothing can be said about a program that was mended in the meantime: the page has turned already.
        if (over) return;
      } else await ask();
      desk.mark(source.id, { help: to, clue: clueOf(checker.results[h!.path!]) ?? source.at?.clue });
    });
  const show = () =>
    once("show", async () => {
      await api.post("/hunt/show/" + enc(ref), { workspace: desk.ws!.id });
      await load();
    });
  const range = (l: HuntHelp["lines"][number]) =>
    l.missing ? `${l.from} and ${l.to}` : l.from === l.to ? `${l.from}` : `${l.from} to ${l.to}`;

  /* ── The text ────────────────────────────────────────────────────────── */
  // Figures arrive in the colors of the page they will stand on.
  const dress = (html: string) =>
    look.dark
      ? html.replace(/(<figure class="fig"[^>]*data-themes[^>]*>\s*<img src="[^"?]+)"/g, '$1?theme=dark"')
      : html;
  const read = (to: string) => {
    const [doc, anchor] = to.split("#");
    void openDoc(doc, anchor).catch(fail);
  };
  function clicked(e: MouseEvent) {
    const a = (e.target as HTMLElement).closest<HTMLAnchorElement>("a");
    if (!a) return;
    e.preventDefault();
    if (a.dataset.ref) read(a.dataset.ref);
    else if (/^https?:/.test(a.href)) void openLink(a.href).catch(fail);
  }
  const day = (at: number) => new Date(at).toLocaleDateString("en-GB", { day: "numeric", month: "long" });
  const wrongLines = $derived(h?.end?.mistake.reduce((n, p) => n + Math.max(p.was.length, p.now.length), 0) ?? 0);
  $effect(() => {
    if (!active || !h || !body) return;
    return sight({
      id: "reading",
      kind: "page",
      order: 10,
      title: () => `Find the mistake: ${h!.title}`,
      get: () => body?.innerText,
      offers: () => (over ? ["Explain this mistake"] : ["Give me a hint"]),
    });
  });
  $effect(() => {
    if (active && view && desk.takes(source.id)) view.focus({ preventScroll: true });
  });
  $effect(() => {
    // On a route the same key goes on with that.
    const next = active && !here.route && h?.end && h.next;
    if (!next) return;
    return untrack(() =>
      command({
        id: "hunt.on",
        title: "Go on to the next mistake",
        group: "Practice",
        keys: "Alt+G",
        icon: Bug,
        run: () => openHunt(next.id),
      }),
    );
  });
</script>

{#snippet task(h: HuntPage)}<article class="lesson">
    {#if !h.end}<h2>What it should do</h2>{/if}
    {@html dress(h.text)}
  </article>
  {#each h.more as m (m.title)}<details>
      <summary><ChevronRight size={14} />{m.title}</summary>
      <article class="lesson">{@html dress(m.html)}</article>
    </details>{/each}{/snippet}
<div class="hunt">
  <div class="tools">
    <span class="cut">Find the mistake</span><span class="over cut">{h?.title ?? source.title}</span>
    {#if h?.state === "found"}<span class="done"><Check size={13} strokeWidth={2.25} />Found</span>{/if}
  </div>
  <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
  <div
    bind:this={view}
    class="view"
    style:--read="{prefs.readSize}px"
    tabindex="0"
    role="document"
    aria-label={h?.title ?? source.title}
  >
    <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
    <div class="page" bind:this={body} onclick={clicked}>
      {#if h}
        <header>
          <p class="eyebrow">
            <Bug size={14} strokeWidth={1.75} /><b>{langName[h.lang]}</b><i></i><span>
              {h.lines} lines
            </span>
          </p>
          <h1>{h.title}</h1>
        </header>
        {#if h.end}{const end = $derived(h.end)}
          <p class="says"><Said text={end.says} /></p>
          {#if end.large}<p class="lead">
              It passes. The mistake itself was {wrongLines === 1 ? "one line" : `${wrongLines} lines`}:
            </p>{/if}
          <Change pieces={end.mistake} label="The mistake, and how it was meant" />
          {#if end.yours}<h2>What you changed</h2>
            <Change pieces={end.yours} label="What you changed" />
            {#if end.more}<p class="small">
                And {end.more} more {end.more === 1 ? "line" : "lines"}.
              </p>{/if}{:else if h.state === "found"}<p class="small">You mended it the way it was meant.</p>{/if}
          {#if h.state === "shown" && end.due}<p class="small">
              It comes back on {day(end.due)}, for you to find it yourself.
            </p>{/if}
          <div class="do">
            {#if h.next}<Button
                look="path"
                size="l"
                icon={ArrowRight}
                keys={here.route ? "" : "Alt+G"}
                label="On to the next one"
                onclick={() => openHunt(h!.next!.id)}
              >
                <span class="cut">Next: {h.next.title}</span>
              </Button>{/if}{#if h.read}<Button look="quiet" size="l" onclick={() => read(h!.read!.ref)}>
                Read about it
              </Button>{/if}
          </div>
          <details>
            <summary><ChevronRight size={14} />What the program should do</summary>
            {@render task(h)}
          </details>
        {:else}
          <p class="lead">
            {#if practiced}This program is right but for one place.{:else}This program is right but for one place. Read
              it, run it, follow it in the debugger, and mend it. Check says when it does what it should.{/if}
          </p>
          {#if h.spoils && h.state === "new"}<p class="small">
              It is a solution of an exercise that you have not solved yet, and shows how it is done.
            </p>{/if}
          <div class="do">
            {#if h.other}{const o = $derived(h.other)}<Button
                look="path"
                size="l"
                icon={ArrowRight}
                onclick={() => once("open", () => openIn(o.workspace, thing(h!)))}
              >
                <span class="cut">Go on in {o.name}</span>
              </Button><Button look="quiet" size="l" busy={busy === "open"} onclick={start}>Start here</Button>
            {:else if begun}<Button
                look="path"
                size="l"
                icon={ArrowRight}
                busy={busy === "open"}
                onclick={() => once("open", () => open())}
              >
                <span class="cut">Open the program</span>
              </Button><Button size="l" icon={Check} busy={checker.busy} onclick={check}>Check</Button>
            {:else}<Button look="path" size="l" icon={Play} busy={busy === "open"} onclick={start}>
                Start
              </Button>{#if h.spoils}<Button look="quiet" size="l" onclick={() => read(h!.ref)}>
                  Solve it yourself first
                </Button>{/if}{/if}
          </div>
          {#if begun}<section class="help" aria-label="Help" aria-live="polite">
              {#if steps >= 1}<div class="step">
                  <span class="label">What goes wrong</span>
                  {#if result?.broken}<p>The tests cannot run now. The panel below the code says why.</p>
                  {:else if clue}<p>
                      <b>{clue.name}</b>{#if clue.says}<Said text={clue.says} />{" "}{/if}{#if result}<button
                          class="link"
                          onclick={() => ide.show("tests")}
                        >
                          See the test
                        </button>{/if}
                    </p>{:else}<p>Check says which test fails first.</p>{/if}
                </div>{/if}
              {#if steps >= 2 && help?.inside}<div class="step">
                  <span class="label">Where</span>
                  <p>It is in <code>{help.inside}</code>.</p>
                </div>{/if}
              {#if steps >= 3 && help}<div class="step">
                  <span class="label">Which lines</span>
                  <p>
                    {#each help.lines as l, i}{i ? ", and " : ""}{l.missing
                        ? i
                          ? "something between "
                          : "Something is missing between "
                        : i
                          ? "in "
                          : "Look at "}<button class="link" onclick={() => once("open", () => open({ line: l.from }))}>
                        {l.from === l.to ? "line" : "lines"}
                        {range(l)}
                      </button>{/each}.
                    {#if help.touched}You have changed that place already, and it is not right yet.{/if}
                  </p>
                </div>{/if}
              <div class="ask">
                {#if offer}<button class="more" disabled={!!busy} aria-busy={busy === "help"} onclick={go}>
                    <span>{offer}</span><small>{steps ? "" : "Help, one step at a time"}</small><ChevronRight
                      size={14}
                    />
                  </button>{:else}<button class="more" disabled={!!busy} onclick={show}>
                    <span>Show me the mistake</span><ChevronRight size={14} />
                  </button>{/if}
              </div>
            </section>{/if}
          {@render task(h)}
        {/if}
      {:else if failed}<Blank page alert title={gone ? "This program is gone" : "This page did not load"}>
          {failed}{#snippet action()}{#if gone}<Button onclick={() => run("hunt.open")}>
                Find another one
              </Button>{:else}<Button onclick={load}>Try again</Button>{/if}{/snippet}
        </Blank>{/if}
    </div>
  </div>
</div>

<style>
  .hunt {
    display: flex;
    flex-direction: column;
    height: 100%;
    min-width: 0;
    background: var(--surface);
  }
  .tools {
    display: flex;
    align-items: baseline;
    gap: 8px;
    flex: none;
    height: var(--h-tool);
    padding: 0 12px;
    border-bottom: 1px solid var(--line);
    color: var(--ink-2);
    font: 450 12.5px/var(--h-tool) var(--sans);
  }
  .over {
    flex: 0 9 auto;
    color: var(--ink-4);
  }
  .over::before {
    content: "/";
    margin-right: 8px;
    color: var(--line-3);
  }
  .done {
    display: flex;
    flex: none;
    align-items: center;
    align-self: center;
    gap: 5px;
    margin-left: auto;
    color: var(--ink-4);
    font: 500 11px/1 var(--mono);
  }
  .done :global(svg) {
    color: var(--path);
  }
  .view {
    flex: 1;
    min-height: 0;
    overflow: hidden auto;
    outline: none;
    container-type: inline-size;
    font-size: var(--read);
  }
  .page {
    max-width: calc(43em + 108px);
    margin: 0 auto;
    padding: 38px 50px 90px 58px;
  }
  .eyebrow b {
    color: var(--ink);
    font-weight: 550;
  }
  h1 {
    margin: 0.36em 0 0.62em;
    font: 660 1.94em/1.15 var(--sans);
    letter-spacing: -0.028em;
  }
  h2 {
    margin: 1.7em 0 0.6em;
    font: 600 1.05em/1.3 var(--sans);
    letter-spacing: -0.012em;
  }
  .lead,
  .says {
    max-width: 36.5em;
    margin-bottom: 1.2em;
    color: var(--ink-2);
    line-height: 1.6;
  }
  .says {
    color: var(--ink);
    font-size: 1.14em;
  }
  .small {
    max-width: 40em;
    margin: 0.9em 0;
    color: var(--ink-3);
    font: 400 14px/1.55 var(--sans);
  }
  .do {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    margin: 1.4em 0 2em;
  }
  .help {
    margin: 0 0 2.2em;
    border: solid var(--line);
    border-width: 1px 0;
  }
  .step {
    display: grid;
    grid-template-columns: 128px minmax(0, 1fr);
    align-items: baseline;
    padding: 11px 0;
    border-bottom: 1px solid var(--line);
  }
  .step p {
    color: var(--ink-2);
    font: 400 14px/1.6 var(--sans);
    overflow-wrap: anywhere;
  }
  .step b {
    display: block;
    color: var(--ink);
    font-weight: 550;
  }
  .step :global(code) {
    color: var(--ink);
    font: 450 0.92em/1.4 var(--mono);
  }
  .says :global(code) {
    font: 450 0.9em/1.4 var(--mono);
  }
  .more {
    display: flex;
    align-items: center;
    gap: 12px;
    width: 100%;
    height: 42px;
    color: var(--ink-2);
    font: 500 14px/1.4 var(--sans);
  }
  .more small {
    margin-left: auto;
    color: var(--ink-4);
    font-size: 12.5px;
  }
  .more :global(svg) {
    flex: none;
    color: var(--ink-4);
  }
  .more span:only-of-type:not(:has(+ small)) {
    margin-right: auto;
  }
  .more:hover {
    color: var(--ink);
  }
  .link {
    color: inherit;
    text-decoration: underline;
    text-decoration-color: var(--path);
    text-underline-offset: 3px;
  }
  details {
    margin-top: 1.4em;
    border-top: 1px solid var(--line);
  }
  summary {
    display: flex;
    align-items: center;
    gap: 7px;
    height: 42px;
    color: var(--ink-2);
    font: 500 14px/1.4 var(--sans);
    cursor: pointer;
    list-style: none;
  }
  summary:hover {
    color: var(--ink);
  }
  summary :global(svg) {
    color: var(--ink-4);
    transition: rotate var(--fast);
  }
  details[open] > summary :global(svg) {
    rotate: 90deg;
  }
  @container (width < 620px) {
    .page {
      padding: 26px 20px 70px;
    }
    h1 {
      font-size: 1.62em;
    }
    .step {
      grid-template-columns: 1fr;
      gap: 3px;
    }
  }
</style>

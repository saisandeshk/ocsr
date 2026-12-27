<script lang="ts">
  // Questions about what is in front of you, and their answers. Under the question stands what went along with it.
  import { onMount, tick, untrack } from "svelte";
  import {
    ArrowUp,
    ChevronDown,
    Copy,
    NotebookPen,
    PanelBottom,
    PanelRight,
    RotateCw,
    Shapes,
    Square,
    Trash2,
    X,
  } from "@lucide/svelte";
  import { run } from "../../core/commands.svelte";
  import { desk } from "../../core/desk.svelte";
  import { emit } from "../../core/events.svelte";
  import { prefs, setPref } from "../../core/prefs.svelte";
  import { api } from "../../core/api";
  import { fail, toast } from "../../core/toast.svelte";
  import { ide } from "../../ide/ide.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { tip } from "../../ui/tip";
  import Zoom from "../lesson/Zoom.svelte";
  import { onColor, paint } from "../notes/color";
  import { linked, told } from "../notes/markdown";
  import { onMath } from "../notes/math";
  import "../notes/prose.css";
  import { asking, HOW, type Turn } from "./ask.svelte";
  import { DRAW, picture, settle, standalone } from "./drawing";

  let log: HTMLElement;
  let version = $state(0);
  let front = desk.ws?.active;
  $effect(() => {
    if (desk.ws?.active === front) return;
    front = desk.ws?.active;
    untrack(() => asking.room(false));
  });
  const side = $derived(prefs.drawerSide === "right");
  const offers = $derived.by(() => {
    const own = asking.passage ? ["Explain this", "Draw it", "Give me an example", "Why is it so?"] : [];
    const seen = asking.sees
      .filter(({ s }) => !asking.away.includes(s.id))
      // What went wrong comes first, then what is being read, then the code.
      .sort((a, b) => rank(a.s.kind) - rank(b.s.kind))
      .flatMap(({ s }) => [...(s.offers?.() ?? []), ...(/page|moment|state/.test(s.kind) ? ["Draw it"] : [])]);
    return [...new Set([...own, ...seen])].slice(0, 4);
  });
  const rank = (kind: string) => ["tests", "state", "output", "page", "moment", "code"].indexOf(kind);

  const others = $derived(asking.people.filter((p) => p.value !== asking.using));
  /** How thoroughly, and by whom: where there is something to choose. */
  const ways = (): Item[] => {
    const pick = (change: Parameters<typeof asking.choose>[0]) => () => {
      asking.choose(change);
      asking.field?.focus();
    };
    const how: Item[] =
      asking.using === "own"
        ? []
        : [
            { heading: "How" },
            ...HOW.map((h) => ({
              label: h.label,
              checked: asking.how === h.value,
              run: pick({ how: h.value }),
            })),
          ];
    const who: Item[] = others.length
      ? [
          { heading: "Who answers" },
          ...asking.people.map((p) => ({
            label: p.label,
            note: asking.spent[p.value],
            checked: asking.using === p.value,
            run: pick({ using: p.value }),
          })),
        ]
      : [];
    return [...how, ...who];
  };

  onMount(() => {
    void asking.load();
    void asking.look();
    asking.enter();
    const again = () => version++;
    const off = [onColor(again), onMath(again)];
    return () => off.forEach((f) => f());
  });
  /** `list.c:25` in an answer leads there. */
  const spot = /^([\w./-]+\.\w+):(\d+)$/;
  const draw = (t: Turn) => (node: HTMLElement) => {
    void version;
    const ws = untrack(() => desk.ws?.id ?? "");
    const p = picture(t.answer);
    if (p) {
      node.innerHTML = told(p.before, ws);
      node.append(p.figure);
      node.insertAdjacentHTML("beforeend", told(p.after, ws));
      if (!t.live) {
        settle(p.figure);
        p.figure.tabIndex = 0;
        p.figure.setAttribute("role", "button");
        p.figure.setAttribute("aria-label", "Show the picture large");
      }
    } else node.innerHTML = told(t.answer, ws);
    paint(node);
    for (const c of node.querySelectorAll("code"))
      if (!c.closest("pre") && spot.test(c.textContent!)) c.classList.add("spot");
  };
  let zoom = $state<{ src: string; alt: string; caption: string }>();
  const enlarge = (figure: HTMLElement) =>
    (zoom = {
      src: "data:image/svg+xml;charset=utf-8," + encodeURIComponent(standalone(figure)),
      alt: figure.closest("article")?.querySelector("h3")?.textContent ?? "",
      caption: "",
    });
  function follow(e: MouseEvent) {
    const figure = (e.target as HTMLElement).closest<HTMLElement>("figure.drawing[role]");
    if (figure) return enlarge(figure);
    const c = (e.target as HTMLElement).closest("code.spot");
    const m = c && spot.exec(c.textContent!);
    if (!m) return;
    const file = ide.files().find((f) => f.path === m[1] || f.path.endsWith("/" + m[1]));
    if (file) void ide.open(file.path, { line: Number(m[2]), focus: true });
    else toast(`${m[1]} is not in this workspace.`);
  }
  // A new question goes to the top, and its answer grows below it: it is read from its beginning.
  let last = "";
  let held = true;
  const top = () => ((log?.querySelector("article:last-of-type") as HTMLElement | null)?.offsetTop ?? 14) - 14;
  $effect(() => {
    const t = asking.turns.at(-1);
    if (!t || t.id === last) return;
    const moving = !!last;
    last = t.id;
    held = true;
    void tick().then(() => log?.scrollTo({ top: top(), behavior: moving ? "smooth" : "instant" }));
  });
  /** It stays there when the drawer changes its shape, unless someone has scrolled elsewhere. */
  const shape = (node: HTMLElement) => {
    const see = new ResizeObserver(() => held && node.scrollTo({ top: top(), behavior: "instant" }));
    see.observe(node);
    return () => see.disconnect();
  };
  function key(e: KeyboardEvent) {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      void asking.send();
    } else if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation();
      if (asking.busy) asking.stop();
      else asking.hide();
    } else if (e.key === "ArrowUp" && !asking.draft) {
      const last = asking.turns.findLast((t) => t.question);
      if (last) {
        e.preventDefault();
        asking.draft = last.question;
      }
    }
  }
  const grow = (t: HTMLTextAreaElement) => {
    void asking.draft;
    t.style.height = "0";
    t.style.height = Math.min(160, t.scrollHeight) + "px";
  };
  const swap = (id: string) =>
    (asking.away = asking.away.includes(id) ? asking.away.filter((x) => x !== id) : [...asking.away, id]);
  async function note(t: Turn, at?: HTMLElement) {
    let answer = t.answer;
    const figure = at?.closest("article")?.querySelector<HTMLElement>("figure.drawing");
    // A picture is a file beside the notes, so that they stay text.
    if (figure) {
      const path = `pictures/drawing-${t.id.slice(0, 8)}.svg`;
      await api.put(`/workspaces/${desk.ws!.id}/file/${path}`, { text: standalone(figure) });
      const p = picture(answer)!;
      answer = `${p.before}\n\n![${t.question.trim().replace(/[[\]]/g, "")}](${path})\n\n${p.after.trim()}`.trim();
    }
    emit("capture", { kind: "output", title: "Answer", markdown: `**${t.question.trim()}**\n\n${linked(answer)}` });
  }
  async function copy(t: Turn) {
    await navigator.clipboard.writeText(t.answer);
    toast("Copied");
  }
</script>

{#if zoom}<Zoom {...zoom} dark onclose={() => (zoom = undefined)} />{/if}
<section class="ask" aria-label="Ask" style:--read="{prefs.readSize - 1}px">
  <header>
    <h2>Ask</h2>
    <span class="push"></span>
    {#if asking.using && (asking.using !== "own" || others.length)}<Menu align="end" width={200} items={ways}>
        {#snippet button({ toggle, open })}<Button
            look="quiet"
            size="s"
            about="How thoroughly it is answered, and by whom"
            pressed={open}
            onclick={toggle}
          >
            {asking.using === "own" ? asking.name("own") : HOW.find((h) => h.value === asking.how)!.label}<ChevronDown
              size={12}
              strokeWidth={1.75}
            />
          </Button>{/snippet}
      </Menu>{/if}{#if asking.turns.some((t) => t.thread === asking.thread)}<Button
        look="quiet"
        size="s"
        icon={RotateCw}
        label="Start anew: what was said before is not taken along"
        onclick={() => asking.fresh()}
      />{/if}<Button
      look="quiet"
      size="s"
      icon={side ? PanelBottom : PanelRight}
      label={side ? "Move below what you read" : "Move beside what you read"}
      onclick={() => {
        setPref("drawerSide", side ? "bottom" : "right");
        asking.field?.focus();
      }}
    /><Button look="quiet" size="s" icon={X} label="Close" keys="Esc" onclick={() => asking.hide()} />
  </header>
  <!-- svelte-ignore a11y_no_static_element_interactions, a11y_click_events_have_key_events -->
  <div class="log" bind:this={log} onclick={follow} onwheel={() => (held = false)} {@attach shape}>
    {#each asking.turns as t (t.id)}
      <article class={{ old: t.thread !== asking.thread }}>
        <h3>{t.question}</h3>
        {#if t.saw.length}<p class="saw cut" {@attach tip(t.saw.join(", "))}>{t.saw.join(", ")}</p>{/if}
        {#if t.answer}<div class="prose" {@attach draw(t)}></div>{/if}
        {#if t.live && !t.answer}<p class="wait" role="status">
            {t.thinking ? "Thinking" : DRAW.test(t.question) ? "Drawing" : "Reading"}
          </p>{/if}
        {#if t.error}<p class="bad">{t.error}</p>
          <div class="more">
            <Button size="s" onclick={() => asking.again(t)}>Ask again</Button>
            {#if !t.lost && others.length === 1}<Button size="s" onclick={() => asking.again(t, others[0].value)}>
                Ask {others[0].label}
              </Button>
            {:else if !t.lost && others.length}<Menu
                items={() =>
                  others.map((p) => ({
                    label: p.label,
                    note: asking.spent[p.value],
                    run: () => asking.again(t, p.value),
                  }))}
              >
                {#snippet button({ toggle, open })}<Button size="s" pressed={open} onclick={toggle}>
                    Ask another<ChevronDown size={12} strokeWidth={1.75} />
                  </Button>{/snippet}
              </Menu>{/if}
          </div>{/if}
        {#if t.answer && !t.live}<div class="acts">
            {#if !/<svg[\s>]/.test(t.answer) && asking.using !== "own"}<Button
                look="quiet"
                size="s"
                icon={Shapes}
                label="Draw it"
                onclick={() => asking.send("Draw it")}
              />{/if}<Button
              look="quiet"
              size="s"
              icon={NotebookPen}
              label="Add to notes"
              onclick={(e) => void note(t, e.currentTarget as HTMLElement).catch(fail)}
            /><Button look="quiet" size="s" icon={Copy} label="Copy" onclick={() => copy(t)} /><Button
              look="quiet"
              size="s"
              icon={Trash2}
              label="Forget this"
              onclick={() => asking.forget(t)}
            />
          </div>{/if}
      </article>
    {:else}{#if asking.ready}<Blank>
          Ask about what you read, your code, or a test that fails. For exercises you get hints, and the solution only
          when you ask for it.
        </Blank>{/if}{/each}
  </div>
  <form
    onsubmit={(e) => {
      e.preventDefault();
      void asking.send();
    }}
  >
    <div class="sees" role="group" aria-label="It sees">
      {#if asking.passage}<button
          type="button"
          class="on passage"
          onclick={() => (asking.passage = null)}
          {@attach tip(asking.passage.text.slice(0, 300))}
        >
          <span class="cut">“{asking.passage.text.slice(0, 60)}”</span><X size={11} />
        </button>{/if}
      {#each asking.sees as { s, title } (s.id)}{const on = $derived(!asking.away.includes(s.id))}<button
          type="button"
          class={{ on }}
          aria-pressed={on}
          onclick={() => swap(s.id)}
          {@attach tip(
            on ? "Goes along with your question. Press to leave it out." : "Is left out. Press to take it along.",
          )}
        >
          <span class="cut">{title}</span>
        </button>{/each}
    </div>
    <div class="box">
      <textarea
        bind:this={asking.field}
        bind:value={asking.draft}
        rows="1"
        placeholder={asking.turns.some((t) => t.thread === asking.thread)
          ? "Ask something more"
          : "What do you want to know?"}
        aria-label="Your question"
        onkeydown={key}
        {@attach grow}></textarea>
      {#if asking.busy}<Button
          look="quiet"
          size="s"
          icon={Square}
          label="Stop"
          keys="Esc"
          onclick={() => asking.stop()}
        />
      {:else}<Button
          look="path"
          size="s"
          icon={ArrowUp}
          type="submit"
          label="Ask"
          keys="Enter"
          disabled={!asking.draft.trim()}
        />{/if}
    </div>
    {#if offers.length}<div class={["offers fades", { off: asking.draft || asking.busy }]}>
        {#each offers as o (o)}<button type="button" onclick={() => asking.send(o)}>{o}</button>{/each}
      </div>{/if}
    {#if !asking.using}<p class="nobody">
        Nobody is chosen to answer. <button type="button" onclick={() => run("settings.open", "ask")}>Choose</button>
      </p>{/if}
  </form>
</section>

<style>
  .ask {
    display: flex;
    flex-direction: column;
    height: 100%;
    min-width: 0;
    background: var(--surface);
    container-type: inline-size;
  }
  header {
    display: flex;
    align-items: center;
    gap: 2px;
    flex: none;
    height: var(--h-tabs);
    padding: 0 5px 0 4px;
    border-bottom: 1px solid var(--line);
    background: var(--bg);
  }
  h2 {
    position: relative;
    display: flex;
    align-items: center;
    align-self: stretch;
    padding: 0 9px;
    font: 450 12.5px/1 var(--sans);
    letter-spacing: 0;
  }
  h2::after {
    content: "";
    position: absolute;
    left: 9px;
    right: 9px;
    bottom: -1px;
    height: 2px;
    border-radius: 2px 2px 0 0;
    background: var(--path);
  }
  .push {
    flex: 1;
  }
  .log {
    position: relative;
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    overscroll-behavior: contain;
    scrollbar-gutter: stable both-edges; /* its text stands over the box, whether it scrolls or not */
    padding: 14px 14px 0;
  }
  article {
    position: relative;
    max-width: 68ch;
    margin: 0 auto 26px;
  }
  /* Room below the newest answer, so that its question can stand at the top. */
  article:last-of-type {
    min-height: calc(100% - 14px);
    margin-bottom: 0;
    padding-bottom: 12px;
  }
  article.old:not(:hover, :focus-within) {
    --ink: var(--ink-4);
    --ink-2: var(--ink-4);
    --ink-3: var(--ink-4);
  }
  h3 {
    color: var(--ink);
    font: 600 var(--read) / 1.5 var(--sans);
    letter-spacing: -0.01em;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .saw {
    margin-top: 2px;
    color: var(--ink-4);
    font: var(--t-ui);
    font-size: 11.5px;
  }
  .prose {
    margin-top: 9px;
    font-size: var(--read);
  }
  .prose :global(figure.drawing) {
    margin: 0.4em 0 0.9em;
  }
  .prose :global(figure.drawing[role]) {
    cursor: zoom-in;
  }
  .prose :global(figure.drawing svg) {
    display: block;
    width: 100%;
    max-height: 70vh;
  }
  .prose :global(code.spot) {
    color: var(--path);
    cursor: pointer;
  }
  .prose :global(code.spot:hover) {
    text-decoration: underline;
    text-underline-offset: 3px;
  }
  .wait {
    margin-top: 9px;
    color: var(--ink-4);
    font: var(--t-ui);
    animation: breathe 1.4s var(--ease) infinite alternate;
  }
  @keyframes breathe {
    from {
      opacity: 0.45;
    }
  }
  .bad {
    margin: 9px 0 8px;
    color: var(--bad);
    font: var(--t-ui);
    line-height: 1.5;
  }
  .more {
    display: flex;
    gap: 6px;
  }
  .acts {
    display: flex;
    gap: 1px;
    margin: 5px 0 0 -6px;
    opacity: 0;
    transition: opacity var(--fast);
  }
  article:hover .acts,
  article:focus-within .acts,
  article:last-child .acts {
    opacity: 1;
  }

  form {
    flex: none;
    width: 100%;
    max-width: calc(68ch + 48px);
    margin: 0 auto;
    padding: 9px 24px 14px;
  }
  .sees {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
    margin-bottom: 7px;
  }
  .sees button {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    max-width: min(260px, 100%);
    height: 21px;
    padding: 0 7px;
    border: 1px solid var(--line-2);
    border-radius: 5px;
    color: var(--ink-4);
    font: 450 11.5px/1 var(--sans);
    text-decoration: line-through;
    text-decoration-color: var(--line-3);
  }
  .sees .on {
    background: var(--raised);
    color: var(--ink-3);
    text-decoration: none;
  }
  .sees button:hover {
    border-color: var(--line-3);
    color: var(--ink);
  }
  .sees .passage {
    border-color: var(--path-mid);
    color: var(--ink-2);
  }
  .box {
    display: flex;
    align-items: flex-end;
    gap: 4px;
    padding: 4px 5px 4px 12px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-3);
    background: var(--bg);
  }
  .box:focus-within {
    border-color: var(--path-line);
  }
  textarea {
    flex: 1;
    min-width: 0;
    min-height: 26px;
    padding: 4px 0;
    border: 0;
    background: none;
    color: var(--ink);
    font: 400 13.5px/18px var(--sans);
    resize: none;
    outline: none;
    scrollbar-width: none;
  }
  /* One line, whatever is offered: the box above it stays where it is when you turn to another page. */
  .offers {
    display: flex;
    gap: 14px;
    margin: 8px 0 0 12px;
    white-space: nowrap;
  }
  .offers.off {
    visibility: hidden;
  }
  .offers button {
    color: var(--ink-3);
    font: var(--t-ui);
    font-size: 12.5px;
    line-height: 20px;
  }
  .offers button:hover {
    color: var(--ink);
  }
  .nobody {
    margin-top: 8px;
    color: var(--ink-4);
    font: var(--t-ui);
  }
  .nobody button {
    color: var(--ink);
    text-decoration: underline;
    text-underline-offset: 3px;
  }
  @container (width < 420px) {
    .log {
      padding: 14px 2px 0;
    }
    form {
      padding: 8px 12px 12px;
    }
  }
</style>

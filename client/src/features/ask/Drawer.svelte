<script lang="ts">
  // Questions about what is in front of you, and their answers. Under the question stands what went along with it.
  import { onMount, tick, untrack } from "svelte";
  import {
    ArrowUp,
    Copy,
    Hand,
    NotebookPen,
    PanelBottom,
    PanelRight,
    RotateCw,
    Square,
    Trash2,
    X,
  } from "@lucide/svelte";
  import { run } from "../../core/commands.svelte";
  import { desk } from "../../core/desk.svelte";
  import { emit } from "../../core/events.svelte";
  import { prefs, setPref } from "../../core/prefs.svelte";
  import { toast } from "../../core/toast.svelte";
  import { ide } from "../../ide/ide.svelte";
  import Button from "../../ui/Button.svelte";
  import { tip } from "../../ui/tip";
  import { onColor, paint } from "../notes/color";
  import { html } from "../notes/markdown";
  import { onMath } from "../notes/math";
  import "../notes/prose.css";
  import { asking, type Turn } from "./ask.svelte";

  let log: HTMLElement;
  let version = $state(0);
  const side = $derived(prefs.drawerSide === "right");
  const offers = $derived.by(() => {
    const own = asking.passage ? ["Explain this", "Give me an example", "Why is it so?"] : [];
    const seen = asking.sees
      .filter(({ s }) => !asking.away.includes(s.id))
      // What went wrong comes first, then what is being read, then the code.
      .sort((a, b) => rank(a.s.kind) - rank(b.s.kind))
      .flatMap(({ s }) => s.offers?.() ?? []);
    return [...new Set([...own, ...seen])].slice(0, 4);
  });
  const rank = (kind: string) => ["tests", "state", "output", "page", "moment", "code"].indexOf(kind);

  onMount(() => {
    void asking.load();
    asking.enter();
    const again = () => version++;
    const off = [onColor(again), onMath(again)];
    return () => off.forEach((f) => f());
  });
  /** `list.c:25` in an answer leads there. */
  const spot = /^([\w./-]+\.\w+):(\d+)$/;
  const draw = (t: Turn) => (node: HTMLElement) => {
    void version;
    node.innerHTML = html(
      t.answer,
      untrack(() => desk.ws?.id ?? ""),
    );
    paint(node);
    for (const c of node.querySelectorAll("code"))
      if (!c.closest("pre") && spot.test(c.textContent!)) c.classList.add("spot");
  };
  function follow(e: MouseEvent) {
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
  const note = (t: Turn) =>
    emit("capture", { kind: "output", title: "Answer", markdown: `**${t.question.trim()}**\n\n${t.answer}` });
  async function copy(t: Turn) {
    await navigator.clipboard.writeText(t.answer);
    toast("Copied");
  }
</script>

<section class="ask" aria-label="Ask" style:--read="{prefs.readSize - 1}px">
  <header>
    <h2>Ask</h2>
    <span class="push"></span>
    {#if asking.turns.some((t) => t.thread === asking.thread)}<Button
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
        {#if t.live && !t.answer}<p class="wait" role="status">{t.thinking ? "Thinking" : "Reading"}</p>{/if}
        {#if t.error}<p class="bad">{t.error}</p>
          <Button size="s" onclick={() => asking.again(t)}>Ask again</Button>{/if}
        {#if t.answer && !t.live}<div class="acts">
            <Button look="quiet" size="s" icon={NotebookPen} label="Add to notes" onclick={() => note(t)} /><Button
              look="quiet"
              size="s"
              icon={Copy}
              label="Copy"
              onclick={() => copy(t)}
            /><Button look="quiet" size="s" icon={Trash2} label="Forget this" onclick={() => asking.forget(t)} />
          </div>{/if}
      </article>
    {:else}
      <div class="empty">
        <Hand size={20} strokeWidth={1.5} />
        <p>
          Ask about what you read, your code, or a test that fails. For exercises you get hints, and the solution only
          when you ask for it.
        </p>
      </div>
    {/each}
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
        placeholder={asking.turns.some((t) => t.thread === asking.thread) ? "Ask on" : "What do you want to know?"}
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
    {#if offers.length}<div class={["offers", { off: asking.draft || asking.busy }]}>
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
    padding: 14px 24px 0;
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
  article.old {
    opacity: 0.62;
  }
  article.old:hover,
  article.old:focus-within {
    opacity: 1;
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
  .empty {
    display: grid;
    justify-items: center;
    align-content: center;
    gap: 10px;
    height: 100%;
    color: var(--ink-4);
    text-align: center;
  }
  .empty p {
    max-width: 340px;
    font: var(--t-ui);
    line-height: 1.55;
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
    border-color: var(--path-mid);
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
  textarea::placeholder {
    color: var(--ink-4);
  }
  .offers {
    display: flex;
    flex-wrap: wrap;
    gap: 2px 14px;
    margin-top: 8px;
    padding-left: 12px;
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
      padding: 14px 14px 0;
    }
    form {
      padding: 8px 12px 12px;
    }
  }
</style>

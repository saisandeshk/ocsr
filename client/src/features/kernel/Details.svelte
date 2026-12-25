<script lang="ts">
  // One call from near: what it was given and what came back, where it came from, what it waited for, and what the process had open
  // when it had returned.
  import { BookOpen, X } from "@lucide/svelte";
  import { sort } from "../../../../shared/kernel";
  import type { DocsPage } from "../../../../shared/lsp";
  import { api } from "../../core/api";
  import { openLink } from "../../core/desk.svelte";
  import { fail, toast } from "../../core/toast.svelte";
  import Button from "../../ui/Button.svelte";
  import { tip } from "../../ui/tip";
  import { code, took } from "../run/words";
  import { watcher } from "./kernel.svelte";
  import { answer, failed, given, held, hint, tell, who } from "./say";
  import Words from "./Words.svelte";
  const c = $derived(watcher.call!);
  const story = $derived.by(() => {
    void watcher.version;
    return { w: watcher.story };
  });
  const happens = $derived(c.name === "signal" || c.name === "end");
  const args = $derived(happens ? [] : given(c));
  const help = $derived(hint(c, story.w));
  const from = $derived(story.w.call(c.from));
  const proc = $derived(story.w.procs.get(c.pid));
  const spots = $derived(story.w.places[c.place ?? -1] ?? []);
  const table = $derived([...story.w.table(c.pid, c.id, c.name !== "end")].sort(([a], [b]) => a - b));
  const changed = $derived(new Set(c.fds?.map(([n]) => n)));
  const shut = $derived(c.name === "end" ? [] : (c.fds ?? []).filter(([, o]) => !o).map(([n]) => n));
  let asking = $state(false);
  async function manual() {
    asking = true;
    try {
      const page = await api.get<DocsPage | null>("/kernel/manual/" + c.name);
      if (page) await openLink(page.url, page.title);
      else toast(`No manual page for ${c.name} was found.`);
    } catch (e) {
      fail(e);
    } finally {
      asking = false;
    }
  }
</script>

<aside aria-label="The chosen call">
  <header>
    <p class={{ bad: failed(c) }}><Words parts={tell(c, story.w)} /></p>
    <Button look="quiet" size="s" icon={X} label="Close" keys="Esc" onclick={() => watcher.choose(null)} />
  </header>
  {#if help}<p class="help">
      {#each code(help) as [t, isCode], i (i)}{#if isCode}<code>{t}</code>{:else}{t}{/if}{/each}
    </p>{/if}
  {#if !happens}<section class="call">
      <h3>
        <code>{c.name}</code>{#if c.times}<span class="faint">
            the first of {c.times.toLocaleString("en")}
          </span>{/if}<Button
          look="quiet"
          size="s"
          icon={BookOpen}
          busy={asking}
          onclick={manual}
          about="Opens the manual page of this call beside the code"
        >
          Manual
        </Button>
      </h3>
      <dl>
        {#each args as [name, value], i (i)}<dt>{name}</dt>
          <dd>{value}</dd>{/each}
        <dt>{c.took === undefined ? "" : "gave back"}</dt>
        <dd class={{ bad: failed(c), faint: c.took === undefined }}>
          {c.took === undefined ? "nothing yet" : answer(c)}
        </dd>
      </dl>
    </section>{/if}
  <dl class="facts">
    {#if spots.length}<dt>Line</dt>
      <dd>
        {#each spots.slice(0, 6) as s, i (i)}<button onclick={() => watcher.go(s, true)}>
            <code>{s[2]}</code> <u>{s[0].split("/").pop()}:{s[1]}</u>
          </button>{/each}{#if spots.length > 6}<span class="faint">and {spots.length - 6} more around it</span>{/if}
      </dd>{/if}
    <dt>By</dt>
    <dd>
      <Words parts={who(c.pid, story.w, c.id)} />{#if proc?.parent !== undefined}<span class="faint">
          , started by <Words parts={who(proc.parent, story.w, proc.by)} />
        </span>{/if}
    </dd>
    <dt>When</dt>
    <dd>
      {took(c.at)} after the start{#if c.took !== undefined && c.took >= 0.1}, for {took(c.took)}{/if}
    </dd>
    {#if from}<dt>Because</dt>
      <dd>
        <button onclick={() => watcher.choose(from.id, true)}>
          <Words parts={who(from.pid, story.w, from.id)} />: <Words parts={tell(from, story.w)} />
        </button>
      </dd>{/if}
  </dl>
  <section>
    <h3>{c.name === "end" ? "Open at the end" : "Open after this"}</h3>
    <ul class="table">
      {#each table as [n, o] (n)}{const by = $derived(story.w.call(o.by))}
        <li class={{ new: changed.has(n) }}>
          <b>{n}</b><span class="cut">
            <Words parts={held(o, story.w)} />{#if o.end && sort(o.name) !== "pipe" && n < 3}<span class="faint">
                {["", ", output", ", errors"][n]}
              </span>{/if}
          </span>{#if by && by.id !== c.id}{const at = $derived(watcher.spot(by))}<button
              onclick={() => watcher.choose(by.id, true)}
              {@attach tip("Goes to the call that opened it")}
            >
              {at ? `line ${at[1]}` : "opened here"}
            </button>{/if}
        </li>{/each}{#each shut as n (n)}<li class="shut"><b>{n}</b><span>closed</span></li>{/each}
    </ul>
  </section>
</aside>

<style>
  aside {
    height: 100%;
    overflow: auto;
    background: var(--surface);
    font-size: 13px;
  }
  header {
    display: flex;
    align-items: flex-start;
    gap: 8px;
    padding: 9px 6px 8px 14px;
  }
  header p {
    flex: 1;
    min-width: 0;
    margin-top: 3px;
    color: var(--ink);
    line-height: 1.5;
    overflow-wrap: anywhere;
  }
  header p :global(code),
  header p :global(q) {
    white-space: pre-wrap;
    line-height: 1.5;
  }
  .bad,
  .bad :global(code) {
    color: var(--bad);
  }
  .help {
    padding: 0 14px 10px;
    color: var(--ink-3);
    line-height: 1.5;
  }
  .help code {
    font: 500 0.92em/1 var(--mono);
    color: var(--ink-2);
  }
  section,
  .facts {
    padding: 8px 14px 10px;
    border-top: 1px solid var(--line);
  }
  h3 {
    display: flex;
    align-items: center;
    gap: 9px;
    color: var(--ink-3);
    font: var(--t-control);
  }
  .call h3 {
    margin: -3px -8px 3px 0;
  }
  h3 code {
    color: var(--ink);
    font: 600 13px/1 var(--mono);
  }
  .call h3 :global(.b) {
    margin-left: auto;
  }
  dl {
    display: grid;
    grid-template-columns: minmax(52px, auto) minmax(0, 1fr);
    column-gap: 14px;
    line-height: 21px;
  }
  .call dl {
    font: 400 12px/20px var(--mono);
  }
  dt {
    color: var(--ink-4);
  }
  dd {
    color: var(--ink-2);
    overflow-wrap: anywhere;
  }
  .facts button {
    display: block;
    max-width: 100%;
    margin-left: -5px;
    padding: 0 5px;
    border-radius: var(--r-1);
    font: inherit;
    text-align: left;
    overflow-wrap: anywhere;
  }
  .facts button:hover,
  .table button:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .facts code {
    font: 400 0.92em/1 var(--mono);
    color: var(--s-function);
  }
  u {
    color: var(--ink-3);
    font: 400 0.92em/1 var(--mono);
    text-decoration-color: var(--line-3);
    text-underline-offset: 3px;
  }
  .table {
    margin-top: 5px;
  }
  li {
    display: grid;
    grid-template-columns: 24px minmax(0, 1fr) auto;
    align-items: baseline;
    line-height: 23px;
  }
  li b {
    color: var(--ink-4);
    font: 500 12px/1 var(--mono);
  }
  .new b,
  .new :global(code) {
    color: var(--path);
  }
  .shut {
    color: var(--ink-4);
  }
  .shut span {
    text-decoration: line-through;
  }
  li button {
    padding: 0 5px;
    border-radius: var(--r-1);
    color: var(--ink-4);
    font: 400 11.5px/20px var(--sans);
  }
</style>

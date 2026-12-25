<script lang="ts">
  // What `name?` asks for: what something is now, how it is called and what is written about it; its source for `name??`.
  // It stands below the editor, so that one reads it while writing on.
  import { numeric, type About } from "../../../../shared/know";
  import Blank from "../../ui/Blank.svelte";
  import { front } from "./front.svelte";
  import { code, onColors } from "./prose";
  import "../notes/prose.css";
  let { active }: { active: boolean } = $props();
  const book = $derived(front.book);
  const about = $derived(book?.about);
  const table = $derived(about?.table);
  // Colors come a moment after the words.
  let again = $state(0);
  $effect(() => onColors(() => again++));
  const colored = (text: string) => {
    again;
    return code(text, "python");
  };
  type Part = { text: string; deep: number; apart: boolean; head?: boolean; open?: boolean };
  /** A description in its paragraphs. Their lines were broken for a terminal; here they flow. Examples and tables stay as they are. */
  function parts(doc: string) {
    const out: Part[] = [];
    let apart = false;
    let code = Infinity;
    for (const line of doc.split("\n")) {
      const text = line.trim();
      const deep = line.search(/\S/);
      const last = out.at(-1);
      if (!text) {
        apart = true;
        continue;
      }
      if (last && !apart && !deep && !last.deep && /^([-=~])\1{2,}$/.test(text)) {
        last.head = true;
        continue;
      }
      if (last?.text.endsWith("::")) code = last.deep;
      else if (deep <= code) code = Infinity;
      const fixed = deep > code || /^(>>>|\.\.\. )|\S {3,}\S/.test(text);
      if (last?.open && !apart && deep === last.deep && !fixed && !/^([-*+|]|\d+[.)]) /.test(text))
        last.text += " " + text;
      else out.push({ text, deep, apart });
      Object.assign(out.at(-1)!, { open: !fixed && line.length >= 50 });
      apart = false;
    }
    return out;
  }
  /** ``code`` and `names` in it. */
  const words = (text: string) => text.split(/(``[^`]+``|(?<![\w`:])`[^`]+`)/);
  let page = $state<HTMLElement>();
  $effect(() => {
    if (about) page?.scrollTo(0, 0);
  });
  const where = $derived.by(() => {
    if (!about?.line) return "";
    if (about.path) return `${about.path.split("/").slice(-2).join("/")} ${about.line}`;
    return front.stage?.nameOf(about.cell) ?? "";
  });
  const goto = ({ cell, path, line }: About) => front.stage?.visit({ name: "", cell, path, line });
  async function ask(name: string) {
    const a = (await book!.ask({ want: "about", of: name, name, mine: [], made: {} }))?.about;
    if (a) book!.tellAbout(a);
  }
</script>

{#if !about}<Blank>
    Run a cell with a question mark behind a name, <code>np.dot?</code>, and what it is stands here.
  </Blank>
{:else}
  <div class="about prose" bind:this={page} inert={!active}>
    <header>
      <b>{about.name}</b>{#each about.what as w, i}<span class={{ kind: !i }}>{w}</span>{/each}
      {#if where}<button onclick={() => goto(about)}>{where}</button>{/if}
    </header>
    {#if about.sign}<pre><code>{@html colored(about.sign)}</code></pre>{/if}
    {#if about.value}<pre><code>{@html colored(about.value)}</code></pre>{/if}
    {#if table?.columns.length}
      <div class="scroll">
        <table>
          <thead>
            <tr>
              {#if table.index}<th></th>{/if}
              {#each table.columns as c, i}<th class={{ n: numeric(table.types[i]) }}>
                  {c}<small>{table.types[i]}</small>
                </th>{/each}
            </tr>
          </thead>
          <tbody>
            {#each table.rows as r, y}<tr>
                {#if table.index}<td class="n i">{table.index[y]}</td>{/if}
                {#each r as x, i}<td class={{ n: numeric(table.types[i]) }}>{x}</td>{/each}
              </tr>{/each}
          </tbody>
        </table>
      </div>{/if}
    {#if about.rows}
      <dl>
        {#each about.rows as [n, v]}<dt class="cut">{n}</dt>
          <dd class="cut">{v}</dd>{/each}
      </dl>
      {#if about.more}<p class="more">{about.more.toLocaleString("en")} more</p>{/if}{/if}
    {#if about.doc}<div class="doc">
        {#each parts(about.doc) as { text, deep, apart, head }}{#if head}<h4>{text}</h4>{:else}<p
              class={{ apart }}
              style:padding-left="{deep}ch"
            >
              {#each words(text) as w, i}{#if i % 2}<i>{w.replace(/`/g, "")}</i>{:else}{w}{/if}{/each}
            </p>{/if}{/each}
      </div>
    {:else if about.sign}<p class="more">Nothing is written about it.</p>{/if}
    {#if about.names}<ul>
        {#each about.names as n}<li><button onclick={() => ask(n)}>{n}</button></li>{/each}
      </ul>{/if}
    {#if about.source}<h4>Source</h4>
      <pre><code>{@html colored(about.source)}</code></pre>{/if}
  </div>
{/if}

<style>
  .about {
    height: 100%;
    max-width: none;
    padding: 10px 14px 24px;
    overflow: auto;
    font: var(--t-ui);
  }
  header {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 2px 14px;
    margin-bottom: 10px;
    color: var(--ink-3);
  }
  b {
    font: 550 13px/1.45 var(--mono);
    color: var(--ink);
  }
  .kind {
    color: var(--ink-2);
  }
  header button {
    margin-left: auto;
    color: var(--ink-3);
    font: var(--t-label);
  }
  button:hover {
    color: var(--ink);
    text-decoration: underline;
    text-underline-offset: 3px;
  }
  pre {
    margin: 0 0 12px;
    padding: 8px 12px;
    border-radius: var(--r-2);
    background: var(--surface);
    font: 400 12.5px/1.6 var(--mono);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  pre code {
    font: inherit;
  }
  .doc {
    max-width: 92ch;
    font: 400 12.5px/1.6 var(--mono);
    color: var(--ink-2);
    overflow-wrap: break-word;
  }
  .doc p {
    margin: 0;
    white-space: pre-wrap;
  }
  .doc p.apart {
    margin-top: 12px;
  }
  .doc h4 + p {
    margin-top: 0;
  }
  .doc i {
    font-style: normal;
    color: var(--ink);
  }
  h4 {
    margin: 18px 0 8px;
    font: var(--t-strong);
    color: var(--ink);
  }
  .more {
    margin: 4px 0 12px;
    color: var(--ink-3);
  }
  dl {
    display: grid;
    grid-template-columns: fit-content(40%) minmax(0, 1fr);
    gap: 3px 18px;
    margin: 0 0 12px;
    font: 400 12.5px/1.5 var(--mono);
  }
  dt {
    color: var(--ink-2);
  }
  dd {
    margin: 0;
    color: var(--ink-3);
  }
  .scroll {
    margin-bottom: 14px;
    overflow-x: auto;
  }
  table {
    font: 400 12.5px/1.5 var(--mono);
  }
  th,
  td,
  th + th,
  td + td {
    padding: 3px 14px 3px 0;
    color: var(--ink-2);
    white-space: nowrap;
  }
  th + th,
  td + td {
    padding-left: 14px;
  }
  th {
    color: var(--ink);
    font-weight: 550;
  }
  small {
    display: block;
    color: var(--ink-3);
    font: 400 11.5px/1.5 var(--mono);
  }
  .n {
    text-align: right;
  }
  .i {
    color: var(--ink-4);
  }
  ul {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
    gap: 2px 18px;
    margin: 0;
    padding: 0;
    list-style: none;
  }
  li {
    margin: 0;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  li button {
    font: 400 12.5px/1.7 var(--mono);
    color: var(--ink-2);
  }
</style>

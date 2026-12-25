<script lang="ts">
  // Where the cursor is: the folder, the file, and the function around it.
  import { run } from "../core/commands.svelte";
  import type { Doc } from "./docs.svelte";
  import { ide, type Group } from "./ide.svelte";
  import { around, symbols, type Sym } from "./symbols";
  let { group, doc }: { group: Group; doc: Doc } = $props();
  let list = $state.raw<Sym[]>([]);
  let line = $state(1);
  const parts = $derived(doc.path.split("/"));
  const chain = $derived(around(list, line));
  $effect(() => {
    const d = doc;
    const e = group.editor;
    list = [];
    let timer = 0;
    let live = true;
    const read = () => {
      if (!d.model.isDisposed())
        void symbols(d).then((l) => {
          if (live) list = l;
        });
    };
    const soon = (ms: number) => {
      clearTimeout(timer);
      timer = window.setTimeout(read, ms);
    };
    read();
    const c = d.model.onDidChangeContent(() => soon(500));
    const l = d.model.onDidChangeLanguage(() => soon(50));
    const late = setTimeout(read, 3000);
    const at = () => {
      const p = e?.getPosition();
      if (p) line = p.lineNumber;
    };
    const m = e?.onDidChangeCursorPosition(at);
    at();
    return () => {
      live = false;
      clearTimeout(timer);
      clearTimeout(late);
      c.dispose();
      l.dispose();
      m?.dispose();
    };
  });
</script>

<nav aria-label="Where you are">
  {#each parts as p, i}{#if i}<i>/</i>{/if}<button
      class={[{ name: i === parts.length - 1 }]}
      onclick={() => run("files.reveal", parts.slice(0, i + 1).join("/"))}
    >
      {p}
    </button>{/each}
  {#each chain as s (s.line + s.name)}<i>›</i><button
      class="sym cut"
      onclick={() => ide.reveal(s.line, s.column, undefined, undefined, group.editor)}
    >
      {s.name}
    </button>{:else}{#if list.length}<i>›</i><button
        aria-label="Go to a function or a type"
        onclick={() => run("go.symbol")}
      >
        …
      </button>{/if}{/each}
</nav>

<style>
  nav {
    display: flex;
    align-items: center;
    flex: none;
    height: var(--h-tool);
    padding: 0 12px 0 9px;
    border-bottom: 1px solid var(--line);
    overflow: hidden;
    font: 400 12.5px/1 var(--sans);
    color: var(--ink-4);
    white-space: nowrap;
  }
  button {
    flex: none;
    height: 24px;
    padding: 0 5px;
    border-radius: 4px;
    color: var(--ink-4);
  }
  button:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .name {
    color: var(--ink-3);
  }
  .sym {
    flex: 0 1 auto;
    padding-bottom: 2px; /* this font sits lower in its line */
    font: 400 12px/24px var(--mono);
    color: var(--ink-3);
  }
  i {
    font-style: normal;
    color: var(--line-3);
  }
</style>

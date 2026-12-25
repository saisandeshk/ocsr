<script lang="ts">
  // Which language server looks after this file and what it is doing. Silent when all is well.
  import { FileText, RotateCw } from "@lucide/svelte";
  import { hasCells } from "../../../../shared/cells";
  import { serversFor } from "../../../../shared/lsp";
  import { fail } from "../../core/toast.svelte";
  import { ide } from "../../ide/ide.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { tip } from "../../ui/tip";
  import { languages as all } from "./languages.svelte";
  import { called, python, says } from "./python.svelte";
  const names = $derived((serversFor[ide.lang] || []).filter((n) => all.servers[n]));
  const main = $derived(all.servers[names[0]]);
  const bad = $derived(names.find((n) => all.servers[n].phase === "failed"));
  const tool = $derived(Object.values(all.tools).find((t) => t.phase !== "failed"));
  const mb = (n: number) => Math.round(n / 1e6);
  const doing = $derived(
    main?.phase === "starting" ? (main.message === "Reconnecting" ? "reconnecting" : "starting") : main?.work || "",
  );
  // A program says here what runs it. A file with cells has its own place for that, beside its session.
  const doc = $derived(ide.lang === "python" ? (ide.tab?.doc ?? null) : null);
  let cells = $state(false);
  $effect(() => {
    if (!doc) return;
    const { model, path } = doc;
    let soon = 0;
    const look = () => {
      cells = hasCells(path, model.getValue());
      void python.look();
    };
    look();
    const typed = model.onDidChangeContent(() => {
      clearTimeout(soon);
      soon = window.setTimeout(look, 700);
    });
    return () => {
      clearTimeout(soon);
      typed.dispose();
    };
  });
  const runs = $derived(doc && !cells ? python.which : null);
  const items = (): Item[] => [
    ...(runs ? [...python.items(), "line" as const] : []),
    ...names.flatMap((n, i): Item[] => [
      ...(i ? ["line" as const] : []),
      { heading: [n, all.servers[n].version].filter(Boolean).join(" ") },
      { label: all.servers[n].phase === "failed" ? "Try again" : "Restart", icon: RotateCw, run: () => all.restart(n) },
      { label: "Show its log", icon: FileText, run: () => void all.log(n).catch(fail) },
    ]),
  ];
  const hint = $derived(
    bad ? all.servers[bad].message || "" : runs ? says(runs) : [names[0], main?.version].filter(Boolean).join(" "),
  );
  /** Which others there are is asked when the pointer comes near, so that the menu has them when it opens. */
  const near = () => (runs ? python.list().catch(() => {}) : undefined);
  const show = async (toggle: (e?: Event) => void, e: Event) => {
    const at = e.currentTarget;
    await near();
    toggle({ currentTarget: at } as any);
  };
</script>

{#if tool}
  <span class="s tool">
    {tool.phase === "installing" ? "Installing" : "Fetching"}
    {tool.what}{#if tool.phase === "downloading" && tool.total}<span class="bar">
        <i style:width={(100 * tool.loaded) / tool.total + "%"}></i>
      </span><span class="num">{mb(tool.loaded)} of {mb(tool.total)} MB</span>{/if}
  </span>
{/if}
{#if main && (!tool || main.phase === "ready")}
  <Menu {items} align="end" width={runs ? 300 : 210}>
    {#snippet button({ toggle })}
      <button class={["s", { bad }]} onpointerenter={near} onclick={(e) => show(toggle, e)} {@attach tip(hint)}>
        {#if doing}<i class="dot"></i>{/if}{bad
          ? `${bad} is not running`
          : runs
            ? called(runs)
            : names[0]}{#if doing && !bad}<span class="doing cut">
            {doing}
          </span>{/if}
      </button>
    {/snippet}
  </Menu>
{/if}

<style>
  .s {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    height: 100%;
    min-width: 0;
    padding: 0 8px;
    color: var(--ink-3);
    font: 400 11.5px/1 var(--sans);
    white-space: nowrap;
  }
  button.s:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .s.bad {
    color: var(--warn);
  }
  .doing {
    max-width: 26ch;
    color: var(--ink-4);
  }
  .dot {
    flex: none;
    width: 5px;
    height: 5px;
    border-radius: 50%;
    background: var(--path);
    animation: breathe 1.1s var(--ease) infinite alternate;
  }
  @keyframes breathe {
    from {
      opacity: 0.25;
    }
  }
  .bar {
    width: 56px;
    height: 2px;
    border-radius: 1px;
    background: var(--line-2);
    overflow: hidden;
  }
  .bar i {
    display: block;
    height: 100%;
    background: var(--path);
    transition: width var(--move) linear;
  }
</style>

<script lang="ts">
  // Which language server looks after this file and what it is doing. Silent when all is well.
  import { FileText, RotateCw } from "@lucide/svelte";
  import { serversFor } from "../../../../shared/lsp";
  import { fail } from "../../core/toast.svelte";
  import { ide } from "../../ide/ide.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { tip } from "../../ui/tip";
  import { languages as all } from "./languages.svelte";
  const names = $derived((serversFor[ide.lang] || []).filter((n) => all.servers[n]));
  const main = $derived(all.servers[names[0]]);
  const bad = $derived(names.find((n) => all.servers[n].phase === "failed"));
  const tool = $derived(Object.values(all.tools).find((t) => t.phase !== "failed"));
  const mb = (n: number) => Math.round(n / 1e6);
  const doing = $derived(
    main?.phase === "starting" ? (main.message === "Reconnecting" ? "reconnecting" : "starting") : main?.work || "",
  );
  const items = (): Item[] =>
    names.flatMap((n, i) => [
      ...(i ? ["line" as const] : []),
      { heading: [n, all.servers[n].version].filter(Boolean).join(" ") },
      { label: all.servers[n].phase === "failed" ? "Try again" : "Restart", icon: RotateCw, run: () => all.restart(n) },
      { label: "Show its log", icon: FileText, run: () => void all.log(n).catch(fail) },
    ]);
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
  <Menu {items} align="end" width={210}>
    {#snippet button({ toggle })}
      <button
        class={["s", { bad }]}
        onclick={toggle}
        {@attach tip(bad ? all.servers[bad].message || "" : [names[0], main.version].filter(Boolean).join(" "))}
      >
        {#if doing}<i class="dot"></i>{/if}{bad ? `${bad} is not running` : names[0]}{#if doing && !bad}<span
            class="doing cut"
          >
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

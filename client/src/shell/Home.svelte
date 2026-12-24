<script lang="ts">
  // The front door. (The full home, with the map and what to do next, is a feature of its own; this is the plain one.)
  import { Link } from "@lucide/svelte";
  import type { WorkspaceCard } from "../../../shared/types";
  import { api } from "../core/api";
  import { openLink } from "../core/desk.svelte";
  import { on } from "../core/events.svelte";
  import { go } from "../core/router.svelte";
  import { fail } from "../core/toast.svelte";
  import Button from "../ui/Button.svelte";
  let list = $state<WorkspaceCard[]>([]), text = $state(""); const load = () => api.get("/workspaces").then((l) => (list = l), fail); void load(); $effect(() => on("workspaces", load));
  async function start(e: Event) { e.preventDefault(); const t = text.trim(); if (!t) return; try { if (!(await openLink(t))) go("/w/" + (await api.post("/workspaces", { name: t })).id); } catch (x) { fail(x); } }
</script>
<main><form onsubmit={start}><Link size={18} /><!-- svelte-ignore a11y_autofocus --><input autofocus bind:value={text} placeholder="Paste a link, or name a new workspace" spellcheck="false" /><Button look="path" type="submit" disabled={!text.trim()}>Start</Button></form>
  <ul>{#each list as w (w.id)}<li data-path={w.path || "none"}><button onclick={() => go("/w/" + w.id)}><b>{w.name}</b><small>{w.sources.length ? w.sources.map((s) => s.title).join(" · ") : "No sources yet"}</small></button></li>{/each}</ul></main>
<style> main { height: 100%; overflow: auto; padding: 14vh 24px 40px; display: grid; align-content: start; justify-items: center; gap: 28px; } form { display: flex; align-items: center; gap: 12px; width: min(600px, 100%); height: 56px; padding: 0 11px 0 18px; border: 1px solid var(--line-2); border-radius: var(--r-4); background: var(--surface); color: var(--ink-3); } input { flex: 1; border: 0; background: none; outline: none; color: var(--ink); font: 400 16px var(--sans); } ul { display: grid; gap: 6px; width: min(600px, 100%); } button { font: inherit; } li button { display: grid; gap: 3px; width: 100%; padding: 12px 16px; border-left: 2px solid var(--path); background: var(--surface); } li button:hover { background: var(--hover); } b { color: var(--ink); font-weight: 550; } small { color: var(--ink-4); }</style>

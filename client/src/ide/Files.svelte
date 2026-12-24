<script lang="ts">
  // The files of the workspace. Click opens a preview, double-click keeps it. Drag to move, F2 renames, Delete deletes.
  import { ChevronRight, FilePlus, FolderPlus, Pencil, Trash2, Download, Copy } from "@lucide/svelte";
  import type { Entry } from "../../../shared/types";
  import { langOf, langSign } from "../../../shared/syntax";
  import { enc } from "../core/api";
  import { desk } from "../core/desk.svelte";
  import { fail, toast } from "../core/toast.svelte";
  import Button from "../ui/Button.svelte";
  import Menu, { type Item } from "../ui/Menu.svelte";
  import { ide } from "./ide.svelte";
  let shut = $state<Record<string, boolean>>({}), naming = $state<{ in: string; kind: "file" | "folder" | "rename"; path?: string } | null>(null), menu: Menu, about = $state<Entry | null>(null), over = $state("");
  const parent = (p: string) => p.split("/").slice(0, -1).join("/"), join = (a: string, b: string) => (a ? a + "/" + b : b), folder = () => (about ? (about.dir ? about.path : parent(about.path)) : "");
  async function name(value: string) { const n = naming, v = value.trim().replace(/^\/+|\/+$/g, ""); naming = null; if (!n || !v) return; try { if (n.kind === "rename") { const to = join(parent(n.path!), v); if (to !== n.path) await ide.act({ do: "move", path: n.path!, to }); } else if (n.kind === "folder") await ide.act({ do: "folder", path: join(n.in, v) }); else await ide.write({ [join(n.in, v)]: "" }); } catch (e) { fail(e); } }
  export const add = (kind: "file" | "folder", at = "") => { if (at) shut[at] = false; naming = { in: at, kind }; };
  const remove = async (e: Entry) => { if (!e.dir) { const text = await ide.text(e.path).catch(() => null); await ide.act({ do: "delete", path: e.path }); toast(`Deleted ${e.name}`, text === null ? {} : { action: { label: "Undo", run: () => void ide.write({ [e.path]: text }).catch(fail) } }); } else if (confirm(`Delete the folder ${e.name} and everything in it?`)) await ide.act({ do: "delete", path: e.path }); };
  const items = (): Item[] => { const e = about; return [{ label: "New file", icon: FilePlus, run: () => add("file", folder()) }, { label: "New folder", icon: FolderPlus, run: () => add("folder", folder()) }, ...(e ? (["line", { label: "Rename", icon: Pencil, keys: "F2", run: () => (naming = { in: "", kind: "rename", path: e.path }) }, { label: "Copy path", icon: Copy, run: () => void navigator.clipboard.writeText(e.path) }, ...(e.dir ? [] : [{ label: "Download", icon: Download, run: () => void open(`/api/workspaces/${desk.ws!.id}/file/${enc(e.path)}?raw=1&download=1`) }]), "line", { label: "Delete", icon: Trash2, keys: "Delete", danger: true, run: () => void remove(e).catch(fail) }] as Item[]) : [])]; };
  async function drop(e: DragEvent, to: string) {
    e.preventDefault(); over = ""; const from = e.dataTransfer!.getData("ocsr/path"); try { if (from) { const name = from.split("/").pop()!; if (parent(from) !== to && from !== to && !to.startsWith(from + "/")) await ide.act({ do: "move", path: from, to: join(to, name) }); return; }
      for (const f of e.dataTransfer!.files) { const r = await fetch(`/api/workspaces/${desk.ws!.id}/upload/${enc(join(to, f.name))}`, { method: "POST", body: f }); if (!r.ok) throw new Error(`${f.name} could not be copied.`); } await ide.refresh(); } catch (x) { fail(x); }
  }
  function key(e: KeyboardEvent, x: Entry) { const rows = [...document.querySelectorAll<HTMLElement>(".files .row")], i = rows.indexOf(e.currentTarget as HTMLElement); if (e.key === "ArrowDown") rows[i + 1]?.focus(); else if (e.key === "ArrowUp") rows[i - 1]?.focus(); else if (e.key === "ArrowRight" && x.dir) shut[x.path] = false; else if (e.key === "ArrowLeft") { if (x.dir && !shut[x.path]) shut[x.path] = true; else rows.find((r) => r.dataset.path === parent(x.path))?.focus(); } else if (e.key === "Enter") x.dir ? (shut[x.path] = !shut[x.path]) : void ide.open(x.path); else if (e.key === "F2") naming = { in: "", kind: "rename", path: x.path }; else if (e.key === "Delete") void remove(x).catch(fail); else return; e.preventDefault(); e.stopPropagation(); }
</script>
{#snippet field(value: string, depth: number)}<!-- svelte-ignore a11y_autofocus --><input autofocus spellcheck="false" style:margin-left={14 + depth * 14 + "px"} {value} aria-label="Name" onfocus={(e) => { const d = value.lastIndexOf("."); e.currentTarget.setSelectionRange(0, d > 0 ? d : value.length); }} onblur={(e) => naming && name(e.currentTarget.value)} onkeydown={(e) => { e.stopPropagation(); if (e.key === "Enter") name(e.currentTarget.value); else if (e.key === "Escape") naming = null; }} />{/snippet}
{#snippet level(list: Entry[], depth: number, at: string)}
  {#if naming && naming.kind !== "rename" && naming.in === at}{@render field("", depth)}{/if}
  {#each list as e (e.path)}
    {#if naming?.kind === "rename" && naming.path === e.path}{@render field(e.name, depth)}{:else}
      <button class={["row", { over: over === e.path }]} data-path={e.path} aria-current={ide.active === e.path ? "true" : undefined} aria-expanded={e.dir ? !shut[e.path] : undefined} style:padding-left={8 + depth * 14 + "px"} draggable="true" onclick={() => (e.dir ? (shut[e.path] = !shut[e.path]) : void ide.open(e.path, { preview: true, focus: false }))} ondblclick={() => !e.dir && void ide.open(e.path)} onkeydown={(k) => key(k, e)} oncontextmenu={(m) => { m.preventDefault(); m.stopPropagation(); about = e; menu.openAt(m.clientX, m.clientY); }}
        ondragstart={(d) => d.dataTransfer!.setData("ocsr/path", e.path)} ondragover={(d) => { if (e.dir) { d.preventDefault(); d.stopPropagation(); over = e.path; } }} ondragleave={() => (over = "")} ondrop={(d) => { if (e.dir) { d.stopPropagation(); void drop(d, e.path); } }}>
        {#if e.dir}<span class={["chev", { down: !shut[e.path] }]}><ChevronRight size={13} /></span>{:else}<span class="mark">{langSign[langOf(e.name)] || "·"}</span>{/if}<span class="cut">{e.name}</span></button>{/if}
    {#if e.dir && !shut[e.path]}{@render level(e.children || [], depth + 1, e.path)}{/if}
  {/each}
{/snippet}
<div class={["files", { over: over === "/" }]} role="tree" tabindex="-1" aria-label="Files" oncontextmenu={(e) => { e.preventDefault(); about = null; menu.openAt(e.clientX, e.clientY); }} ondragover={(e) => { e.preventDefault(); over ||= "/"; }} ondragleave={() => (over = "")} ondrop={(e) => drop(e, "")}>
  <header><span class="label">Files</span><Button look="quiet" size="s" icon={FilePlus} label="New file" onclick={() => add("file")} /><Button look="quiet" size="s" icon={FolderPlus} label="New folder" onclick={() => add("folder")} /></header>
  <div class="list">{@render level(ide.tree, 0, "")}{#if !ide.tree.length && !naming}<p class="faint">Nothing yet. Drop files here, or make one.</p>{/if}</div>
</div>
<Menu bind:this={menu} {items} width={200} />
<style>
  .files { display: flex; flex-direction: column; height: 100%; min-width: 0; outline: none; } header { display: flex; align-items: center; height: var(--h-tabs); padding: 0 5px 0 12px; border-bottom: 1px solid var(--line); flex: none; } .label { flex: 1; }
  .list { flex: 1; overflow: auto; padding: 5px 0 24px; } .row { display: flex; align-items: center; gap: 7px; width: 100%; height: 25px; padding-right: 10px; color: var(--ink-3); font: 400 13px/1 var(--sans); } .row:hover { background: var(--hover); color: var(--ink); } .row[aria-current] { background: var(--path-soft); color: var(--ink); } .row:focus-visible { outline-offset: -2px; }
  .chev { display: grid; place-items: center; width: 16px; transition: rotate var(--fast); } .down { rotate: 90deg; } .mark { width: 16px; text-align: center; font: 600 8.5px/1 var(--mono); color: var(--ink-4); letter-spacing: -.03em; } [aria-current] .mark { color: var(--path); } .over { box-shadow: inset 0 0 0 1px var(--path-mid); }
  input { width: calc(100% - 30px); height: 24px; padding: 0 6px; border: 1px solid var(--path); border-radius: 4px; background: var(--bg); color: var(--ink); outline: none; font: 13px var(--sans); } p { padding: 10px 14px; }
</style>

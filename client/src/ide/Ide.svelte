<script lang="ts">
  // The building side: files, editor, and the panel under it (or beside it, when there is room and you prefer that).
  import { PanelBottom, PanelLeft, PanelRight, Plus, X } from "@lucide/svelte";
  import { langName, langOf, langSign } from "../../../shared/syntax";
  import { command } from "../core/commands.svelte";
  import { desk } from "../core/desk.svelte";
  import { prefs, setPref } from "../core/prefs.svelte";
  import { panels, slots } from "../core/registry";
  import { fail } from "../core/toast.svelte";
  import Button from "../ui/Button.svelte";
  import Lazy from "../ui/Lazy.svelte";
  import Menu, { type Item } from "../ui/Menu.svelte";
  import Split from "../ui/Split.svelte";
  import Tabs from "../ui/Tabs.svelte";
  import { tip } from "../ui/tip";
  import Editor from "./Editor.svelte";
  import Files from "./Files.svelte";
  import { ide } from "./ide.svelte";
  import { starters } from "./starters";
  let menu: Menu, about = $state(""), seen = $state<Record<string, boolean>>({});
  const showing = $derived(!!desk.ws?.ide.files), list = $derived(panels.filter((p) => p.when?.() ?? true)), open = $derived(list.find((p) => p.id === ide.panel)), side = $derived(prefs.panelSide === "right"), names = $derived(ide.tabs.map((t) => t.path.split("/").pop()!));
  $effect(() => { if (open) seen[open.id] = true; });
  const files = (on: boolean) => desk.set({ ide: { ...desk.ws!.ide, files: on } });
  const create = async (lang: string) => { const s = starters[lang], have = new Set(ide.files().map((f) => f.path)); let name = s.name; for (let n = 2; have.has(name); n++) name = s.name.replace(/(\.[^.]+)?$/, `-${n}$1`); setPref("lang", lang); await ide.write({ [name]: s.text }).catch(fail); if (s.at) ide.reveal(...s.at); };
  const fresh: Item[] = Object.keys(starters).map((l) => ({ label: langName[l] || l, note: starters[l].name, run: () => void create(l) }));
  const tabMenu = (): Item[] => [{ label: "Close", keys: "Alt+W", run: () => void ide.close(about) }, { label: "Close others", run: () => ide.tabs.filter((t) => t.path !== about).forEach((t) => void ide.close(t.path)) }, "line", { label: "Copy path", run: () => void navigator.clipboard.writeText(about) }];
  command({ id: "ide.files", title: "Show or hide files", group: "Editor", keys: "Mod+B", when: () => !!desk.ws, run: () => files(!showing) }, { id: "ide.panel", title: "Show or hide the panel", group: "Editor", keys: "Mod+J", when: () => !!desk.ws, run: () => ide.toggle() }, { id: "ide.close", title: "Close file", group: "Editor", keys: "Alt+W", when: () => !!ide.active, run: () => ide.close(ide.active!) }, { id: "ide.save", title: "Save", group: "Editor", keys: "Mod+S", when: () => !!ide.active, run: () => ide.save() }, { id: "ide.side", title: "Move the panel below or beside the editor", group: "Editor", when: () => !!desk.ws, run: () => setPref("panelSide", side ? "bottom" : "right") });
</script>

{#snippet editor()}
  <div class="edit">
    {#if ide.tabs.length}
      <Tabs label="Open files" items={ide.tabs.map((t) => ({ id: t.path, t }))} active={ide.active} soft={(x) => x.t.preview} onpick={(p) => void ide.open(p, { focus: false })} onclose={(p) => void ide.close(p)} onmove={(p, to) => { const i = ide.tabs.findIndex((t) => t.path === p); ide.tabs.splice(to, 0, ...ide.tabs.splice(i, 1)); }} onmenu={(p, e) => { about = p; menu.openAt(e.clientX, e.clientY); }}>
        {#snippet start()}{@render toggle()}{/snippet}
        {#snippet tab({ t })}{const name = $derived(t.virtual?.title || t.path.split("/").pop()!)}<span class="mark">{langSign[langOf(name)] || "·"}</span><span class="cut" {@attach tip(t.virtual ? "" : t.path)}>{name}</span>{#if !t.virtual && names.filter((n) => n === name).length > 1}<small class="faint cut">{t.path.split("/").slice(-2, -1)[0] || "/"}</small>{/if}{#if t.dirty}<i class="dot" aria-label="Not saved yet"></i>{/if}{/snippet}
        {#snippet end()}<Menu items={fresh} align="end" width={210}>{#snippet button({ toggle })}<Button look="quiet" size="s" icon={Plus} label="New file" onclick={toggle} />{/snippet}</Menu>{#each slots.filter((s) => s.place === "run" && (s.when?.() ?? true)) as s (s.id)}<Lazy load={s.load} />{/each}{/snippet}
      </Tabs>
    {:else}<div class="bar">{@render toggle()}<span></span></div>{/if}
    <div class="text"><Split a={text} b={beside} show={ide.view ? "both" : "a"} at={desk.size("groups", 0.5)} min={160} label="Resize the two editors" onchange={(v) => desk.resize("groups", v)} /></div>
    {#if !ide.active}<div class="blank"><p>Start writing in</p><div>{#each Object.keys(starters).slice(0, 6) as l}<button class={[{ last: l === prefs.lang }]} onclick={() => create(l)}><span class="sign lang">{langSign[l]}</span>{langName[l]}</button>{/each}</div></div>{/if}
  </div>
{/snippet}
{#snippet text()}<div class="edit"><Editor /></div>{/snippet}{#snippet beside()}{#if ide.view}<div class="edit"><div class="bar"><span class="pick">{ide.view.title}</span><span class="tools"></span><Button look="quiet" size="s" icon={X} label="Close" onclick={() => void ide.close(ide.view!.id)} /></div><div class="text">{#key ide.view.id}<Lazy load={ide.view.load} props={ide.view.props} />{/key}</div></div>{/if}{/snippet}
{#snippet toggle()}<span class="lead"><Button look="quiet" size="s" icon={PanelLeft} label="Files" keys="Mod+B" pressed={showing} onclick={() => files(!showing)} /></span>{/snippet}
{#snippet panel()}
  <div class="panel"><div class="bar" role="tablist" aria-label="Panel">
      {#each list as p (p.id)}{const n = $derived(p.badge?.())}<button role="tab" class="pick" aria-selected={p.id === ide.panel} onclick={() => ide.show(p.id)}>{p.title}{#if n}<b>{n}</b>{/if}</button>{/each}
      <span class="tools">{#if open?.tools}{#key open.id}<Lazy load={open.tools} />{/key}{/if}</span><Button look="quiet" size="s" icon={side ? PanelBottom : PanelRight} label={side ? "Move below the editor" : "Move beside the editor"} onclick={() => setPref("panelSide", side ? "bottom" : "right")} /><Button look="quiet" size="s" icon={X} label="Hide" keys="Mod+J" onclick={() => ide.hide()} /></div>
    {#each list.filter((p) => seen[p.id]) as p (p.id)}<div class="body" hidden={p.id !== ide.panel} role="tabpanel"><Lazy load={p.load} props={{ active: p.id === ide.panel }} /></div>{/each}
  </div>
{/snippet}

<div class={["ide", { showing }]}>
  {#if showing}<aside><Files /></aside>{/if}
  <div class="main"><Split a={editor} b={panel} column={!side} show={open ? "both" : "a"} at={desk.size(side ? "panelx" : "panel", side ? 0.58 : 0.62)} start={side ? 0.58 : 0.62} min={side ? 260 : 120} minB={side ? 260 : 90} label="Resize the panel" onchange={(v) => { desk.resize(side ? "panelx" : "panel", v); }} /></div>
</div>
<Menu bind:this={menu} items={tabMenu} width={180} />
<style>
  .ide { display: grid; grid-template-columns: minmax(0, 1fr); height: 100%; min-width: 0; background: var(--bg); } .showing { grid-template-columns: minmax(150px, 210px) minmax(0, 1fr); } aside { min-width: 0; border-right: 1px solid var(--line); overflow: hidden; } .main { min-width: 0; min-height: 0; }
  .text { flex: 1; min-height: 0; } .edit { position: relative; display: flex; flex-direction: column; height: 100%; } .bar { display: flex; align-items: center; gap: 2px; height: var(--h-tabs); padding-right: 5px; border-bottom: 1px solid var(--line); flex: none; } .lead { padding-left: 5px; display: inline-flex; }
  .mark { font: 600 8.5px/1 var(--mono); color: var(--ink-4); letter-spacing: -.03em; } .edit :global([aria-selected="true"] .mark) { color: var(--path); } .dot { width: 6px; height: 6px; border-radius: 50%; background: var(--ink-3); flex: none; } small { font: 400 11px/1 var(--mono); }
  .blank { position: absolute; inset: var(--h-tabs) 0 0; display: grid; place-content: center; justify-items: center; gap: 14px; color: var(--ink-3); } .blank div { display: grid; grid-template-columns: repeat(3, 128px); gap: 8px; } .blank button { display: flex; align-items: center; gap: 10px; height: 40px; padding: 0 12px; border: 1px solid var(--line-2); border-radius: var(--r-3); color: var(--ink-2); font: 500 13px/1 var(--sans); transition: background var(--fast), border-color var(--fast); } .blank button:hover { background: var(--hover); color: var(--ink); border-color: var(--line-3); } .blank .last { border-color: var(--path-mid); } .blank .last .sign { background: var(--path); color: var(--on-path); }
  .panel { display: flex; flex-direction: column; height: 100%; min-height: 0; background: var(--bg); } .panel .bar { padding-left: 4px; } .pick { position: relative; display: flex; align-items: center; gap: 6px; height: 100%; padding: 0 9px; color: var(--ink-3); font: 450 12.5px/1 var(--sans); white-space: nowrap; } .pick:hover { color: var(--ink); } .pick[aria-selected="true"] { color: var(--ink); } .pick[aria-selected="true"]::after { content: ""; position: absolute; left: 9px; right: 9px; bottom: -1px; height: 2px; background: var(--path); border-radius: 2px 2px 0 0; } .pick b { min-width: 16px; padding: 2px 4px; border-radius: 8px; background: var(--press); font: 600 10px/1.2 var(--mono); text-align: center; } .tools { flex: 1; display: flex; justify-content: flex-end; min-width: 0; }
  .body { flex: 1; min-height: 0; overflow: hidden; }
</style>

<script lang="ts">
  // One box for everything: a pasted link opens, words search your whole library, and every command is here too.
  import { ArrowRight, Command as Cmd, Globe, Search } from "@lucide/svelte";
  import type { Component } from "svelte";
  import { command, commands, keysOf, run } from "../core/commands.svelte";
  import { desk, identify, openLink } from "../core/desk.svelte";
  import { finders, sourceViews, type Found } from "../core/registry";
  import { fail } from "../core/toast.svelte";
  import { pretty } from "../ui/tip";
  type Row = { title: string; note?: string; icon?: Component<any>; path?: string; keys?: string; run: () => unknown }; type Group = { id: string; heading: string; rows: Row[] };
  let open = $state(false), q = $state(""), only = $state<"" | "link" | "commands">(""), groups = $state.raw<Group[]>([]), at = $state(0), el: HTMLDialogElement, box = $state<HTMLInputElement>(), busy = $state(false);
  const flat = $derived(groups.flatMap((g) => g.rows)), start = (g: Group) => { let n = 0; for (const x of groups) { if (x === g) return n; n += x.rows.length; } return n; };
  function show(text = "", mode: typeof only = "") { only = mode; q = typeof text === "string" ? text : ""; open = true; el.showModal(); requestAnimationFrame(() => box?.select()); }
  const hide = () => el.close();
  const match = (title: string, words: string[]) => { const t = title.toLowerCase(); let s = 0; for (const w of words) { const i = t.indexOf(w); if (i < 0) return 0; s += i === 0 ? 6 : /\W/.test(t[i - 1]) ? 4 : 1; } return s / Math.sqrt(t.length); };
  $effect(() => {
    if (!open) return; const text = q.trim(), mode = only, stop = new AbortController(); at = 0;
    const wait = setTimeout(async () => {
      const words = text.replace(/^>/, "").toLowerCase().split(/\s+/).filter(Boolean), found: Group[] = [], cmds = Object.values(commands).filter((c) => (c.when?.() ?? true) && !["palette.open"].includes(c.id));
      const c = (words.length ? cmds.map((c) => [match(`${c.title} ${c.group || ""}`, words), c] as const).filter((x) => x[0]).sort((a, b) => b[0] - a[0]).map((x) => x[1]) : cmds.filter((c) => keysOf(c.id))).slice(0, mode === "commands" || text.startsWith(">") ? 60 : words.length ? 5 : 7);
      const commandRows: Group = { id: "commands", heading: "Commands", rows: c.map((c) => ({ title: c.title, note: c.group, icon: c.icon || Cmd, keys: keysOf(c.id).split(" ")[0], run: () => run(c.id) })) };
      if (mode === "commands" || text.startsWith(">")) { groups = [commandRows]; return; }
      const link = text ? await identify(text) : null; if (stop.signal.aborted) return;
      if (link) found.push({ id: "link", heading: "Open", rows: [{ title: link.title, note: `${sourceViews.get(link.kind)?.label || "Page"}${desk.ws ? "" : " · in a new workspace"}`, icon: sourceViews.get(link.kind)?.icon || Globe, run: () => openLink(text) }] });
      if (words.length && mode !== "link") { busy = true; const lists = await Promise.all(finders.map(async (f) => ({ id: f.id, heading: f.heading, rows: (await Promise.resolve(f.find(text, stop.signal)).catch(() => [] as Found[])) as Row[] }))); if (stop.signal.aborted) return; busy = false; found.push(...lists.filter((l) => l.rows.length)); }
      groups = [...found, ...(mode === "link" ? [] : commandRows.rows.length ? [commandRows] : [])];
    }, q ? 70 : 0);
    return () => { clearTimeout(wait); stop.abort(); busy = false; };
  });
  async function pick(r?: Row) { if (!r) return; hide(); try { await r.run(); } catch (e) { fail(e); } }
  function key(e: KeyboardEvent) { const n = flat.length; if (e.key === "ArrowDown" || (e.ctrlKey && e.key === "n")) at = (at + 1) % (n || 1); else if (e.key === "ArrowUp" || (e.ctrlKey && e.key === "p")) at = (at - 1 + n) % (n || 1); else if (e.key === "Enter") void pick(flat[at]); else return; e.preventDefault(); e.stopPropagation(); requestAnimationFrame(() => el.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: "nearest" })); }
  command({ id: "palette.open", title: "Search", keys: "Mod+K", run: (t) => show(t) }, { id: "palette.commands", title: "All commands", group: "Help", keys: "Mod+Shift+P F1", run: () => show("", "commands") }, { id: "link.open", title: "Open a link", group: "Sources", keys: "Mod+L", icon: Globe, run: () => show("", "link") });
</script>
<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
<dialog bind:this={el} class="sheet" aria-label="Search" onclose={() => (open = false)} onpointerdown={(e) => { if (e.target === el) hide(); }}>
  {#if open}<div class="in"><label><Search size={17} strokeWidth={1.75} /><input bind:this={box} bind:value={q} onkeydown={key} placeholder={only === "link" ? "Paste a link" : only === "commands" ? "Find a command" : "Search lessons, books and commands, or paste a link"} spellcheck="false" autocomplete="off" role="combobox" aria-expanded="true" aria-controls="found" aria-activedescendant={flat.length ? "f" + at : undefined} /></label>
    <div id="found" role="listbox">{#each groups as g (g.id)}{const s = $derived(start(g))}<p class="label">{g.heading}</p>{#each g.rows as r, i}<button id={"f" + (s + i)} role="option" aria-selected={s + i === at} tabindex="-1" data-path={r.path} onpointermove={() => (at = s + i)} onclick={() => pick(r)}><span class="ic">{#if r.icon}<r.icon size={15} strokeWidth={1.75} />{/if}</span><span class="cut">{r.title}</span>{#if r.note}<small class="cut">{r.note}</small>{/if}{#if r.keys}<kbd>{pretty(r.keys)}</kbd>{:else if s + i === at}<ArrowRight size={14} />{/if}</button>{/each}{:else}{#if q.trim() && !busy}<p class="none">{only === "link" ? "That does not look like an address." : "Nothing matches that."}</p>{/if}{/each}</div></div>{/if}
</dialog>
<style>
  dialog { width: min(640px, calc(100vw - 32px)); max-width: none; max-height: none; margin: 11vh auto auto; padding: 0; background: none; box-shadow: none; } .in { border-radius: var(--r-4); background: var(--raised); box-shadow: var(--shadow); overflow: hidden; }
  label { display: flex; align-items: center; gap: 12px; height: 52px; padding: 0 16px; color: var(--ink-4); } input { flex: 1; min-width: 0; height: 100%; border: 0; background: none; outline: none; color: var(--ink); font: 400 16px var(--sans); letter-spacing: -.01em; } input::placeholder { color: var(--ink-4); }
  #found { max-height: min(56vh, 480px); overflow: auto; padding: 0 6px 6px; } #found:not(:empty) { border-top: 1px solid var(--line-2); } .label { padding: 12px 10px 6px; }
  button { display: flex; align-items: center; gap: 11px; width: 100%; height: 34px; padding: 0 10px; border-radius: var(--r-2); color: var(--ink-2); font: 400 13.5px/1.45 var(--sans); scroll-margin: 34px 0 8px; } [aria-selected="true"] { background: var(--press); color: var(--ink); } .ic { display: grid; color: var(--ink-4); } [aria-selected="true"] .ic, [data-path] .ic { color: var(--path); } small { margin-left: auto; padding-left: 16px; font: 400 12px/1 var(--sans); color: var(--ink-4); max-width: 45%; } kbd { font: 500 10.5px/1 var(--mono); color: var(--ink-4); } small + kbd { margin-left: 4px; } button > :global(svg:last-child) { margin-left: 8px; color: var(--ink-3); flex: none; } .cut:first-of-type { flex: 0 1 auto; line-height: 1.3; } .none { padding: 18px 12px; color: var(--ink-3); }
</style>

<script lang="ts">
  // One group of tabs with the text or view in front. Two of these make the split editor.
  import { Pin } from "@lucide/svelte";
  import type { Snippet } from "svelte";
  import { langOf, langSign } from "../../../shared/syntax";
  import { run } from "../core/commands.svelte";
  import { fail } from "../core/toast.svelte";
  import Button from "../ui/Button.svelte";
  import Lazy from "../ui/Lazy.svelte";
  import Menu, { type Item } from "../ui/Menu.svelte";
  import Tabs from "../ui/Tabs.svelte";
  import { tip } from "../ui/tip";
  import Crumbs from "./Crumbs.svelte";
  import Editor from "./Editor.svelte";
  import { compareDisk } from "./compare";
  import { git } from "./git.svelte";
  import { ide, type Group, type Tab } from "./ide.svelte";
  import { bring } from "./upload";
  let { group: g, start, end }: { group: Group; start?: Snippet; end?: Snippet } = $props();
  let menu: Menu;
  let about = $state("");
  let over = $state<"" | "all" | "right" | "left" | "down">("");
  let high = $state(0);
  const t = $derived(g.tab);
  const doc = $derived(t?.doc ?? null);
  const names = $derived(g.tabs.map((x) => x.title));
  const split = $derived(ide.groups.length > 1);
  const sign = (x: Tab) => (x.virtual && !x.doc ? "" : langSign[langOf(x.title)] || "·");
  const items = (): Item[] => {
    const x = g.tabs.find((t) => t.path === about);
    if (!x) return [];
    const i = g.tabs.indexOf(x);
    const file = !x.virtual;
    return [
      { label: "Close", keys: "Alt+W", run: () => void ide.close(about, g) },
      { label: "Close others", disabled: g.tabs.length < 2, run: () => ide.closeMany(g, (t) => t !== x) },
      { label: "Close to the right", disabled: i === g.tabs.length - 1, run: () => ide.closeMany(g, (_, n) => n > i) },
      { label: "Close all", run: () => ide.closeMany(g, () => true) },
      "line",
      { label: x.pinned ? "Unpin" : "Pin", run: () => ide.pin(g, about) },
      ...(split
        ? [
            { label: "Move to the other side", run: () => ide.carry(g, about) },
            { label: "Show on both sides", run: () => ide.carry(g, about, { copy: true }) },
          ]
        : [
            { label: "Open to the side", keys: "Mod+\\", run: () => ide.carry(g, about, { copy: true, down: false }) },
            { label: "Open below", run: () => ide.carry(g, about, { copy: true, down: true }) },
          ]),
      ...(file
        ? ([
            "line",
            { label: "History", run: () => run("history.open", about) },
            ...(git.changes[about] === "M"
              ? [{ label: "Compare with the last commit", run: () => run("git.compare", about) }]
              : []),
            "line",
            { label: "Show in files", run: () => run("files.reveal", about) },
            { label: "Copy path", run: () => void navigator.clipboard.writeText(about) },
          ] as Item[])
        : []),
    ];
  };
  // Tabs, rows of the file tree and files from the laptop can be dropped on the text: on an edge, that side splits.
  const kinds = ["ocsr/tab-files", "ocsr/path", "Files"];
  const wanted = (e: DragEvent) => kinds.some((k) => e.dataTransfer!.types.includes(k));
  function zone(e: DragEvent) {
    e.preventDefault();
    const r = (e.currentTarget as HTMLElement).getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width;
    const y = (e.clientY - r.top) / r.height;
    over =
      split || e.dataTransfer!.types.includes("Files")
        ? "all"
        : x > 0.7
          ? "right"
          : x < 0.2
            ? "left"
            : y > 0.7
              ? "down"
              : "all";
  }
  async function drop(e: DragEvent) {
    e.preventDefault();
    const where = over;
    over = "";
    const d = e.dataTransfer!;
    const tab = d.getData("ocsr/tab-files");
    const path = d.getData("ocsr/path");
    const side = where === "all" ? {} : { down: where === "down", first: where === "left" };
    try {
      if (tab) {
        const { id, name } = JSON.parse(tab);
        const from = ide.groups.find((x) => x.id === name);
        if (!from) return;
        if (where !== "all") ide.carry(from, id, { ...side, copy: from.tabs.length < 2 || e.ctrlKey });
        else if (from !== g) ide.carry(from, id, { to: g, copy: e.ctrlKey });
      } else if (path) {
        if (!ide.known.get(path)?.dir) {
          await ide.open(path, { group: g });
          if (where !== "all") ide.carry(g, path, { ...side, copy: g.tabs.length < 2 });
        }
      } else {
        const made = await bring(d, "");
        if (made.length === 1) await ide.open(made[0], { group: g });
      }
    } catch (x) {
      fail(x);
    }
  }
  // The row above the text says where you are, when the tab does not: in a folder, or somewhere in a long file.
  let long = $state(false);
  $effect(() => {
    const m = doc?.model;
    if (!m) return;
    const f = () => {
      const l = m.getLineCount();
      if (l > 160) long = true;
      else if (l < 120) long = false;
    };
    long = m.getLineCount() > 140;
    const d = m.onDidChangeContent(f);
    return () => d.dispose();
  });
</script>

<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<section
  class="pane"
  aria-label={split ? (ide.groups[0] === g ? "First editor" : "Second editor") : "Editor"}
  onpointerdowncapture={() => ide.focus(g)}
  bind:clientHeight={high}
>
  {#if g.tabs.length}
    <Tabs
      label="Open files"
      kind="files"
      name={g.id}
      dim={split && ide.group !== g}
      items={g.tabs.map((t) => ({ id: t.path, t }))}
      active={g.active}
      soft={(x) => x.t.preview}
      fixed={(x) => x.t.pinned}
      onpick={(p, focus = false) =>
        void ide.open(p, { focus, group: g, preview: g.tabs.find((t) => t.path === p)?.preview })}
      onclose={(p) => void ide.close(p, g)}
      onkeep={(p) => {
        const x = g.tabs.find((t) => t.path === p);
        if (x) x.preview = false;
        ide.keep();
      }}
      onmove={(p, to) => ide.shift(g, p, to)}
      onarrive={(p, from, to) => {
        const f = ide.groups.find((x) => x.id === from);
        if (f) ide.carry(f, p, { to: g, index: to });
      }}
      onmenu={(p, e) => {
        about = p;
        menu.openAt(e.clientX, e.clientY);
      }}
    >
      {#snippet start()}{@render start_()}{/snippet}
      {#snippet tab({ t })}{#if t.pinned}<Pin size={11} class="pin" aria-label="Pinned" />{:else if sign(t)}<span
            class="mark"
          >
            {sign(t)}
          </span>{/if}<span
          class={["cut", { gone: t.gone }]}
          {@attach tip(t.virtual ? "" : t.gone ? `${t.path} was deleted` : t.path)}
        >
          {t.title}
        </span>{#if !t.virtual && names.filter((n) => n === t.title).length > 1}<small class="faint cut">
            {t.path.split("/").slice(-2, -1)[0] || "/"}
          </small>{/if}{#if t.dirty}<i class="dot" aria-label="Not saved yet"></i>{/if}{/snippet}
      {#snippet end()}{@render end_()}{/snippet}
    </Tabs>
  {:else}<div class="bar">{@render start_()}<i></i>{@render end_()}</div>{/if}
  {#if doc?.clash}<div class="note" role="alert">
      <p><b>{t!.title}</b> also changed on disk, in the same lines.</p>
      <Button size="s" onclick={() => compareDisk(doc!)}>Compare</Button><Button
        size="s"
        onclick={() => ide.docs.settle(doc!, "theirs").catch(fail)}
      >
        Use the one on disk
      </Button><Button size="s" look="solid" onclick={() => ide.docs.settle(doc!, "mine").catch(fail)}>
        Keep mine
      </Button>
    </div>
  {:else if doc?.trouble}<div class="note" role="alert">
      <p>{doc.trouble} Your text is kept here.</p>
      <Button size="s" onclick={() => ide.docs.push(doc!, true).catch(fail)}>Try again</Button>
    </div>
  {:else if doc?.broken}<div class="note" role="alert">
      <p>{doc.broken} Below is what is in the file. Once that can be read, it opens as a notebook.</p>
    </div>
  {:else if doc?.gone}<div class="note">
      <p><b>{t!.title}</b> was deleted on disk.</p>
      <Button size="s" onclick={() => void ide.close(t!.path, g)}>Close</Button><Button
        size="s"
        look="solid"
        onclick={() => ide.docs.push(doc!, true).catch(fail)}
      >
        Save it again
      </Button>
    </div>{/if}
  {#if doc && !t!.virtual && high > 380 && (long || t!.path.includes("/"))}<Crumbs group={g} {doc} />{/if}
  <div
    class="stage"
    role="group"
    ondragentercapture={(e) => {
      if (wanted(e)) {
        e.preventDefault();
        over ||= "all";
      }
    }}
  >
    <Editor group={g} hidden={!doc || !!t?.shows} />
    {#if t?.shows}{#key t.path}<div class="view">
          <Lazy load={t.shows.load} props={{ path: t.path, at: t.at, active: ide.group === g, ...t.shows.props }} />
        </div>{/key}{/if}
    {#if over}<div class="drop" role="presentation" ondragover={zone} ondragleave={() => (over = "")} ondrop={drop}>
        <div class={over}></div>
      </div>{/if}
  </div>
</section>
{#snippet start_()}{@render start?.()}{/snippet}{#snippet end_()}{@render end?.()}{/snippet}
<Menu bind:this={menu} {items} width={226} />

<style>
  .pane {
    position: relative;
    display: flex;
    flex-direction: column;
    height: 100%;
    min-width: 0;
  }
  .bar {
    display: flex;
    align-items: center;
    height: var(--h-tabs);
    padding-right: 5px;
    border-bottom: 1px solid var(--line);
    flex: none;
  }
  .bar i {
    flex: 1;
  }
  .mark {
    font: 600 8.5px/1 var(--mono);
    color: var(--ink-4);
    letter-spacing: -0.03em;
  }
  .pane :global(.pin) {
    flex: none;
    color: var(--ink-4);
  }
  .pane :global(.bar:not(.dim) [aria-selected="true"] :is(.mark, .pin)) {
    color: var(--path);
  }
  .dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--ink-3);
    flex: none;
  }
  small {
    font: 400 11px/1 var(--mono);
  }
  .cut {
    line-height: 1.4;
  }
  .gone {
    text-decoration: line-through;
  }
  .stage {
    position: relative;
    flex: 1;
    min-height: 0;
  }
  .view {
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    min-width: 0;
    background: var(--bg);
  }
  .note {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
    padding: 7px 8px 7px 14px;
    border-bottom: 1px solid var(--line);
    background: var(--surface);
  }
  .note p {
    flex: 1 1 200px;
    color: var(--ink-2);
  }
  b {
    color: var(--ink);
    font-weight: 550;
  }
  .drop {
    position: absolute;
    inset: 0;
    z-index: 20;
  }
  .drop div {
    position: absolute;
    inset: 6px;
    border-radius: var(--r-3);
    background: var(--path-soft);
    box-shadow: inset 0 0 0 1px var(--path-mid);
    transition: inset var(--fast) var(--ease);
    pointer-events: none;
  }
  .drop .right {
    left: 50%;
  }
  .drop .left {
    right: 50%;
  }
  .drop .down {
    top: 50%;
  }
</style>

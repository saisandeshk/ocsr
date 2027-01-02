<script module lang="ts">
  import { git } from "./git.svelte";
  import { install } from "./keys.svelte";
  git.listen();
  install();
</script>

<script lang="ts">
  // The building side: files, one or two groups of tabs, the panel under them (or beside, when you prefer that), the status bar.
  import { PanelBottom, PanelLeft, PanelRight, Plus, X } from "@lucide/svelte";
  import { onMount, tick } from "svelte";
  import { langName, langSign } from "../../../shared/syntax";
  import { tongueOf } from "../../../shared/tongue";
  import { command, run } from "../core/commands.svelte";
  import { desk } from "../core/desk.svelte";
  import { on } from "../core/events.svelte";
  import { prefs, setPref } from "../core/prefs.svelte";
  import { panels, prepare, slots } from "../core/registry";
  import { fail, toast } from "../core/toast.svelte";
  import { arrows, follow } from "../ui/strip";
  import Button from "../ui/Button.svelte";
  import Lazy from "../ui/Lazy.svelte";
  import Menu from "../ui/Menu.svelte";
  import { ago } from "../ui/ago";
  import Split from "../ui/Split.svelte";
  import { pretty } from "../ui/tip";
  import Files from "./Files.svelte";
  import { ide } from "./ide.svelte";
  import { create, fresh, paste } from "./new";
  import Pane from "./Pane.svelte";
  import StatusBar from "./StatusBar.svelte";
  import { starters } from "./starters";
  /** How wide it is, or was when it was last to be seen. While one only reads, the editor waits as it is. */
  let width = $state(800);
  let files = $state<Files>();
  // In a narrow window the files lie over the code, only for as long as they are asked for.
  let peek = $state(false);
  const narrow = $derived(width < 560);
  const showing = $derived(narrow ? peek : !!desk.ws?.ide.files);
  const list = $derived(panels.filter((p) => p.when?.() ?? true));
  const open = $derived(list.find((p) => p.id === ide.panel));
  const opened = new Set<string>();
  /** The panels that were open once stay as they are. They follow `open` at once: an effect that came later would change the list in
   *  the middle of a layout that is being swapped for the one of a narrow window, and Svelte stumbles over that. */
  const kept = $derived.by(() => {
    if (open) opened.add(open.id);
    return list.filter((p) => opened.has(p.id));
  });
  const side = $derived(prefs.panelSide === "right");
  const two = $derived(ide.groups.length > 1);
  // The panels are fetched while nothing else happens. Then each opens at once and takes the first letter typed, and a tunnel
  // that is down does not keep them away.
  onMount(() => {
    const id = requestIdleCallback(
      async () => {
        for (const p of panels) for (const part of [p.load, p.tools]) if (part) await prepare(part).catch(() => {});
      },
      { timeout: 1500 },
    );
    return () => cancelIdleCallback(id);
  });
  // Two columns need room. In a narrow window the second group is below.
  const down = $derived(ide.down || narrow);
  // The language of what is open beside it first, then those most people come for. With Python comes the notebook.
  const suits = $derived(
    ide.suits || tongueOf(desk.said) || tongueOf(desk.sources.map((s) => `${s.title}\n${s.by ?? ""}`).join("\n")),
  );
  const offered = $derived(
    [
      ...new Set([
        ...(suits in starters ? [suits] : []),
        ...(suits === "python" ? ["notebook"] : []),
        ...Object.keys(starters),
      ]),
    ].slice(0, 6),
  );
  const blank = $derived(ide.ready && !two && !ide.groups[0].tabs.length);
  const share = $derived(side ? 0.58 : (open?.share ?? 0.62));
  const place = $derived(side ? "panelx" : open?.share ? `panel-${open.id}` : "panel");
  const show = (on: boolean) => {
    if (narrow) peek = on;
    else desk.set({ ide: { ...desk.ws!.ide, files: on } });
  };
  $effect(() => {
    if (!narrow) peek = false;
  });
  const step = (d: number) => {
    const g = ide.group;
    const i = g.tabs.findIndex((t) => t.path === g.active);
    const t = g.tabs[(i + d + g.tabs.length) % g.tabs.length];
    if (t) void ide.open(t.path, { group: g, focus: true, still: true });
  };
  const zoom = (by: number) => setPref("fontSize", by ? Math.max(9, Math.min(28, prefs.fontSize + by)) : 13.5);
  const some = () => !!ide.active;
  const close = () => {
    const { tab: t, group: g } = ide;
    if (!t!.pinned) return ide.close(t!.path, g);
    toast(`${t!.title} is pinned`, { action: { label: "Close it", run: () => void ide.close(t!.path, g) } });
  };
  // What was worked on last, for a workspace with files but nothing open.
  const here = $derived(
    blank
      ? ide
          .files()
          // The notes have a place of their own, and what git ignores was made by a program.
          .filter((f) => !f.name.startsWith(".") && f.path !== "notes.md" && !git.dim(f.path))
          .sort((a, b) => b.at - a.at)
          .slice(0, 4)
      : [],
  );
  const reveal = async (p?: string) => {
    if (!showing) {
      show(true);
      await tick();
    }
    files?.reveal(typeof p === "string" ? p : ide.active!, true);
  };
  // What was brought into the workspace shows itself among the files, and leaves the keys where they are.
  $effect(() =>
    on("taken", async ({ path }) => {
      await tick();
      if (!showing) {
        show(true);
        await tick();
      }
      files?.reveal(path);
    }),
  );
  $effect(() =>
    command(
      {
        id: "ide.files",
        title: "Show or hide files",
        group: "View",
        keys: "Mod+B",
        when: () => !!desk.ws,
        run: () => show(!showing),
      },
      {
        id: "ide.tree",
        title: "Go to the files",
        group: "Go",
        keys: "Mod+Shift+E",
        when: () => !!desk.ws,
        run: async () => {
          if (!showing) {
            show(true);
            await tick();
          }
          files?.focus();
        },
      },
      { id: "files.reveal", title: "Show this file among the files", group: "Go", when: some, run: reveal },
      {
        id: "files.rename",
        title: "Rename this file",
        group: "File",
        when: () => some() && !ide.tab?.virtual,
        run: async (p?: string) => {
          await reveal(p);
          files?.rename(typeof p === "string" ? p : ide.active!);
        },
      },
      {
        id: "ide.panel",
        title: "Show or hide the panel",
        group: "View",
        keys: "Mod+J",
        when: () => !!desk.ws,
        run: () => ide.toggle(),
      },
      {
        id: "ide.side",
        title: "Move the panel below or beside the editor",
        group: "View",
        when: () => !!desk.ws,
        run: () => setPref("panelSide", side ? "bottom" : "right"),
      },
      { id: "ide.save", title: "Save", group: "File", keys: "Mod+S", when: some, run: () => ide.save() },
      {
        id: "ide.close",
        title: "Close this file",
        group: "File",
        keys: "Alt+W Mod+W Mod+F4",
        when: some,
        run: close,
      },
      {
        id: "ide.reopen",
        title: "Open the last closed file again",
        group: "File",
        keys: "Mod+Shift+T Alt+Shift+T",
        when: () => !!desk.ws,
        run: () => ide.reopen(),
      },
      {
        id: "ide.pin",
        title: "Pin or unpin this tab",
        group: "File",
        when: some,
        run: () => ide.pin(ide.group, ide.active!),
      },
      {
        id: "ide.next",
        title: "Next tab",
        group: "Go",
        keys: "Mod+PageDown Alt+PageDown",
        when: some,
        run: () => step(1),
      },
      {
        id: "ide.prev",
        title: "Previous tab",
        group: "Go",
        keys: "Mod+PageUp Alt+PageUp",
        when: some,
        run: () => step(-1),
      },
      {
        id: "ide.last",
        title: "Go to the file before this one",
        group: "Go",
        keys: "Mod+Tab Alt+Backquote",
        when: () => ide.group.recent.length > 1,
        run: () =>
          ide.open(ide.group.recent.find((p) => p !== ide.active && ide.group.has(p)) ?? ide.active!, {
            group: ide.group,
            still: true,
          }),
      },
      {
        id: "ide.split",
        title: "Open to the side",
        group: "View",
        keys: "Mod+\\",
        when: some,
        run: () => ide.carry(ide.group, ide.active!, { copy: true, down: two ? undefined : false }),
      },
      {
        id: "ide.below",
        title: "Open below",
        group: "View",
        when: () => some() && !two,
        run: () => ide.carry(ide.group, ide.active!, { copy: true, down: true }),
      },
      {
        id: "ide.turn",
        title: "Put the two editors side by side or one below the other",
        group: "View",
        when: () => two && !narrow,
        run: () => {
          ide.down = !ide.down;
          ide.keep();
        },
      },
      {
        id: "ide.carry",
        title: "Move this tab to the other side",
        group: "View",
        keys: "Mod+Alt+ArrowRight Mod+Alt+ArrowLeft",
        when: some,
        run: () => ide.carry(ide.group, ide.active!),
      },
      {
        id: "ide.first",
        title: "Go to the first editor",
        group: "Go",
        keys: "Mod+1",
        when: () => two,
        run: () => {
          ide.focus(ide.groups[0]);
          ide.editor?.focus();
        },
      },
      {
        id: "ide.second",
        title: "Go to the second editor",
        group: "Go",
        keys: "Mod+2",
        when: () => two,
        run: () => {
          ide.focus(ide.groups[1]);
          ide.editor?.focus();
        },
      },
      {
        id: "ide.back",
        title: "Back to where the cursor was",
        group: "Go",
        keys: "Alt+ArrowLeft",
        where: "code",
        when: () => ide.canBack,
        run: () => ide.travel(-1),
      },
      {
        id: "ide.forward",
        title: "Forward again",
        group: "Go",
        keys: "Alt+ArrowRight",
        where: "code",
        when: () => ide.canForward,
        run: () => ide.travel(1),
      },
      {
        id: "ide.wrap",
        title: "Wrap long lines",
        group: "View",
        keys: "Alt+Z",
        when: some,
        run: () => setPref("wrap", !prefs.wrap),
      },
      {
        id: "ide.larger",
        title: "Larger code",
        group: "View",
        keys: "Mod+= Mod+Shift+=",
        where: "code",
        run: () => zoom(0.5),
      },
      { id: "ide.smaller", title: "Smaller code", group: "View", keys: "Mod+-", where: "code", run: () => zoom(-0.5) },
      {
        id: "ide.normal",
        title: "Code in its normal size",
        group: "View",
        keys: "Mod+0",
        where: "code",
        run: () => zoom(0),
      },
      {
        id: "file.new",
        title: "New file",
        group: "File",
        keys: "Mod+Alt+N Mod+N",
        when: () => !!desk.ws,
        run: () => run("palette.open", "", "new"),
      },
    ),
  );
  // The two side buttons of the mouse go back and forward through places in the code, not through the pages of the browser.
  const travel = (e: MouseEvent) => {
    if (e.button === 3 || e.button === 4) {
      e.preventDefault();
      e.stopPropagation();
      if (e.type === "mouseup") void ide.travel(e.button === 3 ? -1 : 1);
    }
  };
</script>

<svelte:window
  onpaste={(e) => {
    if (
      blank &&
      desk.ws?.view !== "read" &&
      !(e.target as HTMLElement).closest?.("input, textarea, [contenteditable], dialog, .xterm")
    )
      void paste(e).catch(fail);
  }}
/>

{#snippet toggle()}<span class="lead">
    <Button
      look="quiet"
      size="s"
      icon={PanelLeft}
      label="Files"
      keys="Mod+B"
      pressed={showing}
      onclick={() => show(!showing)}
    />
  </span>{/snippet}
{#snippet tools()}<Menu items={fresh} align="end" width={260}>
    {#snippet button({ toggle })}<Button
        look="quiet"
        size="s"
        icon={Plus}
        label="New file"
        keys="Mod+Alt+N"
        onclick={toggle}
      />{/snippet}
  </Menu>{#each slots.filter((s) => s.place === "run" && (s.when?.() ?? true)) as s (s.id)}<Lazy
      load={s.load}
    />{/each}{/snippet}
{#snippet none()}{/snippet}
{#snippet one()}{#key ide.groups[0].id}<Pane
      group={ide.groups[0]}
      start={toggle}
      end={two && !down ? none : tools}
    />{/key}{/snippet}
{#snippet other()}{#if ide.groups[1]}{#key ide.groups[1].id}<Pane
        group={ide.groups[1]}
        end={down ? none : tools}
      />{/key}{/if}{/snippet}
{#snippet editor()}
  <Split
    a={one}
    b={other}
    column={down}
    show={two ? "both" : "a"}
    at={desk.size(down ? "groupsy" : "groups", 0.5)}
    min={down ? 110 : 160}
    label="Resize the two editors"
    onchange={(v) => desk.resize(down ? "groupsy" : "groups", v)}
  />
  {#if blank}<div class="blank">
      <p class="first">Start writing in</p>
      <div>
        {#each offered as l (l)}<button
            class={[{ last: l === (suits in starters ? suits : prefs.lang) }]}
            onclick={() => create(starters[l], l)}
          >
            <span class="sign lang">{langSign[l]}</span>{langName[l]}
          </button>{/each}
      </div>
      <section>
        <p>
          or paste code{#if here.length}, or find a file with {pretty("Mod+P")}{/if}
        </p>
        {#if here.length}<ul>
            {#each here as f (f.path)}<li>
                <button title={f.path} onclick={() => ide.open(f.path)}>
                  <span>{f.name}</span><small class="cut">{f.path.slice(0, -f.name.length - 1)}</small>
                  <small>{ago(f.at)}</small>
                </button>
              </li>{/each}
          </ul>{/if}
      </section>
    </div>{/if}
{/snippet}
{#snippet panel()}
  <div class="panel">
    <div class="bar">
      <div class="picks fades" role="tablist" aria-label="Panel" {@attach arrows} {@attach follow}>
        {#each list as p (p.id)}{const n = $derived(p.badge?.())}{const on = $derived(p.id === ide.panel)}<button
            role="tab"
            class="pick"
            tabindex={on ? 0 : -1}
            aria-selected={on}
            onclick={() => ide.show(p.id)}
            {@attach (node) => {
              if (on) node.scrollIntoView({ block: "nearest", inline: "nearest" });
            }}
          >
            {p.title}{#if n}<b>{n}</b>{/if}
          </button>{/each}
      </div>
      <span class="tools">
        {#if open?.tools}{#key open.id}<Lazy load={open.tools} />{/key}{/if}
      </span><Button
        look="quiet"
        size="s"
        icon={side ? PanelBottom : PanelRight}
        label={side ? "Move below the editor" : "Move beside the editor"}
        onclick={() => setPref("panelSide", side ? "bottom" : "right")}
      /><Button look="quiet" size="s" icon={X} label="Hide" keys="Mod+J" onclick={() => ide.hide()} />
    </div>
    {#each kept as p (p.id)}<div class="body" hidden={p.id !== ide.panel} role="tabpanel">
        <Lazy load={p.load} props={{ active: p.id === ide.panel }} />
      </div>{/each}
  </div>
{/snippet}
{#snippet tree()}{#if showing}<Files bind:this={files} onopen={() => narrow && show(false)} />{/if}{/snippet}
{#snippet main()}<Split
    a={editor}
    b={panel}
    column={!side}
    show={open ? "both" : "a"}
    at={desk.size(place, share)}
    start={share}
    min={side ? 260 : 120}
    minB={side ? 260 : 90}
    label="Resize the panel"
    onchange={(v) => desk.resize(place, v)}
  />{/snippet}

<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<section
  class="ide"
  aria-label="Code"
  bind:clientWidth={null, (w) => w && (width = w)}
  onmousedowncapture={travel}
  onmouseupcapture={travel}
>
  <div class="work">
    {#if narrow}{@render main()}{#if showing}<button
          class="veil"
          aria-label="Hide files"
          tabindex="-1"
          onclick={() => show(false)}
        ></button>
        <aside>{@render tree()}</aside>{/if}{:else}<Split
        a={tree}
        b={main}
        px
        show={showing ? "both" : "b"}
        at={desk.size("files", 196)}
        start={196}
        min={140}
        minB={300}
        label="Resize the files"
        onchange={(v) => desk.resize("files", v)}
      />{/if}
  </div>
  <StatusBar />
</section>

<style>
  .ide {
    display: flex;
    flex-direction: column;
    height: 100%;
    min-width: 0;
    background: var(--bg);
  }
  .work {
    position: relative;
    flex: 1;
    min-height: 0;
  }
  aside {
    position: absolute;
    z-index: 30;
    inset: 0 auto 0 0;
    width: min(260px, 82%);
    border-right: 1px solid var(--line-2);
    box-shadow: var(--shadow);
  }
  .veil {
    position: absolute;
    z-index: 29;
    inset: 0;
    background: var(--veil);
  }
  .bar {
    display: flex;
    align-items: center;
    gap: 2px;
    height: var(--h-tabs);
    padding: 0 5px 0 4px;
    border-bottom: 1px solid var(--line);
    flex: none;
  }
  .lead {
    padding-left: 5px;
    display: inline-flex;
  }
  /* The languages stand on the line of the box for a link, on the reading side. */
  .blank {
    position: absolute;
    inset: var(--h-tabs) 0 0;
    display: grid;
    grid-template: 1fr auto 1.15fr / minmax(0, 1fr);
    justify-items: center;
    gap: 14px;
    padding: 0 16px;
    color: var(--ink-3);
    container-type: inline-size;
    overflow: auto;
  }
  .first {
    align-self: end;
  }
  .blank section {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    align-content: start;
    justify-items: center;
    gap: 14px;
    width: min(400px, 100%);
    color: var(--ink-4);
  }
  .blank div {
    display: grid;
    grid-template-columns: repeat(3, 128px);
    gap: 8px;
  }
  .blank button {
    display: flex;
    align-items: center;
    gap: 10px;
    height: 40px;
    padding: 0 12px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-3);
    color: var(--ink-2);
    font: 500 13px/1 var(--sans);
    transition:
      background var(--fast),
      border-color var(--fast);
  }
  .blank button:hover {
    background: var(--hover);
    color: var(--ink);
    border-color: var(--line-3);
  }
  .blank .last {
    border-color: var(--path-mid);
  }
  .blank .last .sign {
    background: var(--path);
    color: var(--on-path);
  }
  ul {
    width: 100%;
  }
  .blank li button {
    width: 100%;
    height: 30px;
    border: 0;
    font: 400 12.5px/1.4 var(--mono);
    white-space: nowrap;
  }
  small {
    flex: none;
    color: var(--ink-3);
    font: 400 12px/1.4 var(--sans);
  }
  small.cut {
    flex: 1;
    font: 400 11.5px/1.4 var(--mono);
  }
  @container (max-width: 410px) {
    .blank div {
      grid-template-columns: repeat(2, 128px);
    }
  }
  .panel {
    display: flex;
    flex-direction: column;
    height: 100%;
    min-height: 0;
    background: var(--bg);
  }
  .picks {
    display: flex;
    gap: 2px;
    align-self: stretch;
    min-width: 0;
  }
  .pick {
    flex: none;
    position: relative;
    display: flex;
    align-items: center;
    gap: 6px;
    height: 100%;
    padding: 0 9px;
    color: var(--ink-3);
    font: 450 12.5px/1 var(--sans);
    white-space: nowrap;
  }
  .pick:hover {
    color: var(--ink);
  }
  .pick[aria-selected="true"] {
    color: var(--ink);
  }
  .pick[aria-selected="true"]::after {
    content: "";
    position: absolute;
    left: 9px;
    right: 9px;
    bottom: 0;
    height: 2px;
    background: var(--path);
    border-radius: 2px 2px 0 0;
  }
  .pick b {
    min-width: 16px;
    padding: 2px 4px;
    border-radius: 8px;
    background: var(--press);
    font: 600 10px/1.2 var(--mono);
    text-align: center;
  }
  .tools {
    flex: 1 0 auto;
    display: flex;
    justify-content: flex-end;
  }
  .body {
    flex: 1;
    min-height: 0;
    overflow: hidden;
  }
  /* What changed since the last commit, in the margin. */
  .ide :global {
    .git.add,
    .git.mod,
    .git.cut {
      cursor: pointer;
    }
    .git.add::before,
    .git.mod::before,
    .git.cut::before {
      content: "";
      position: absolute;
      left: 4px;
      top: 0;
      bottom: 0;
      width: 2px;
      background: var(--ok);
    }
    .git.mod::before {
      background: var(--ink-4);
    }
    .git.cut::before {
      top: auto;
      bottom: -3px;
      width: 7px;
      height: 6px;
      background: var(--bad);
      clip-path: polygon(0 0, 100% 50%, 0 100%);
    }
    .git.cut.top::before {
      top: -3px;
      bottom: auto;
    }
  }
</style>

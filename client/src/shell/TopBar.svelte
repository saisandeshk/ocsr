<script lang="ts">
  import {
    ChevronDown,
    CloudOff,
    Code,
    Columns2,
    BookOpen,
    ListTree,
    Pencil,
    Plus,
    Search,
    Settings,
    Trash2,
  } from "@lucide/svelte";
  import type { WorkspaceCard } from "../../../shared/types";
  import { api } from "../core/api";
  import { run } from "../core/commands.svelte";
  import { desk } from "../core/desk.svelte";
  import { link } from "../core/events.svelte";
  import { screens, slots } from "../core/registry";
  import { coming, go, route } from "../core/router.svelte";
  import { roadmap } from "../core/atlas.svelte";
  import { fail, toast } from "../core/toast.svelte";
  import Button from "../ui/Button.svelte";
  import Choice from "../ui/Choice.svelte";
  import Dialog from "../ui/Dialog.svelte";
  import Lazy from "../ui/Lazy.svelte";
  import Menu, { type Item } from "../ui/Menu.svelte";
  import { pretty, tip } from "../ui/tip";
  import Mark from "./Mark.svelte";
  let recent = $state<WorkspaceCard[]>([]);
  let renaming = $state(false);
  let name = $state("");
  const views = [
    { value: "read", icon: BookOpen, label: "Read", keys: "Alt+1" },
    { value: "both", icon: Columns2, label: "Both", keys: "Alt+2" },
    { value: "code", icon: Code, label: "Code", keys: "Alt+3" },
  ] as const;
  const places = [
    { view: "home", to: "/", label: "Desk", keys: "Alt+H" },
    { view: "map", to: "/map", label: "Map", keys: "Alt+M" },
    { view: "courses", to: "/courses", label: "Courses", keys: "Alt+U" },
    { view: "practice", to: "/practice", label: "Practice", keys: "Alt+P" },
    { view: "review", to: "/review", label: "Review", keys: "Alt+R" },
    { view: "library", to: "/library", label: "Library", keys: "Alt+B" },
  ];
  /** A page that belongs to one of them. */
  const under = $derived<Record<string, string>>({
    topic: "map",
    route: roadmap.courses.some((c) => c.id === route.id) ? "courses" : "map",
  });
  /** The bar stays while the page turns, so its button lets go of the keyboard: Enter and the arrows are for the page that comes. */
  const turn = (e: MouseEvent & { currentTarget: HTMLElement }, to: string) => {
    e.currentTarget.blur();
    go(to);
  };
  // Asked for as the pointer comes near, so that the menu is there when it is pressed.
  let asked: Promise<WorkspaceCard[]> | undefined;
  const near = () => (asked = api.get<WorkspaceCard[]>("/workspaces").catch(() => []));
  const look = async (e: Event, toggle: (e?: Event) => void) => {
    const at = e.currentTarget;
    recent = await (asked ?? near());
    asked = undefined;
    toggle({ currentTarget: at } as any);
  };
  const items = (): Item[] => [
    { heading: "Workspaces" },
    ...recent.slice(0, 9).map((w) => ({ label: w.name, checked: w.id === desk.ws?.id, run: () => go("/w/" + w.id) })),
    "line",
    { label: "New workspace", icon: Plus, keys: "Alt+N", run: () => run("desk.new") },
    {
      label: "Rename",
      icon: Pencil,
      run: () => {
        name = desk.ws!.name;
        renaming = true;
      },
    },
    { label: "Delete", icon: Trash2, danger: true, run: () => void remove().catch(fail) },
  ];
  async function remove() {
    const w = desk.ws!;
    await desk.flush();
    go("/");
    const { trash } = await api.del(`/workspaces/${w.id}`);
    toast(`Moved ${w.name} to the trash`, {
      ms: 12000,
      action: {
        label: "Undo",
        run: async () => {
          try {
            const { id } = await api.post(`/trash/${trash}/restore`);
            go("/w/" + id);
          } catch (e) {
            fail(e);
          }
        },
      },
    });
  }
</script>

<header class="bar">
  <div class="left">
    {#if slots.some((s) => s.place === "rail" && (s.when?.() ?? true)) && desk.ws}<Button
        look="quiet"
        icon={ListTree}
        label="Outline"
        keys="Alt+0"
        pressed={desk.ws.sizes.rail !== 0}
        onclick={() => run("rail.toggle")}
      />{/if}
    <button class="home" onclick={(e) => turn(e, "/")} aria-label="ocsr, go to the desk">
      <Mark />{#if !desk.ws}<b>ocsr</b>{/if}
    </button>
    {#if desk.ws}<Menu {items} width={270}>
        {#snippet button({ toggle })}<button
            class="name"
            onpointerenter={near}
            onfocus={near}
            onclick={(e) => look(e, toggle)}
          >
            <span class="cut">{desk.ws!.name}</span><ChevronDown size={13} class="chev" />
          </button>{/snippet}
      </Menu>
    {:else}<nav aria-label="Screens">
        {#each places as { view: v, to, label, keys } (v)}<button
            aria-current={route.view === v ? "page" : under[route.view] === v ? "true" : undefined}
            onclick={(e) => turn(e, to)}
            {@attach tip("", keys)}
          >
            {label}{#if screens.get(v)?.badge?.()}<i>{screens.get(v)!.badge!()}</i>{/if}
          </button>{/each}
      </nav>{/if}
  </div>
  <button class="search" onclick={() => run("palette.open")}>
    <Search size={14} strokeWidth={1.75} /><span class="cut">Search, or paste a link</span><kbd>{pretty("Mod+K")}</kbd>
  </button>
  <div class="right">
    {#if !link.up && link.tries > 1}<span
        class="off"
        {@attach tip(`${link.why || "Trying to reach your machine."} Your last changes are kept here.`)}
      >
        <CloudOff size={16} strokeWidth={1.75} /><span>Reconnecting</span>
      </span>{/if}
    {#each slots.filter((s) => s.place === "bar" && (s.when?.() ?? true)) as s (s.id)}<Lazy load={s.load} />{/each}
    {#if desk.ws}<Choice
        label="What to show"
        options={views}
        value={desk.ws.view}
        onpick={(v) => desk.setView(v)}
      />{/if}
    <Button look="quiet" icon={Settings} label="Settings" keys="Mod+," onclick={() => run("settings.open")} />
  </div>
  {#if coming.path || desk.loading}<i class="coming"></i>{/if}
</header>
<Dialog bind:open={renaming} title="Rename workspace" width={400}>
  <form
    onsubmit={(e) => {
      e.preventDefault();
      if (name.trim()) desk.set({ name: name.trim() });
      renaming = false;
    }}
  >
    <!-- svelte-ignore a11y_autofocus --><input class="field" autofocus bind:value={name} aria-label="Name" />
    <div class="end"><Button look="solid" type="submit">Rename</Button></div>
  </form>
</Dialog>

<style>
  nav i {
    min-width: 16px;
    margin: 0 -2px 0 6px;
    padding: 0 5px;
    border-radius: 8px;
    background: var(--press);
    color: var(--ink-2);
    font: 600 10px/16px var(--mono);
    text-align: center;
  }
  /* Something is on its way. Nothing is said of it for the first third of a second. */
  .coming {
    position: absolute;
    z-index: 5;
    left: 0;
    bottom: -1px;
    width: 18%;
    height: 2px;
    border-radius: 2px;
    background: var(--path);
    animation: come 1.3s 0.3s var(--ease) infinite alternate backwards;
  }
  @keyframes come {
    0% {
      translate: -100% 0;
    }
    1% {
      translate: 0 0;
    }
    100% {
      translate: 456% 0;
    }
  }
  header {
    position: relative;
    overflow: clip visible;
    display: grid;
    /* The search stands in the middle for as long as the sides leave it there, and gives way before anything touches. */
    grid-template-columns: minmax(max-content, 1fr) minmax(140px, 420px) minmax(max-content, 1fr);
    align-items: center;
    gap: 12px;
    height: var(--h-bar);
    /* In the app the window's own buttons lie over an end of it. */
    padding: 0 calc(8px + var(--bar-right, 0px)) 0 calc(8px + var(--bar-left, 0px));
    border-bottom: 1px solid var(--line);
    background: var(--bg);
  }
  /* The browser can make a window of the desk ("Install"), and there too the bar can be the window's own. */
  @media (display-mode: window-controls-overlay) {
    header {
      padding: 0 calc(8px + 100vw - env(titlebar-area-x, 0px) - env(titlebar-area-width, 100vw)) 0
        calc(8px + env(titlebar-area-x, 0px));
      -webkit-app-region: drag;
    }
    header button {
      -webkit-app-region: no-drag;
    }
  }
  .left,
  .right {
    display: flex;
    align-items: center;
    gap: 4px;
    min-width: 0;
  }
  .right {
    justify-content: flex-end;
    gap: 6px;
  }
  .home {
    display: flex;
    align-items: center;
    gap: 9px;
    height: 30px;
    padding: 0 6px;
    border-radius: var(--r-2);
  }
  .home:hover {
    background: var(--hover);
  }
  b {
    font: 700 14px/1 var(--mono);
    letter-spacing: -0.04em;
    color: var(--ink);
  }
  .name {
    display: flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
    max-width: clamp(110px, 26vw, 460px);
    height: 30px;
    padding: 0 8px;
    border-radius: var(--r-2);
    color: var(--ink);
    font: 550 13px/1.4 var(--sans);
  }
  .name > :global(.chev) {
    flex: none;
    color: var(--ink-4);
  }
  .name:hover {
    background: var(--hover);
  }
  nav {
    display: flex;
    margin-left: 8px;
  }
  nav button {
    position: relative;
    display: flex;
    align-items: center;
    height: var(--h-bar);
    padding: 0 10px;
    color: var(--ink-3);
    font: var(--t-control);
  }
  nav button:hover {
    color: var(--ink);
  }
  nav [aria-current] {
    color: var(--ink);
  }
  nav [aria-current]::after {
    content: "";
    position: absolute;
    left: 10px;
    right: 10px;
    bottom: 0;
    height: 2px;
    background: var(--path);
  }
  .search {
    display: flex;
    align-items: center;
    gap: 9px;
    height: 30px;
    padding: 0 8px 0 11px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-3);
    background: var(--surface);
    color: var(--ink-4);
    font: var(--t-ui);
    transition: border-color var(--fast);
  }
  .search:hover {
    border-color: var(--line-3);
    color: var(--ink-3);
  }
  .search span {
    flex: 1;
  }
  kbd {
    font: 500 10.5px/1 var(--mono);
  }
  .off {
    flex: none;
    position: relative;
    font: var(--t-control);
    color: var(--warn);
  }
  .off > :global(svg) {
    display: none;
  }
  @media (width < 760px) {
    header {
      /* The name of the workspace gives way to what one can press. */
      grid-template-columns: auto minmax(34px, 1fr) max-content;
      gap: 8px;
    }
    /* A sign says it here. The word is there for those who hear the page. */
    .off > :global(svg) {
      display: block;
    }
    .off span {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip-path: inset(50%);
    }
    b,
    kbd {
      display: none;
    }
    nav {
      margin-left: 0;
    }
    nav button {
      padding: 0 8px;
    }
  }
  .end {
    display: flex;
    justify-content: flex-end;
    margin-top: 14px;
  }
</style>

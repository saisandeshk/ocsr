<script lang="ts">
  import {
    ChevronDown,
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
  import { go, route } from "../core/router.svelte";
  import { fail, toast } from "../core/toast.svelte";
  import Button from "../ui/Button.svelte";
  import Dialog from "../ui/Dialog.svelte";
  import Lazy from "../ui/Lazy.svelte";
  import Menu, { type Item } from "../ui/Menu.svelte";
  import { pretty, tip } from "../ui/tip";
  import Mark from "./Mark.svelte";
  let recent = $state<WorkspaceCard[]>([]);
  let renaming = $state(false);
  let name = $state("");
  const views = [
    ["read", BookOpen, "Read", "Alt+1"],
    ["both", Columns2, "Both", "Alt+2"],
    ["code", Code, "Code", "Alt+3"],
  ] as const;
  const look = async (e: Event, toggle: (e?: Event) => void) => {
    const at = e.currentTarget;
    recent = await api.get("/workspaces").catch(() => []);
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

<header>
  <div class="left">
    {#if slots.some((s) => s.place === "rail" && (s.when?.() ?? true)) && desk.ws}<Button
        look="quiet"
        icon={ListTree}
        label="Outline"
        keys="Alt+0"
        pressed={desk.ws.sizes.rail !== 0}
        onclick={() => run("rail.toggle")}
      />{/if}
    <button class="home" onclick={() => go("/")} aria-label="Home">
      <Mark />{#if !desk.ws}<b>ocsr</b>{/if}
    </button>
    {#if desk.ws}<Menu {items} width={270}>
        {#snippet button({ toggle })}<button class="name" onclick={(e) => look(e, toggle)}>
            <span class="cut">{desk.ws!.name}</span><ChevronDown size={13} />
          </button>{/snippet}
      </Menu>
    {:else}<nav>
        {#each [["home", "/", "Desk"], ["map", "/map", "Map"], ["review", "/review", "Review"], ["library", "/library", "Library"]] as [v, to, label]}<button
            aria-current={route.view === v ? "page" : undefined}
            onclick={() => go(to)}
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
        {@attach tip("Trying to reach your machine. Your last changes are kept here.")}
      >
        Reconnecting
      </span>{/if}
    {#each slots.filter((s) => s.place === "bar" && (s.when?.() ?? true)) as s (s.id)}<Lazy load={s.load} />{/each}
    {#if desk.ws}<div class="views" role="group" aria-label="What to show">
        {#each views as [v, Icon, label, keys]}<button
            aria-pressed={desk.ws.view === v}
            aria-label={label}
            {@attach tip([label, keys])}
            onclick={() => desk.setView(v)}
          >
            <Icon size={15} strokeWidth={1.75} />
          </button>{/each}
      </div>{/if}
    <Button look="quiet" icon={Settings} label="Settings" keys="Mod+," onclick={() => run("settings.open")} />
  </div>
</header>
<Dialog bind:open={renaming} title="Rename workspace" width={400}>
  <form
    onsubmit={(e) => {
      e.preventDefault();
      if (name.trim()) desk.set({ name: name.trim() });
      renaming = false;
    }}
  >
    <!-- svelte-ignore a11y_autofocus --><input class="text" autofocus bind:value={name} aria-label="Name" />
    <div class="end"><Button look="solid" type="submit">Rename</Button></div>
  </form>
</Dialog>

<style>
  nav i {
    margin-left: 6px;
    padding: 1px 5px;
    border-radius: 8px;
    background: var(--press);
    color: var(--ink-2);
    font: 600 10px/1.4 var(--mono);
    font-style: normal;
  }
  header {
    display: grid;
    /* The search stands in the middle for as long as the sides leave it there, and gives way before anything touches. */
    grid-template-columns: minmax(max-content, 1fr) minmax(140px, 420px) minmax(max-content, 1fr);
    align-items: center;
    gap: 12px;
    height: var(--h-bar);
    padding: 0 8px;
    border-bottom: 1px solid var(--line);
    background: var(--bg);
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
    font: 550 13px/1 var(--sans);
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
  .views {
    display: flex;
    padding: 2px;
    gap: 1px;
    border: 1px solid var(--line-2);
    border-radius: 7px;
  }
  .views button {
    display: grid;
    place-items: center;
    width: 27px;
    height: 24px;
    border-radius: 5px;
    color: var(--ink-4);
  }
  .views button:hover {
    color: var(--ink);
  }
  .views [aria-pressed="true"] {
    background: var(--press);
    color: var(--ink);
  }
  .off {
    font: var(--t-control);
    color: var(--warn);
  }
  @media (width < 760px) {
    header {
      grid-template-columns: auto minmax(34px, 1fr) auto;
      gap: 8px;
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
  .text {
    width: 100%;
    height: 38px;
    padding: 0 12px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-3);
    background: var(--bg);
    color: var(--ink);
    font: 14px var(--sans);
    outline: none;
  }
  .text:focus {
    border-color: var(--path-mid);
  }
  .end {
    display: flex;
    justify-content: flex-end;
    margin-top: 14px;
  }
</style>

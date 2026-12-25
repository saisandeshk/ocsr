<script lang="ts">
  import { api } from "./core/api";
  import { command, keyboard } from "./core/commands.svelte";
  import { desk } from "./core/desk.svelte";
  import { emit } from "./core/events.svelte";
  import { screens } from "./core/registry";
  import { go, route } from "./core/router.svelte";
  import DeskScreen from "./shell/DeskScreen.svelte";
  import Palette from "./shell/Palette.svelte";
  import Settings from "./shell/Settings.svelte";
  import TopBar from "./shell/TopBar.svelte";
  import Lazy from "./ui/Lazy.svelte";
  import Toasts from "./ui/Toasts.svelte";
  const screen = $derived(screens.get(route.view) || screens.get("home")!);
  $effect(() => {
    document.title = route.view === "w" ? desk.ws?.name || "ocsr" : `${screen.title()} · ocsr`;
  });
  $effect(() => {
    if (route.view !== "w") document.documentElement.dataset.path = screen.path?.() ?? "core";
  });
  command(
    { id: "go.home", title: "Go to the desk", group: "Go", keys: "Alt+H", run: () => go("/") },
    { id: "go.map", title: "Open the map", group: "Go", keys: "Alt+M", run: () => go("/map") },
    {
      id: "desk.new",
      title: "New workspace",
      group: "Workspace",
      keys: "Alt+N",
      run: async () => go("/w/" + (await api.post("/workspaces", { name: "Untitled" })).id),
    },
  );
  /** The window closes. Whoever still waits to write down where the reader is does it now, and then it all goes out. */
  function leave() {
    emit("leaving");
    void desk.flush(true);
  }
</script>

<svelte:window onkeydowncapture={keyboard} onpagehide={leave} />
<div class="app">
  <TopBar />
  <main class="screen">
    {#if route.view === "w"}<DeskScreen />{:else}{#key route.view}<Lazy load={screen.load} />{/key}{/if}
  </main>
</div>
<Palette /><Settings /><Toasts />

<style>
  .app {
    display: grid;
    grid-template: var(--h-bar) minmax(0, 1fr) / minmax(0, 1fr);
    height: 100%;
  }
  .screen {
    min-height: 0;
    view-transition-name: screen;
  }
</style>

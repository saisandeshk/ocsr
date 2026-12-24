<script lang="ts">
  // The learning side: whatever you are learning from, in tabs. Open ones stay alive, so a video keeps its place and a page its scroll.
  import { Link, Plus } from "@lucide/svelte";
  import { run } from "../core/commands.svelte";
  import { desk, openLink } from "../core/desk.svelte";
  import { prefs } from "../core/prefs.svelte";
  import { slots, sourceViews, type Slot } from "../core/registry";
  import { fail } from "../core/toast.svelte";
  import Button from "../ui/Button.svelte";
  import Lazy from "../ui/Lazy.svelte";
  import Menu, { type Item } from "../ui/Menu.svelte";
  import Split from "../ui/Split.svelte";
  import Tabs from "../ui/Tabs.svelte";
  import { tip } from "../ui/tip";
  let live = $state<Record<string, boolean>>({});
  let menu: Menu;
  let about = $state("");
  let link = $state("");
  let bad = $state(false);
  let seen = $state.raw<Slot>();
  // A drawer (the notes) takes its room from the sources, which stay mounted: a video plays on, a page keeps its scroll.
  const drawer = $derived(slots.find((s) => s.place === "reading" && (s.when?.() ?? true)));
  const beside = $derived(prefs.drawerSide === "right");
  const size = $derived(beside ? "drawerx" : "drawer");
  const start = $derived(beside ? 0.56 : 0.62);
  $effect(() => {
    if (drawer) seen = drawer;
  });
  $effect(() => {
    if (desk.ws?.active) live[desk.ws.active] = true;
  });
  const items = (): Item[] => {
    const s = desk.sources.find((x) => x.id === about);
    return [
      { label: "Close", keys: "Alt+Shift+W", run: () => desk.shut(about) },
      {
        label: "Close others",
        run: () => desk.set({ sources: desk.sources.filter((x) => x.id === about), active: about }),
      },
      ...(s?.url
        ? ([
            "line",
            { label: "Copy address", run: () => void navigator.clipboard.writeText(s.url!) },
            { label: "Open in a browser tab", run: () => void window.open(s.url, "_blank", "noopener") },
          ] as Item[])
        : []),
    ];
  };
  async function submit(e: Event) {
    e.preventDefault();
    if (!link.trim()) return;
    try {
      bad = !(await openLink(link));
      if (!bad) link = "";
      else run("palette.open", link);
    } catch (x) {
      fail(x);
    }
  }
</script>

{#snippet sources()}<section class="pane" aria-label="Sources">
    {#if desk.sources.length}
      <Tabs
        label="Open sources"
        items={desk.sources}
        active={desk.ws!.active}
        onpick={(id) => desk.show(id)}
        onclose={(id) => desk.shut(id)}
        onmove={(id, to) => desk.move(id, to)}
        onmenu={(id, e) => {
          about = id;
          menu.openAt(e.clientX, e.clientY);
        }}
      >
        {#snippet tab(s)}{const v = $derived(sourceViews.get(s.kind))}{#if s.icon}<img
              class="kind"
              src={s.icon}
              alt=""
              width="14"
              height="14"
            />{:else if v}<v.icon size={14} strokeWidth={1.75} class="kind" />{/if}<span
            class="cut"
            {@attach tip(s.title.length > 26 ? s.title : "")}
          >
            {s.title}
          </span>{/snippet}
        {#snippet end()}<Button
            look="quiet"
            size="s"
            icon={Plus}
            label="Open a link"
            keys="Mod+L"
            onclick={() => run("link.open")}
          />{/snippet}
      </Tabs>
      <div class="views">
        {#each desk.sources.filter((s) => live[s.id]) as s (s.id)}{const v = $derived(sourceViews.get(s.kind))}
          <div class={["view", { on: s.id === desk.ws!.active }]} inert={s.id !== desk.ws!.active}>
            {#if v}<Lazy load={v.load} props={{ source: s, active: s.id === desk.ws!.active }} />{/if}
          </div>{/each}
      </div>
    {:else}
      <div class="start">
        <form onsubmit={submit}>
          <Link size={18} strokeWidth={1.75} /><!-- svelte-ignore a11y_autofocus --><input
            autofocus
            bind:value={link}
            placeholder="Paste a link"
            aria-label="A link to open beside your code"
            spellcheck="false"
          /><Button look="path" type="submit" disabled={!link.trim()}>Open</Button>
        </form>
        <p>
          A YouTube video, a course page, an article, a paper, a PDF or a GitHub file. It opens here, beside your code.
        </p>
      </div>
    {/if}
  </section>{/snippet}
{#snippet under()}{#if seen}<Lazy load={seen.load} />{/if}{/snippet}
<Split
  a={sources}
  b={under}
  show={drawer ? "both" : "a"}
  column={!beside}
  at={desk.size(size, start)}
  {start}
  min={beside ? 280 : 130}
  minB={beside ? 260 : 120}
  label="Resize the drawer"
  onchange={(v) => desk.resize(size, v)}
/>
<Menu bind:this={menu} {items} width={210} />

<style>
  .pane {
    display: flex;
    flex-direction: column;
    height: 100%;
    min-width: 0;
    background: var(--surface);
  }
  .views {
    position: relative;
    flex: 1;
    min-height: 0;
  }
  .view {
    position: absolute;
    inset: 0;
    visibility: hidden;
  }
  .on {
    visibility: visible;
  }
  .pane :global(.kind) {
    flex: none;
    color: var(--ink-4);
  }
  .pane :global([aria-selected="true"] .kind) {
    color: var(--path);
  }
  .start {
    flex: 1;
    display: grid;
    place-content: center;
    justify-items: center;
    gap: 14px;
    padding: 24px;
  }
  form {
    display: flex;
    align-items: center;
    gap: 12px;
    width: min(440px, 100%);
    height: 52px;
    padding: 0 10px 0 16px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-4);
    background: var(--bg);
    color: var(--ink-3);
    transition: border-color var(--fast);
  }
  form:focus-within {
    border-color: var(--path-mid);
  }
  input {
    flex: 1;
    min-width: 0;
    height: 100%;
    border: 0;
    background: none;
    outline: none;
    color: var(--ink);
    font: 400 15px var(--sans);
  }
  input::placeholder {
    color: var(--ink-4);
  }
  p {
    max-width: 380px;
    text-align: center;
    color: var(--ink-4);
  }
</style>

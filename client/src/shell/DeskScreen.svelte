<script lang="ts">
  import { tick } from "svelte";
  import { can, command } from "../core/commands.svelte";
  import { desk } from "../core/desk.svelte";
  import { prefs } from "../core/prefs.svelte";
  import { slots } from "../core/registry";
  import { route } from "../core/router.svelte";
  import Ide from "../ide/Ide.svelte";
  import { ide } from "../ide/ide.svelte";
  import Lazy from "../ui/Lazy.svelte";
  import Split from "../ui/Split.svelte";
  import SourcePane from "./SourcePane.svelte";
  $effect(() => {
    if (route.view === "w" && route.id) void desk.open(route.id);
  });
  $effect(() => () => void desk.close());
  const rail = $derived(slots.filter((s) => s.place === "rail" && (s.when?.() ?? true)));
  const wide = $derived(rail.length > 0 && desk.ws?.sizes.rail !== 0);
  const next = (d: number) => {
    const i = desk.sources.findIndex((s) => s.id === desk.ws?.active);
    const n = desk.sources[(i + d + desk.sources.length) % desk.sources.length];
    if (n) desk.show(n.id);
  };
  let work = $state<HTMLElement>();
  /** The keyboard goes from one half to the other. Whatever is open there takes it, or else its tab has it. */
  async function cross() {
    const inCode = () => !!document.activeElement?.closest(".ide");
    const back = inCode();
    if (desk.ws!.view === (back ? "code" : "read")) {
      desk.setView("both");
      await tick(); // what is not to be seen takes no keys
    }
    if (back) desk.call();
    else ide.editor?.focus();
    await tick();
    if (inCode() !== back) return;
    const first = (what: string) => work?.querySelector<HTMLElement>(what);
    const to = back
      ? (first(".views > :not([inert]) :is([tabindex='0'], [contenteditable='true'])") ??
        first("[role='tab'][aria-selected='true'], input"))
      : first(".ide :is([role='tab'][aria-selected='true'], button)");
    to?.focus();
  }
  $effect(() =>
    command(
      {
        id: "view.read",
        title: "Show only what I am reading",
        group: "View",
        keys: "Alt+1",
        when: () => !!desk.ws,
        run: () => desk.setView("read"),
      },
      {
        id: "view.both",
        title: "Show both",
        group: "View",
        keys: "Alt+2",
        when: () => !!desk.ws,
        run: () => desk.setView("both"),
      },
      {
        id: "view.code",
        title: "Show only the code",
        group: "View",
        keys: "Alt+3",
        when: () => !!desk.ws,
        run: () => desk.setView("code"),
      },
      {
        id: "source.next",
        title: "Next source",
        group: "View",
        keys: "Alt+]",
        when: () => desk.sources.length > 1,
        run: () => next(1),
      },
      {
        id: "source.prev",
        title: "Previous source",
        group: "View",
        keys: "Alt+[",
        when: () => desk.sources.length > 1,
        run: () => next(-1),
      },
      {
        id: "view.other",
        title: "Go between what you read and the code",
        group: "View",
        keys: "F6",
        last: true, // a program that is being debugged is paused with it
        when: () => !!desk.ws && !can("source.focus"), // the page of a site is a window of its own, and has its own way
        run: cross,
      },
      {
        id: "source.close",
        title: "Close this source",
        group: "View",
        keys: "Alt+Shift+W",
        when: () => !!desk.source,
        run: () => desk.shut(desk.source!.id),
      },
      {
        id: "rail.toggle",
        title: "Show or hide the outline",
        group: "View",
        keys: "Alt+0",
        when: () => rail.length > 0,
        run: () => desk.resize("rail", desk.ws?.sizes.rail === 0 ? 1 : 0),
      },
    ),
  );
</script>

{#key desk.ws?.id}{#if desk.ws}
    <h1 class="sr">{desk.ws.name}</h1>
    <div class={["desk", { wide }]}>
      {#if wide}<nav class="rail" aria-label="Outline">
          {#each rail as s (s.id)}<Lazy load={s.load} />{/each}
        </nav>{/if}
      <div
        class="work"
        bind:this={work}
        onfocusin={(e) => desk.at((e.target as HTMLElement).closest(".ide") ? "code" : "read")}
      >
        <Split
          show={desk.ws.view === "both" ? "both" : desk.ws.view === "read" ? "a" : "b"}
          at={desk.size("read", 0.46)}
          start={0.46}
          min={320}
          minB={380}
          label="Resize the two sides"
          onchange={(v) => desk.resize("read", v)}
        >
          {#snippet a()}<SourcePane />{/snippet}{#snippet b()}<Ide />{/snippet}
        </Split>
      </div>
    </div>
  {/if}{/key}

<style>
  .desk {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    height: 100%;
  }
  .wide {
    grid-template-columns: clamp(208px, 18vw, 264px) minmax(0, 1fr);
  }
  .rail {
    min-width: 0;
    overflow: auto;
    border-right: 1px solid var(--line);
    background: var(--bg);
  }
  .work {
    min-width: 0;
    min-height: 0;
  }
</style>

<script lang="ts">
  // The learning side: whatever you are learning from, in tabs. Open ones stay alive, so a video keeps its place and a page its scroll.
  import { SquareSplitHorizontal, Link, Plus } from "@lucide/svelte";
  import { command, run } from "../core/commands.svelte";
  import { desk, listed, openLink } from "../core/desk.svelte";
  import { prefs } from "../core/prefs.svelte";
  import { finders, slots, sourceViews, type Found, type Slot } from "../core/registry";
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
  const guides = $derived(slots.filter((s) => s.place === "guide" && (s.when?.() ?? true)));
  const offers = $derived(slots.filter((s) => s.place === "empty" && (s.when?.() ?? true)));
  const beside = $derived(prefs.drawerSide === "right");
  const size = $derived(beside ? "drawerx" : "drawer");
  const start = $derived(beside ? 0.56 : 0.62);
  const STATUS = 24; // the status bar under the editor, which the reading side does not have
  $effect(() => {
    if (drawer) seen = drawer;
  });
  $effect(() => {
    if (desk.ws?.active) live[desk.ws.active] = true;
    for (const s of desk.pair ?? []) live[s.id] = true;
  });
  const items = (): Item[] => {
    const s = desk.sources.find((x) => x.id === about);
    return [
      ...(desk.pair
        ? [{ label: "One at a time", keys: "Alt+4", run: single }]
        : desk.ws?.active !== about
          ? [{ label: "Show it beside this one", run: () => desk.beside(about) }]
          : desk.sources.length > 1
            ? [{ label: "Two beside each other", keys: "Alt+4", run: two }]
            : []),
      "line",
      { label: "Close", keys: "Alt+Shift+W", run: () => desk.shut(about) },
      {
        label: "Close others",
        run: () => desk.set({ sources: desk.sources.filter((x) => x.id === about), active: about }),
      },
      ...(s?.url
        ? ([
            "line",
            { label: "Copy address", run: () => void navigator.clipboard.writeText(s.url!) },
            { label: "Open in your browser", run: () => void window.open(s.url, "_blank", "noopener") },
          ] as Item[])
        : []),
    ];
  };
  // Two beside each other, or one above the other where there is little room.
  const single = () => desk.set({ pair: null });
  function two() {
    if (desk.pair) return single();
    if (desk.beside() === false) run("link.open");
  }
  $effect(() =>
    command({
      id: "source.pair",
      title: "Two sources beside each other, or one",
      group: "Sources",
      also: "split side by side compare two pages",
      keys: "Alt+4",
      icon: SquareSplitHorizontal,
      when: () => !!desk.source,
      run: two,
    }),
  );
  let w = $state(0);
  let h = $state(0);
  let views = $state<HTMLElement>();
  const stacked = $derived(w < 760);
  const share = $derived(desk.size(stacked ? "pairx" : "pair", 0.5));
  let dragging = $state(false);
  let held = $state<number>();
  const cut = $derived(held ?? share);
  const side = (id: string) => (!desk.pair ? "" : desk.pair[0].id === id ? "one" : desk.pair[1].id === id ? "two" : "");
  const within = (n: number) => Math.max(0.2, Math.min(0.8, n));
  const keep = (n: number) => desk.resize(stacked ? "pairx" : "pair", within(n));
  function drag(e: PointerEvent) {
    const r = views!.getBoundingClientRect();
    held = within(stacked ? (e.clientY - r.top) / r.height : (e.clientX - r.left) / r.width);
  }
  function nudge(e: KeyboardEvent) {
    const d = { ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1 }[e.key];
    if (!d) return;
    e.preventDefault();
    keep(share + (d * 24) / (stacked ? h : w));
  }
  /** Whoever works in one of the two has it in front: the keys mean that one. */
  const take = (id: string) => {
    // One that has only just gone may still hear of the focus that it had.
    if (desk.pair && desk.ws!.active !== id && desk.seen(id)) desk.show(id);
  };
  // A workspace with a name and nothing to read yet: lessons called like it, from the reader's own library.
  let ideas = $state.raw<Found[]>([]);
  const name = $derived(desk.ws && !desk.sources.length ? desk.ws.name : "");
  $effect(() => {
    ideas = [];
    const words = (name.toLowerCase().match(/[\p{L}\d+#]{3,}/gu) ?? []).map((w) => w.replace(/s$/, ""));
    const lessons = finders.find((f) => f.id === "lessons");
    if (!lessons || !words.length) return;
    const stop = new AbortController();
    void Promise.resolve(lessons.find(name, stop.signal)).then(
      (l) => {
        if (stop.signal.aborted) return;
        const share = (x: Found) => words.filter((w) => new RegExp("\\b" + RegExp.escape(w), "i").test(x.title)).length;
        ideas = l.filter(share).sort((a, b) => share(b) - share(a));
      },
      () => {},
    );
    return () => stop.abort();
  });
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
        also={desk.pair?.find((s) => s.id !== desk.ws!.active)?.id}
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
            icon={SquareSplitHorizontal}
            label={desk.pair ? "One at a time" : "Two beside each other"}
            keys="Alt+4"
            pressed={!!desk.pair || undefined}
            onclick={two}
          /><Button
            look="quiet"
            size="s"
            icon={Plus}
            label="Open a link"
            keys="Mod+L"
            onclick={() => run("link.open")}
          />{/snippet}
      </Tabs>
      {#each guides as s (s.id)}<Lazy load={s.load} />{/each}
      <div
        class={["views", { stacked, dragging, paired: !!desk.pair }]}
        style:--cut="{cut * 100}%"
        bind:this={views}
        bind:clientWidth={w}
        bind:clientHeight={h}
      >
        {#each desk.sources.filter((s) => live[s.id]) as s (s.id)}{const v = $derived(sourceViews.get(s.kind))}
          <!-- svelte-ignore a11y_no_static_element_interactions -->
          <div
            class={["view", side(s.id), { on: desk.seen(s.id), front: s.id === desk.ws!.active }]}
            inert={!desk.seen(s.id)}
            onpointerdowncapture={() => take(s.id)}
            onfocusin={() => take(s.id)}
          >
            {#if v}<Lazy
                load={v.load}
                props={{ source: s, active: s.id === desk.ws!.active, visible: desk.seen(s.id) }}
              />{/if}
          </div>{/each}
        {#if desk.pair}<!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
          <div
            class="edge"
            role="separator"
            aria-label="Resize the two"
            aria-orientation={stacked ? "horizontal" : "vertical"}
            aria-valuenow={Math.round(cut * 100)}
            tabindex="0"
            onkeydown={nudge}
            ondblclick={() => keep(0.5)}
            onmousedown={(e) => e.preventDefault()}
            onpointerdown={(e) => {
              if (e.button) return;
              e.currentTarget.setPointerCapture(e.pointerId);
              dragging = true;
              document.documentElement.dataset.dragging = "1";
            }}
            onpointermove={(e) => dragging && drag(e)}
            onlostpointercapture={() => {
              dragging = false;
              delete document.documentElement.dataset.dragging;
              if (held) keep(held);
              held = undefined;
            }}
          ></div>{/if}
      </div>
    {:else}
      <div class="top"></div>
      <div class="start">
        <form class="field big" onsubmit={submit}>
          <Link size={18} strokeWidth={1.75} /><!-- svelte-ignore a11y_autofocus --><input
            autofocus={desk.ws?.side !== "code"}
            bind:value={link}
            onpaste={listed((t) => (link = t))}
            placeholder="Paste a link, or several"
            aria-label="A link to open beside your code"
            spellcheck="false"
          /><Button look="path" type="submit" disabled={!link.trim()}>Open</Button>
        </form>
        <div class="under">
          <p>
            A YouTube video, a course page, an article, a paper, a PDF or a GitHub file. It opens here, beside your
            code.
          </p>
          {#each offers as s (s.id)}<Lazy load={s.load} />{/each}{#if ideas.length}<section
              aria-label="From your lessons"
            >
              <h2 class="label">Or from your lessons</h2>
              <ul>
                {#each ideas as x (x.title + x.note)}<li data-path={x.path}>
                    <button class="entry" onclick={() => void Promise.resolve(x.run()).catch(fail)}>
                      {#if x.icon}<x.icon size={16} strokeWidth={1.75} />{/if}<b class="cut">{x.title}</b><small
                        class="cut"
                      >
                        {x.note}
                      </small>
                    </button>
                  </li>{/each}
              </ul>
            </section>{/if}
        </div>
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
  less={beside ? 0 : STATUS}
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
  .one {
    right: calc(100% - var(--cut));
  }
  .two {
    left: calc(var(--cut) + 1px);
  }
  .stacked .one {
    right: 0;
    bottom: calc(100% - var(--cut));
  }
  .stacked .two {
    left: 0;
    top: calc(var(--cut) + 1px);
  }
  /* The one that the keys mean has the line of its path above it. */
  .paired .front::after {
    content: "";
    position: absolute;
    z-index: 6;
    inset: 0 0 auto;
    height: 2px;
    background: var(--path);
    pointer-events: none;
  }
  .edge {
    position: absolute;
    z-index: 7;
    top: 0;
    bottom: 0;
    left: calc(var(--cut) - 4px);
    width: 9px;
    cursor: col-resize;
    touch-action: none;
    outline: none;
  }
  .edge::before {
    content: "";
    position: absolute;
    inset: 0 4px;
    background: var(--line-2);
  }
  .edge:hover::before,
  .edge:focus-visible::before,
  .dragging .edge::before {
    background: var(--path);
  }
  .stacked .edge {
    top: calc(var(--cut) - 4px);
    bottom: auto;
    left: 0;
    width: 100%;
    height: 9px;
    cursor: row-resize;
  }
  .stacked .edge::before {
    inset: 4px 0;
  }
  .pane :global(.kind) {
    flex: none;
    color: var(--ink-4);
  }
  .pane :global([aria-selected="true"] .kind) {
    color: var(--path);
  }
  /* The line under the tabs goes on where there are none yet. */
  .top {
    flex: none;
    height: var(--h-tabs);
    border-bottom: 1px solid var(--line);
    background: var(--bg);
  }
  /* The box stands in the middle whatever there is to say under it, on one line with the languages of the editor. */
  .start {
    flex: 1;
    display: grid;
    grid-template: 1fr auto 1.15fr / minmax(0, 440px);
    justify-content: center;
    gap: 14px;
    min-height: 0;
    overflow: auto;
    padding: 0 24px;
    margin-bottom: var(--h-status);
  }
  .start form {
    grid-row: 2;
    height: 52px;
    padding: 0 10px 0 16px;
  }
  .under {
    grid-row: 3;
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    align-content: start;
    gap: 34px;
    padding-bottom: 24px;
  }
  section h2 {
    margin-bottom: 6px;
  }
  li b {
    flex: 0 1 auto;
  }
  li small {
    flex: 1 1 80px;
    text-align: right;
  }
  p {
    max-width: 380px;
    margin: 0 auto;
    text-align: center;
    text-wrap: balance;
    color: var(--ink-4);
  }
</style>

<script lang="ts">
  // The learning side: whatever you are learning from, in tabs. Open ones stay alive, so a video keeps its place and a page its scroll.
  import { Link, Plus } from "@lucide/svelte";
  import { run } from "../core/commands.svelte";
  import { desk, openLink } from "../core/desk.svelte";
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
            { label: "Open in your browser", run: () => void window.open(s.url, "_blank", "noopener") },
          ] as Item[])
        : []),
    ];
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
      {#each guides as s (s.id)}<Lazy load={s.load} />{/each}
      <div class="views">
        {#each desk.sources.filter((s) => live[s.id]) as s (s.id)}{const v = $derived(sourceViews.get(s.kind))}
          <div class={["view", { on: s.id === desk.ws!.active }]} inert={s.id !== desk.ws!.active}>
            {#if v}<Lazy load={v.load} props={{ source: s, active: s.id === desk.ws!.active }} />{/if}
          </div>{/each}
      </div>
    {:else}
      <div class="top"></div>
      <div class="start">
        <form class="field big" onsubmit={submit}>
          <Link size={18} strokeWidth={1.75} /><!-- svelte-ignore a11y_autofocus --><input
            autofocus={desk.ws?.side !== "code"}
            bind:value={link}
            placeholder="Paste a link"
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

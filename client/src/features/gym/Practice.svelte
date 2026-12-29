<script lang="ts">
  // "#/practice": all there is to practice in one place. What was begun, something for now, and every set at its station, to be found by
  // a word, by its kind and by how hard it is. The arrows walk through it, and what is typed looks for something.
  import {
    Bug,
    Check,
    ChevronDown,
    ChevronRight,
    Circle,
    CodeXml,
    Dices,
    FlaskConical,
    Hammer,
    Search,
  } from "@lucide/svelte";
  import type { Hunt } from "../../../../shared/hunts";
  import { loadProgress, mark, progress, roadmap, standingOf } from "../../core/atlas.svelte";
  import { api } from "../../core/api";
  import { prefs, setPref } from "../../core/prefs.svelte";
  import { route } from "../../core/router.svelte";
  import { fail } from "../../core/toast.svelte";
  import { ago } from "../../ui/ago";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import Choice from "../../ui/Choice.svelte";
  import Menu from "../../ui/Menu.svelte";
  import { quick } from "../../ui/quick";
  import { hunts, openHunt } from "../hunt/hunts.svelte";
  import Station from "../topic/Station.svelte";
  import { doneIn, gym, isMade, levels, nextIn, openedAt, type Item, type Set } from "./gym.svelte";
  import Mistakes from "./Mistakes.svelte";
  void roadmap.load();
  void loadProgress();
  void hunts.load();
  let q = $state(route.query.get("q") ?? "");
  let kind = $state<"all" | "lab" | "set" | "project" | "mistake">(route.query.get("kind") === "lab" ? "lab" : "all");
  let level = $state("");
  /** Only what is still to be solved. */
  const open_ = $derived(!!prefs.practiceOpen);
  let box = $state<HTMLInputElement>();
  let page = $state<HTMLElement>();
  const kinds = $derived([
    { value: "all", label: "All" },
    ...(gym.labs.length ? [{ value: "lab", label: "Labs" } as const] : []),
    { value: "set", label: "Problems" },
    { value: "project", label: "Projects" },
    { value: "mistake", label: "Mistakes" },
  ] as const);
  const hard = () =>
    ["", ...levels].map((l) => ({ label: l || "Any level", checked: l === level, run: () => void (level = l) }));
  const text = $derived(q.trim());
  const fits = (s: Set) =>
    (kind === "all" || (kind === "lab" ? !!s.labs : !s.labs && (kind === "project") === s.project)) &&
    kind !== "mistake" &&
    s.items.some(wanted);
  const wanted = (x: Item) => (!level || x.level === level) && !(open_ && isMade(x));

  // The stations, line by line, each with its sets.
  const lines = $derived.by(() => {
    const a = roadmap.atlas;
    if (!a) return [];
    const seen = new globalThis.Set<string>();
    return a.paths.flatMap((p) => {
      const at = p.topics.flatMap((id) => {
        const sets = (gym.stations.get(id) ?? []).filter(fits);
        if (seen.has(id) || !(sets.length || (kind === "mistake" && gym.stations.has(id)))) return [];
        seen.add(id);
        return [{ topic: a.topics[id], sets }];
      });
      return at.length ? [{ path: p, at }] : [];
    });
  });
  // The station where the reader is lies open. They decide about the others.
  let folds = $state<Record<string, boolean>>({});
  const near = $derived(gym.next?.set.topic.id ?? "");
  const isOpen = (id: string) => folds[id] ?? false;

  /** What is found by a word: the sets that are called so, and single problems. */
  const found = $derived.by(() => {
    if (!text || kind === "mistake") return { sets: [], items: [] };
    const asked = text.toLowerCase().split(/\s+/);
    const plain = (s: string) => " " + s.toLowerCase().replace(/[^\p{L}\p{N}+#]+/gu, " ");
    /** Every word has to be there, in its name or around it. What begins with one of them is closer than what has it inside. */
    const score = (name: string, more: string) => {
      const own = plain(name);
      const all = own + plain(more);
      if (!asked.every((w) => all.includes(w))) return 0;
      return 1 + asked.filter((w) => own.includes(" " + w)).length * 2 + (own.startsWith(" " + asked[0]) ? 1 : 0) - own.length / 200; // prettier-ignore
    };
    const best = <T,>(l: T[], name: (x: T) => [string, string], most: number) =>
      l
        .map((x) => ({ x, n: score(...name(x)) }))
        .filter((y) => y.n > 0)
        .sort((a, b) => b.n - a.n)
        .slice(0, most)
        .map((y) => y.x);
    const all = [...gym.labs, ...gym.sets].filter(fits);
    return {
      sets: best(all, (s) => [s.title, s.topic.title], 12),
      items: best(
        all.flatMap((s) => s.items).filter(wanted),
        (x) => [x.title, `${x.name ?? ""} ${x.set.title} ${x.set.topic.title}`],
        24,
      ),
    };
  });
  let mistakes = $state.raw<Hunt[]>([]);
  $effect(() => {
    const t = text;
    mistakes = [];
    if (!t || !(kind === "all" || kind === "mistake")) return;
    const stop = new AbortController();
    const late = setTimeout(
      () =>
        void api.get<Hunt[]>("/hunts/find?q=" + encodeURIComponent(t), { signal: stop.signal }).then(
          (l) => (mistakes = l.slice(0, kind === "mistake" ? 30 : 4)),
          () => {},
        ),
      150,
    );
    return () => (clearTimeout(late), stop.abort());
  });
  const nothing = $derived(!!text && !found.sets.length && !found.items.length && !mistakes.length);
  const surprise = () => {
    if (kind === "mistake") return hunts.today && void openHunt(hunts.today.hunt.id);
    const x = gym.any(level);
    if (x) void gym.open(x);
  };
  const open = (x: Item) => void gym.open(x);
  const tick = (x: Item) => mark(x.ref, isMade(x) ? { done: false, passed: false } : { done: true });
  const when = (x: Item) => ago(openedAt(x));
  $effect(() => box?.focus({ preventScroll: true }));
  // What is wanted can be typed at once, wherever the arrows are.
  function stray(e: KeyboardEvent) {
    if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || document.querySelector("dialog[open]")) return;
    if (document.activeElement !== box && /^\S$/.test(e.key)) box?.focus();
  }
  function key(e: KeyboardEvent) {
    if (e.key === "Escape" && q) {
      q = "";
      e.stopPropagation();
      box?.focus();
    }
  }
</script>

<svelte:window onkeydown={stray} />
{#snippet one(x: Item, note: string)}{const done = $derived(isMade(x))}
  <div class={["row", { done }]} data-path={x.set.topic.paths[0]}>
    <button class="entry" data-walk onclick={() => open(x)}>
      {#if x.kind === "lab"}<FlaskConical size={16} strokeWidth={1.75} />{:else if x.kind === "problem"}<CodeXml
          size={16}
          strokeWidth={1.75}
        />{:else}<Hammer size={16} strokeWidth={1.75} />{/if}{#if x.name}<span class="name">
          {x.name.replace("Capstone ", "")}
        </span>{/if}<b class="cut">{x.title}</b><small class="cut">{note}</small>{#if x.level}<small class="level">
          {x.level}
        </small>{/if}
    </button><button
      class="tick"
      tabindex="-1"
      aria-pressed={done}
      aria-label={done ? `Not done: ${x.title}` : `Done: ${x.title}`}
      onclick={() => tick(x)}
    >
      {#if done}<Check size={14} strokeWidth={2.25} />{:else}<Circle size={13} strokeWidth={1.75} />{/if}
    </button>
  </div>{/snippet}
{#snippet set(s: Set, at = "")}{const n = $derived(doneIn(s)),
    next = $derived(nextIn(s)),
    wide = $derived(isOpen(s.id))}
  <div class="set" data-path={s.topic.paths[0]}>
    <button
      class="chev"
      tabindex="-1"
      aria-label={wide ? `Fold ${s.title}` : `Unfold ${s.title}`}
      onclick={() => (folds[s.id] = !wide)}
    >
      <ChevronRight size={14} strokeWidth={1.75} class={wide ? "down" : ""} />
    </button><button
      class="entry"
      data-walk
      aria-expanded={wide}
      onclick={() => open(next ?? s.items[0])}
      onkeydown={(e) => {
        if (e.key === "ArrowRight" ? !wide : e.key === "ArrowLeft" && wide) {
          folds[s.id] = !wide;
          e.preventDefault();
        }
      }}
    >
      {#if s.labs}<FlaskConical size={16} strokeWidth={1.75} />{:else if s.project}<Hammer
          size={16}
          strokeWidth={1.75}
        />{:else}<CodeXml size={16} strokeWidth={1.75} />{/if}<b class="cut">
        {s.title}
      </b><small class="cut">{at || (next ? next.title : "All done")}</small><span class="num">
        {n ? `${n} of ` : ""}{s.items.length}
      </span>
    </button>
  </div>
  {#if wide}<div class="in">
      {#each s.items.filter(wanted) as x (x.ref)}{@render one(x, "")}{/each}
    </div>{/if}{/snippet}

<!-- svelte-ignore a11y_no_static_element_interactions -->
<div class="page" bind:this={page} onkeydown={key} {@attach quick()}>
  <article>
    <header>
      <h1>Practice</h1>
      {#if gym.size}<p class="scope">
          {gym.size.toLocaleString("en")} things to solve and build, at the stations of the map{gym.done
            ? `. You have done ${gym.done.toLocaleString("en")} of them.`
            : "."}
        </p>{/if}
    </header>
    {#if roadmap.error}<Blank alert title="The exercises did not load">
        {roadmap.error}{#snippet action()}<Button onclick={() => void roadmap.load()}>Try again</Button>{/snippet}
      </Blank>
    {:else if gym.size}
      <div class="find">
        <label class="field big">
          <Search size={16} strokeWidth={1.75} /><input
            bind:this={box}
            bind:value={q}
            data-walk
            placeholder="A word, a station or the name of a problem"
            aria-label="Find something to practice"
            spellcheck="false"
            autocomplete="off"
          />
        </label>
        <div class="how">
          <Choice label="What" options={kinds} value={kind} onpick={(v) => (kind = v)} />
          {#if kind === "all" || kind === "set"}<Menu items={hard} width={170}>
              {#snippet button({ toggle })}<Button look={level ? "line" : "quiet"} onclick={toggle}>
                  {level || "Any level"}<ChevronDown size={13} strokeWidth={1.75} />
                </Button>{/snippet}
            </Menu>{/if}
          {#if gym.done && kind !== "mistake"}<Button
              look="quiet"
              pressed={open_}
              about="Leave out what you have solved"
              onclick={() => setPref("practiceOpen", !open_)}
            >
              Only open ones
            </Button>{/if}
          <Button icon={Dices} label="One that you have not solved" keys="Alt+Shift+S" onclick={surprise}>
            Surprise me
          </Button>
        </div>
      </div>
      {#if text}
        {#if found.sets.length}<section aria-label="Sets">
            <h2 class="label">Sets and projects</h2>
            {#each found.sets as s (s.id)}{@render set(s, s.labs ? "Labs" : s.topic.title)}{/each}
          </section>{/if}
        {#if found.items.length}<section aria-label="Problems">
            <h2 class="label">Problems and steps</h2>
            {#each found.items as x (x.ref)}{@render one(x, x.set.labs ? x.set.title : x.set.topic.title)}{/each}
          </section>{/if}
        {#if mistakes.length}<section aria-label="Find the mistake">
            <h2 class="label">Find the mistake</h2>
            {#each mistakes as h (h.id)}<button class="entry" data-walk onclick={() => openHunt(h.id)}>
                <Bug size={16} strokeWidth={1.75} /><b class="cut">{h.title}</b>{#if h.state === "found"}<small>
                    Found
                  </small>{/if}
              </button>{/each}
          </section>{/if}
        {#if nothing}<p class="none">Nothing here is called “{text}”.</p>{/if}
      {:else}
        {#if kind !== "mistake"}
          {#if gym.begun.length}<section aria-label="Go on with">
              <h2 class="label">Go on with</h2>
              {#each gym.begun.slice(0, 4) as x (x.ref)}<div data-quick>
                  {@render one(x, `${x.set.title}, ${when(x)}`)}
                </div>{/each}
            </section>{/if}
          {#if gym.next && !(gym.begun[0] === gym.next)}<section aria-label="Next">
              <h2 class="label">For now</h2>
              <div data-quick>{@render one(gym.next, `${gym.next.set.title}, ${gym.next.set.topic.title}`)}</div>
              {#if hunts.today && hunts.today.hunt.state !== "found"}<div data-quick>
                  <button class="entry" data-walk onclick={() => openHunt(hunts.today!.hunt.id)}>
                    <Bug size={16} strokeWidth={1.75} /><span class="cut">
                      <b>Find the mistake:</b>
                      {hunts.today.hunt.title}
                    </span><small>Today</small>
                  </button>
                </div>{/if}
            </section>{/if}
        {/if}
        {#if gym.labs.length && (kind === "all" || kind === "lab")}<section aria-label="Labs">
            <h2 class="label">Labs of your courses</h2>
            {#each gym.labs as s (s.id)}{@render set(s)}{/each}
          </section>{/if}
        {#each lines as l (l.path.id)}<section aria-label={l.path.name} data-path={l.path.id}>
            <h2 class="line"><span class="sign small">{l.path.code}</span>{l.path.name}</h2>
            {#each l.at as t (t.topic.id)}{const all = $derived(t.sets.flatMap((s) => s.items)),
                n = $derived(all.filter(isMade).length),
                wide = $derived(folds[t.topic.id] ?? t.topic.id === near)}
              <button
                class={["entry", "station", { wide }]}
                data-walk
                aria-expanded={wide}
                onclick={() => (folds[t.topic.id] = !wide)}
                onkeydown={(e) => {
                  if (e.key === "ArrowRight" ? !wide : e.key === "ArrowLeft" && wide) {
                    folds[t.topic.id] = !wide;
                    e.preventDefault();
                  }
                }}
              >
                <Station state={standingOf(t.topic.id).state} size={16} ground="var(--bg)" /><b class="cut">
                  {t.topic.title}
                </b>{#if all.length}<span class="num">
                    {n ? `${n} of ` : ""}{all.length}
                  </span>{/if}<ChevronRight size={14} strokeWidth={1.75} class={wide ? "down" : ""} />
              </button>
              {#if wide}<div class="sets">
                  {#each t.sets as s (s.id)}{@render set(s)}{/each}
                  {#if kind === "all" || kind === "mistake"}<Mistakes topic={t.topic} />{/if}
                </div>{/if}{/each}
          </section>{/each}
      {/if}
    {:else if roadmap.atlas}<Blank title="Nothing to practice yet">
        The exercises are fetched the first time ocsr runs, and stand here as soon as they have arrived.
      </Blank>{/if}
  </article>
</div>

<style>
  .name {
    flex: none;
    color: var(--path);
    font: 500 12.5px/1.4 var(--mono);
  }
  .page {
    height: 100%;
    overflow: hidden auto;
    container-type: inline-size;
  }
  article {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: 30px;
    max-width: 760px;
    margin: 0 auto;
    padding: 44px 36px 96px;
  }
  h1 {
    font: var(--t-title);
    letter-spacing: -0.026em;
  }
  .scope {
    margin-top: 8px;
    color: var(--ink-3);
    font: 400 14px/1.55 var(--sans);
  }
  .find {
    display: grid;
    gap: 12px;
  }
  .how {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
  }
  .how > :global(.b:last-child) {
    margin-left: auto;
  }
  h2.label {
    margin-bottom: 6px;
  }
  .line {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 6px;
    color: var(--ink);
    font: 600 15px/1.4 var(--sans);
    letter-spacing: -0.012em;
  }
  .station > :global(svg:last-child),
  .chev :global(svg) {
    margin: 0;
    transition: rotate var(--fast);
  }
  .page :global(.down) {
    rotate: 90deg;
  }
  .entry .num {
    flex: none;
    margin-left: auto;
    white-space: nowrap;
  }
  .station {
    color: var(--ink-2);
  }
  .sets {
    padding: 0 0 12px 26px;
  }
  .set,
  .row {
    position: relative;
    display: flex;
    align-items: center;
    margin: 0 -10px;
  }
  .set .entry,
  .row .entry {
    flex: 1;
    min-width: 0;
    width: auto;
    height: 36px;
    margin: 0;
  }
  .row .entry {
    padding-right: 40px;
  }
  .set b,
  .row b {
    flex: 0 1 auto;
    min-width: 0;
  }
  .set small:not(:last-child),
  .row small.cut {
    flex: 0 9 auto;
    min-width: 0;
    margin-left: 0;
  }
  .row .level {
    margin-left: auto;
  }
  .chev {
    display: grid;
    place-items: center;
    flex: none;
    width: 24px;
    height: 32px;
    border-radius: var(--r-2);
    color: var(--ink-4);
  }
  .chev:hover {
    color: var(--ink);
  }
  .in {
    padding: 0 0 8px 24px;
  }
  .tick {
    position: absolute;
    right: 4px;
    display: grid;
    place-items: center;
    width: 32px;
    height: 32px;
    border-radius: var(--r-2);
    color: var(--ink-4);
  }
  .tick:hover {
    color: var(--ink);
  }
  .done .tick {
    color: var(--path);
  }
  .done b {
    color: var(--ink-3);
    font-weight: 450;
  }
  .none {
    color: var(--ink-3);
    font: 400 14px/1.5 var(--sans);
  }
  @container (width < 560px) {
    article {
      gap: 24px;
      padding: 24px 18px 60px;
    }
    .sets {
      padding-left: 0;
    }
    .row small.cut {
      display: none;
    }
  }
</style>

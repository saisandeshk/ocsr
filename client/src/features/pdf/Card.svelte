<script lang="ts">
  // What a sentence points to, beside the sentence: the papers it cites, a figure, a theorem, a footnote. For an entry of the
  // bibliography, the places that cite it. It never lies over the sentence that it belongs to.
  import { Hand, Pin } from "@lucide/svelte";
  import { untrack } from "svelte";
  import type { Entry } from "../../../../shared/papers";
  import { can } from "../../core/commands.svelte";
  import { desk } from "../../core/desk.svelte";
  import { emit } from "../../core/events.svelte";
  import { toast } from "../../core/toast.svelte";
  import Button from "../../ui/Button.svelte";
  import Cut from "./Cut.svelte";
  import type { Place, Spot } from "./pointing.svelte";
  import type { Reading } from "./reading.svelte";
  let { r }: { r: Reading } = $props();
  const p = $derived(r.pointing);
  const open = $derived(p.open!);
  const { spot, page, box } = $derived(open);
  const paper = $derived(p.paper!);
  const thing = $derived(spot.thing === undefined ? null : paper.things[spot.thing]);
  const cites = $derived(spot.entry === undefined ? (spot.cites ?? []) : [spot.entry]);

  /* ── Where it stands ─────────────────────────────────────────────────────── */

  let el = $state<HTMLElement>();
  let at = $state({ x: 0, y: 0, w: 380, most: 400, cut: 0, there: false });
  type Room = { side: "below" | "above" | "right" | "left"; w: number; h: number };
  /** The lines of the sentence in the column of the words, on the pages as they are laid out. */
  function lines(s: Spot) {
    const b = r.box(page)!;
    const of = (a: number, z: number) =>
      r.rects(page, [page, a], [page, z]).map((q) => ({
        x0: b.x + q.x * b.w,
        x1: b.x + (q.x + q.w) * b.w,
        y0: b.y + q.y * b.h,
        y1: b.y + (q.y + q.h) * b.h,
      }));
    const words = of(s.at, s.end);
    const [w] = words;
    const near = of(...p.sentence(page, s)).filter((q) => q.x0 < w.x1 && q.x1 > w.x0 - 40);
    return { words, all: near.length ? near : words };
  }
  $effect(() => {
    if (!el || !r.box(page) || !r.shape(page)) return;
    void r.layout;
    const [s, b] = [spot, box];
    untrack(() => place(s, b));
  });
  $effect(() => {
    if (!el) return;
    // What stands in it gets its height a moment later.
    const see = new ResizeObserver(() => untrack(() => settle()));
    see.observe(el);
    p.card = el;
    return () => {
      see.disconnect();
      p.card = null;
    };
  });
  let where: { side: Room["side"]; x: number; y0: number; y1: number; x0: number; x1: number };
  const inside = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
  function place(s: Spot, b: typeof box) {
    const { words, all } = lines(s);
    if (!words.length) return;
    const [X0, X1, Y0, Y1] = [r.left + 8, r.left + r.w - 8, r.top + 8, r.top + r.h - 8];
    const around = (l: typeof all) => ({
      x0: Math.min(...l.map((q) => q.x0)),
      x1: Math.max(...l.map((q) => q.x1)),
      y0: inside(Math.min(...l.map((q) => q.y0)), Y0, Y1),
      y1: inside(Math.max(...l.map((q) => q.y1)), Y0, Y1),
    });
    const rooms = (q: ReturnType<typeof around>): Room[] => [
      { side: "below", w: X1 - X0, h: Y1 - q.y1 - 8 },
      { side: "above", w: X1 - X0, h: q.y0 - 8 - Y0 },
      { side: "right", w: X1 - q.x1 - 12, h: Y1 - Y0 },
      { side: "left", w: q.x0 - 12 - X0, h: Y1 - Y0 },
    ];
    /** How large the picture can be in a room, or how much of the words fits into it. */
    const scale = r.box(page)!.scale;
    const [bw, bh] = b ? [b[2] - b[0], b[3] - b[1]] : [0, 0];
    const need = Math.min(el!.scrollHeight, 420);
    /** What stands around the picture: the head, its edge, and up to three lines of its caption. */
    const extra = (w: number) =>
      50 + (thing?.text ? 20 + 19 * Math.min(3, Math.ceil((thing.text.length * 6.4) / (w - 26))) : 0);
    const fit = (o: Room) =>
      b
        ? Math.min(
            Math.max(scale, 1),
            (Math.min(o.w, 680) - 26) / bw,
            (o.h - extra(Math.min(o.w, bw * scale + 26))) / bh,
          )
        : o.w < 240
          ? 0
          : Math.min(1, o.h / need);
    let q = around(all);
    let list = rooms(q);
    // A sentence that fills the window leaves no room. Then its own line has to do.
    if (Math.max(...list.map(fit)) < (b ? 0.3 : 0.4)) list = rooms((q = around(words)));
    const most = Math.max(...list.map(fit));
    const o = list.find((x) => fit(x) >= most * 0.9)!;
    const cut = b ? Math.max(120, Math.floor(bw * Math.max(0.1, fit(o)))) : 0;
    const w = b ? Math.max(Math.min(300, o.w), cut + 26) : Math.min(o.w, 400);
    where = { ...q, side: o.side, x: words[0].x0 };
    at = { ...at, w, cut, most: Math.max(120, o.h) };
    queueMicrotask(settle);
  }
  function settle() {
    if (!el || !where) return;
    const h = el.offsetHeight;
    const { side } = where;
    const flat = side === "below" || side === "above";
    const x = flat ? where.x - 14 : side === "right" ? where.x1 + 12 : where.x0 - 12 - at.w;
    const y = side === "below" ? where.y1 + 8 : side === "above" ? where.y0 - 8 - h : (where.y0 + where.y1 - h) / 2;
    at = {
      ...at,
      x: inside(x, r.left + 8, Math.max(r.left + 8, r.left + r.w - 8 - at.w)),
      y: flat ? y : inside(y, r.top + 8, Math.max(r.top + 8, r.top + r.h - 8 - h)),
      there: true,
    };
  }

  /* ── What it does ────────────────────────────────────────────────────────── */

  let busy = $state(-1);
  /** What became of looking for an entry, where there is no paper to show. */
  let none = $state<Record<number, string>>({});
  const title = (e: Entry) => e.title ?? e.text;
  async function get(i: number) {
    const e = paper.entries[i];
    const now = open;
    p.hold();
    busy = i;
    delete none[i];
    try {
      const c = await p.find(i);
      if (!c) return void (none[i] = "Not found on arXiv, Semantic Scholar or Crossref.");
      const show = () =>
        c.id || c.paper
          ? desk.add({ kind: "pdf", ref: c.id, url: c.id ? undefined : c.url, title: c.title, by: c.by })
          : desk.add({ kind: "site", url: c.url, title: c.title });
      // Whoever has gone on reading meanwhile is not taken away from it.
      if (p.open?.spot === now.spot) {
        p.shut();
        show();
      } else toast(`Found “${title(e).slice(0, 80)}”`, { action: { label: "Open", run: show } });
    } catch (x: any) {
      none[i] = x.message;
    } finally {
      busy = -1;
    }
  }
  function search(e: Entry) {
    const q = e.title ? `“${e.title}” ${e.authors?.split(",")[0] ?? ""}` : e.text.slice(0, 200);
    p.shut();
    desk.add({
      kind: "site",
      title: title(e).slice(0, 80),
      url: "https://duckduckgo.com/?q=" + encodeURIComponent(q.trim()),
    });
  }
  function why() {
    const text = [
      p.said(page, spot),
      ...cites.map((i) => paper.entries[i]).map((e) => (e.label ? `[${e.label}] ` : "") + e.text),
    ];
    p.shut();
    emit("ask", {
      part: {
        kind: "passage",
        title: cites.length > 1 ? "the sentence and the papers it cites" : "the sentence and the paper it cites",
        text: text.join("\n\n"),
      },
      question: cites.length > 1 ? "Why are these cited here?" : "Why is this cited here?",
    });
  }
  const others = (i: number) => (p.places.get(i) ?? []).filter((x) => x.page !== page || x.at !== spot.at);
  /** One for each page. */
  const pagesOf = (i: number) => [...new Map(others(i).map((x) => [x.page, x])).values()];
  const when = (e: Entry) =>
    [e.where, e.year && !e.where?.includes(e.year.slice(0, 4)) ? e.year : ""].filter(Boolean).join(", ");
  /** The sentences of other pages come when those pages have been read. */
  let sentences = $state<Record<string, string>>({});
  $effect(() => {
    if (spot.entry === undefined) return;
    const list = others(spot.entry).slice(0, 40);
    let here = true;
    void (async () => {
      for (const x of list) {
        await r.words(x.page).catch(() => {});
        if (!here) return;
        sentences[`${x.page}:${x.at}`] = p.said(x.page, x);
      }
    })();
    return () => (here = false);
  });
</script>

{#snippet onward(place: Place)}<button class="to num" onclick={() => p.goTo(place)}>
    {r.label(place.page)}
  </button>{/snippet}
{#snippet lost(i: number)}{#if none[i]}<p class="lost">
      {none[i]} <button class="to" onclick={() => search(paper.entries[i])}>Search the web</button>
    </p>{/if}{/snippet}

<!-- svelte-ignore a11y_no_static_element_interactions -->
<div
  bind:this={el}
  class={["sheet card", { there: at.there }]}
  style:left={at.x + "px"}
  style:top={at.y + "px"}
  style:width={at.w + "px"}
  style:max-height={at.most + "px"}
  role="dialog"
  tabindex="-1"
  aria-label={thing?.name ?? (spot.entry === undefined ? "What is cited here" : "Where this is cited")}
  onmousedown={(e) => e.stopPropagation()}
  onmousemove={(e) => e.stopPropagation()}
  oncontextmenu={(e) => e.stopPropagation()}
  onwheel={(e) => e.stopPropagation()}
  onpointerenter={p.stay}
  onpointerleave={() => p.leave()}
  onfocusout={(e) => {
    if (p.at && e.relatedTarget && !el!.contains(e.relatedTarget as Node)) p.shut();
  }}
>
  {#if thing}
    <header>
      <b class="cut">{thing.name}</b><span class="num">p. {r.label(thing.page)}</span><span class="push"></span>
      {#if box}<Button
          look="quiet"
          size="s"
          icon={Pin}
          label="Keep in view"
          onclick={() => {
            p.pin(thing.name, thing.page, box);
            p.shut();
          }}
        />{/if}<Button
        look="quiet"
        size="s"
        onclick={() => p.goTo(thing.room && box ? { page: thing.page, box } : thing)}
      >
        Go there
      </Button>
    </header>
    <div class="more">
      {#if box}<div class="frame"><Cut {r} page={thing.page} {box} w={at.cut} name={thing.name} /></div>{/if}
      {#if thing.text}<p class={["said", { small: box }]}>{thing.text}</p>{/if}
    </div>
  {:else if spot.entry !== undefined}
    {const list = $derived(others(spot.entry))}
    <header>
      <b>Cited {list.length === 1 ? "once" : `${list.length} times`}</b><span class="push"></span><Button
        look="quiet"
        size="s"
        busy={busy === spot.entry}
        onclick={() => get(spot.entry!)}
      >
        Open
      </Button>
    </header>
    <ul class="more">
      {#each list as x}<li>
          <button class="place" onclick={() => p.goTo(x)}>
            <span class="num">p. {r.label(x.page)}</span><span>{sentences[`${x.page}:${x.at}`] ?? "…"}</span>
          </button>
        </li>{/each}
    </ul>
    {@render lost(spot.entry)}
  {:else}
    <div class="more entries">
      {#each cites as i (i)}
        {const e = $derived(paper.entries[i])}
        {const pages = $derived(pagesOf(i))}
        <article>
          {#if cites.length > 1 && e.label}<span class="num">{e.label}</span>{/if}
          <div class="what">
            <h4>{title(e)}</h4>
            {#if e.authors}<p class="by">{e.authors}</p>{/if}
            {#if e.title && when(e)}<p class="when">{when(e)}</p>{/if}
            {#if cites.length < 2 && pages.length}<p class="when">
                Also cited on p. {#each pages.slice(0, 8) as x}{@render onward(x)}{/each}
              </p>{/if}
          </div>
          {#if cites.length > 1}<Button look="line" size="s" busy={busy === i} onclick={() => get(i)}>Open</Button>{/if}
          {@render lost(i)}
        </article>
      {/each}
    </div>
    <footer>
      {#if cites.length === 1}<Button look="line" size="s" busy={busy === cites[0]} onclick={() => get(cites[0])}>
          Open
        </Button>{/if}<Button
        look="quiet"
        size="s"
        onclick={() => {
          const e = paper.entries[cites[0]];
          void p.goTo(e);
        }}
      >
        Go there
      </Button><span class="push"></span>{#if can("ask.open")}<Button look="quiet" size="s" icon={Hand} onclick={why}>
          Why {cites.length > 1 ? "are these" : "is this"} cited here?
        </Button>{/if}
    </footer>
  {/if}
</div>

<style>
  .card {
    position: absolute;
    z-index: 5;
    display: flex;
    flex-direction: column;
    border-radius: var(--r-3);
    cursor: default;
    user-select: text;
    visibility: hidden;
  }
  .there {
    visibility: visible;
    animation: come var(--fast) var(--ease);
  }
  @keyframes come {
    from {
      opacity: 0;
    }
  }
  header,
  footer {
    display: flex;
    align-items: center;
    gap: 4px;
    flex: none;
    min-width: 0;
  }
  header {
    padding: 5px 5px 5px 13px;
  }
  header b {
    color: var(--ink);
    font: var(--t-strong);
    line-height: 26px;
  }
  header .num {
    margin-left: 5px;
    font-size: 11.5px;
    white-space: nowrap;
  }
  .push {
    flex: 1;
  }
  .more {
    flex: 1 1 auto;
    min-height: 0;
    overflow: hidden auto;
    overscroll-behavior: contain;
  }
  .frame {
    width: fit-content;
    margin: 0 auto;
    padding: 0 6px;
  }
  .frame:last-child {
    padding-bottom: 6px;
  }
  .said {
    padding: 0 13px 13px;
    color: var(--ink-2);
    font: 400 13px/1.55 var(--sans);
    overflow-wrap: anywhere;
  }
  .small {
    display: -webkit-box;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 3;
    line-clamp: 3;
    overflow: hidden;
    margin: 8px 13px 11px;
    padding: 0;
    color: var(--ink-3);
    font-size: 12.5px;
    line-height: 1.5;
  }
  article {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-start;
    gap: 4px 12px;
    padding: 12px 13px 10px;
  }
  article + article {
    padding-top: 0;
  }
  .what {
    flex: 1;
    min-width: 0;
    display: grid;
    gap: 3px;
  }
  h4 {
    font: var(--t-strong);
    line-height: 1.4;
    text-wrap: pretty;
    overflow-wrap: anywhere;
  }
  article > .num {
    flex: none;
    min-width: 18px;
    font-size: 11.5px;
    line-height: 18px;
  }
  .by,
  .when {
    font: 400 12.5px/1.45 var(--sans);
    overflow-wrap: anywhere;
  }
  .by {
    display: -webkit-box;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    overflow: hidden;
    color: var(--ink-3);
  }
  .when {
    color: var(--ink-4);
  }
  footer {
    padding: 0 6px 6px 12px;
  }
  .to {
    padding: 0 4px;
    border-radius: 3px;
    color: var(--ink-2);
  }
  .to:hover {
    background: var(--press);
    color: var(--ink);
  }
  .lost {
    flex-basis: 100%;
    color: var(--ink-3);
    font: 400 12.5px/1.45 var(--sans);
  }
  .lost .to {
    color: var(--ink);
    text-decoration: underline;
    text-underline-offset: 2px;
  }
  .card > .lost {
    padding: 0 13px 11px;
  }
  ul {
    padding: 0 5px 6px;
  }
  .place {
    display: flex;
    align-items: baseline;
    gap: 9px;
    width: 100%;
    padding: 5px 8px;
    border-radius: var(--r-2);
    color: var(--ink-2);
    font: 400 12.5px/1.45 var(--sans);
  }
  .place:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .place .num {
    flex: none;
    min-width: 34px;
    font-size: 11.5px;
  }
  .place span:last-child {
    display: -webkit-box;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    overflow: hidden;
    overflow-wrap: anywhere;
  }
</style>

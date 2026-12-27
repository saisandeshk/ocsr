<script lang="ts" module>
  import type { Draft } from "./draft.svelte";
  /** What somebody has begun to change is still there when they come back to it. */
  const begun = new Map<string, Draft>();
</script>

<script lang="ts">
  // "#/follow?url=…": the course that was found on a page, to choose from and to follow; "?book=…": the chapters of a book.
  // "#/follow/<id>": a route of one's own, to change it. "#/follow": a new one, with nothing in it yet.
  import { ArrowUpRight, ChevronDown, Milestone } from "@lucide/svelte";
  import { untrack } from "svelte";
  import type { BookCourse } from "../../../../shared/chapters";
  import type { Course } from "../../../../shared/course";
  import { roadmap } from "../../core/atlas.svelte";
  import { openLink } from "../../core/desk.svelte";
  import { coming, go, route } from "../../core/router.svelte";
  import { fail, toast } from "../../core/toast.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { openRoute, routeOf } from "../route/route.svelte";
  import { openPdf } from "../pdf/open";
  import { followed, forget, keep, listOf, read, readBook, save, siteOf, through, type Found } from "./course.svelte";
  import { Draft as Made } from "./draft.svelte";
  import Edit from "./Edit.svelte";
  import { looks } from "./kinds";
  void roadmap.load();
  const url = $derived(route.query.get("url") ?? "");
  const book = $derived(route.query.get("book") ?? "");
  const id = $derived(route.id);
  const place = $derived(id || url || (book && "book:" + book));
  const known = $derived(id ? routeOf(id) : undefined);
  const site = $derived(book ? "This book" : siteOf(url || known?.own?.url || ""));
  let draft = $state<Draft>();
  let failed = $state("");
  let busy = $state(false);
  let again = $state(0);

  $effect(() => {
    void again;
    const at = place;
    failed = "";
    const mine = begun.get(at);
    draft = mine;
    // Another window has changed it, and here nothing was touched: then it begins from there.
    const late = mine && known?.own && known.own.changed !== mine.changed && !untrack(() => mine.touched);
    if (mine && !late) return;
    if (url || book) {
      let live = true;
      const found: Promise<Found<Course | BookCourse>> = book ? readBook(book) : read(url);
      found.then(
        ({ course, path }) => {
          if (live) begin(Made.of(course, path));
        },
        (e) => {
          if (live) failed = e.message;
        },
      );
      return () => (live = false);
    }
    if (known?.own) begin(Made.from(known));
    else if (!id) {
      const d = new Made();
      d.path = "core";
      d.stage("To do");
      begin(d);
    }
    function begin(d: Draft) {
      begun.set(at, d);
      draft = d;
    }
  });
  const had = $derived(url ? followed(url) : book ? through(book) : undefined);
  let anyway = $state("");
  const empty = $derived(!!draft && !!(url || book) && !draft.steps.length);

  /** With `over` it takes the place of what another window has made of the route meanwhile. */
  async function done(over = false) {
    // Until the next screen has been fetched this one still stands: a second press would make a second route.
    if (!draft || busy || coming.path) return;
    busy = true;
    try {
      if (known) await openRoute(await save(known.id, draft.out(), over ? undefined : draft.changed));
      else await keep(draft.out());
      begun.delete(place);
      forget(url);
    } catch (e: any) {
      if (e.status === 409)
        toast("Another window has changed this route meanwhile. Saving yours would undo that", {
          action: { label: "Save mine", run: () => void done(true) },
        });
      else fail(e);
    } finally {
      busy = false;
    }
  }
  function leave() {
    begun.delete(place);
    if (history.length > 1) history.back();
    else go("/");
  }
  const open = () => void (book ? openPdf({ id: book, title: draft?.title ?? "" }) : openLink(url)).catch(fail);
  /** A page on which nothing was found can still be the first step of a route that one puts together. */
  function bare() {
    const d = new Made();
    d.title = draft?.title || site;
    d.path = "core";
    d.add(d.stage("To do"), url);
    begun.set("", d);
    go("/follow");
  }
  const colors = (): Item[] =>
    (roadmap.atlas?.paths ?? []).map((p) => ({
      label: p.name,
      checked: p.id === draft!.path,
      run: () => (draft!.path = p.id),
    }));
  function key(e: KeyboardEvent) {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey) && draft?.wanted) {
      e.preventDefault();
      void done();
    }
  }
</script>

<svelte:window onkeydown={key} />
{#if failed}<Blank page alert title="{site} could not be read">
    {failed}{#snippet action()}<Button onclick={() => again++}>Try again</Button>{#if url}<Button
          look="quiet"
          onclick={open}
        >
          Open it as a website
        </Button>{/if}{/snippet}
  </Blank>
{:else if had && anyway !== place}<Blank page title="You follow this {book ? 'book' : 'course'} already">
    It is your route “{had.title}”.{#snippet action()}<Button look="solid" onclick={() => void openRoute(had)}>
        Open the route
      </Button><Button look="quiet" onclick={() => (anyway = place)}>Follow it once more</Button>{/snippet}
  </Blank>
{:else if empty && book}<Blank page title="This book does not say what is in it">
    Its file has no contents, and the desk found no headings on its pages.{#snippet action()}<Button onclick={open}>
        Open the book
      </Button>{/snippet}
  </Blank>
{:else if empty}<Blank page title="No course was found on this page">
    The desk looks for a schedule, a list of lectures, or the contents of a book. A route can also be put together by
    hand, from this page and whatever else you open.{#snippet action()}<Button onclick={bare}>
        Begin one with this page
      </Button><Button look="quiet" onclick={open}>Open the page</Button>{/snippet}
  </Blank>
{:else if id && !known && roadmap.own}<Blank page title="No such route">
    It may have been deleted.{#snippet action()}<Button onclick={() => go("/")}>Go to the desk</Button>{/snippet}
  </Blank>
{:else}<div class="page" data-path={draft?.path ?? "core"}>
    <article>
      <header>
        <p class="eyebrow">
          <Milestone size={15} strokeWidth={1.75} />{#if book}<button class="site" onclick={open}>
              <span class="cut">Book</span><ArrowUpRight size={13} strokeWidth={1.75} />
            </button>{:else if url || known?.own?.url}<button
              class="site"
              onclick={() => void openLink(url || known!.own!.url!).catch(fail)}
            >
              <span class="cut">{listOf(url) ? "YouTube playlist" : site}</span><ArrowUpRight
                size={13}
                strokeWidth={1.75}
              />
            </button>{:else}<span>A route of your own</span>{/if}{#if draft && roadmap.atlas}<i></i><Menu
              items={colors}
              width={280}
            >
              {#snippet button({ toggle })}<button class="line" onclick={toggle}>
                  <b></b><span class="cut">{roadmap.path(draft!.path)?.name ?? "No line"}</span><ChevronDown
                    size={12}
                  />
                </button>{/snippet}
            </Menu>{/if}
        </p>
        {#if draft}<!-- svelte-ignore a11y_autofocus --><textarea
            class="title"
            rows="1"
            bind:value={draft.title}
            autofocus={!place}
            maxlength="200"
            placeholder="Name of the route"
            aria-label="Name of the route"
            spellcheck="false"
            onkeydown={(e) =>
              e.key === "Enter" && !e.ctrlKey && !e.metaKey && (e.preventDefault(), e.currentTarget.blur())}></textarea>
          <p class="sum">
            {#if draft.wanted}{draft.says}
            {:else if url || book}Nothing of it is chosen
            {:else}Paste links below, or open something and choose “Add what is open here to a route” in the palette{/if}
          </p>
          {#if draft.note}<p class="note">{draft.note}</p>{/if}
          {#if draft.kinds.length > 1 || draft.kinds.some((k) => !k.on)}<div
              class="kinds"
              role="group"
              aria-label="What is on the route"
            >
              {#each draft.kinds as k (k.kind)}{const K = $derived(looks[k.kind])}<button
                  aria-pressed={k.on}
                  onclick={() => draft!.turn(k.kind)}
                >
                  <K.icon size={13} strokeWidth={1.75} aria-hidden="true" /><span>{K.many}</span>{#if k.n}<small>
                      {k.n}
                    </small>{/if}
                </button>{/each}
            </div>{/if}{:else}<p class="wait">
            Reading {listOf(url) ? "the playlist" : book ? "the book" : site}<span></span>
          </p>{/if}
      </header>
      {#if draft}<div class="bar">
          <Button
            look="path"
            size="l"
            {busy}
            disabled={!draft.title.trim() || (!!(url || book) && !draft.wanted)}
            onclick={() => done()}
          >
            {url || book ? "Follow it" : known ? "Save" : "Begin"}<kbd>Ctrl ↵</kbd>
          </Button><Button look="quiet" size="l" onclick={leave}>{known ? "Leave it as it was" : "Not now"}</Button>
        </div>
        <Edit {draft} full={!url && !book} />{/if}
    </article>
  </div>{/if}

<style>
  .page {
    height: 100%;
    overflow: auto;
    outline: none;
    background: var(--surface);
    container-type: inline-size;
  }
  article {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    max-width: 820px;
    margin: 0 auto;
    padding: 44px 36px 120px;
  }
  .eyebrow > :global(svg) {
    flex: none;
    color: var(--path);
  }
  .site,
  .line {
    display: flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
    height: 26px;
    margin: 0 -7px;
    padding: 0 7px;
    border-radius: var(--r-2);
  }
  .site:hover,
  .line:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .site :global(svg),
  .line :global(svg) {
    flex: none;
    color: var(--ink-4);
  }
  .line b {
    flex: none;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--path);
  }
  .title {
    display: block;
    width: 100%;
    margin-top: 8px;
    padding: 0;
    border: 0;
    outline: none;
    background: none;
    color: var(--ink);
    font: var(--t-title);
    letter-spacing: -0.026em;
    field-sizing: content;
    resize: none;
  }
  .title:focus {
    text-decoration: underline;
    text-decoration-color: var(--path);
    text-decoration-thickness: 2px;
    text-underline-offset: 6px;
  }
  .sum {
    margin-top: 8px;
    color: var(--ink-2);
    font: var(--t-read);
  }
  .note {
    margin-top: 4px;
    color: var(--ink-4);
    font: var(--t-ui);
  }
  .wait {
    position: relative;
    margin-top: 12px;
    padding-bottom: 18px;
    overflow: hidden;
    color: var(--ink-2);
    font: var(--t-read);
  }
  .wait span {
    position: absolute;
    left: 0;
    bottom: 0;
    width: 30%;
    height: 2px;
    border-radius: 2px;
    background: var(--path);
    animation: come 1.3s 0.2s var(--ease) infinite alternate backwards;
  }
  @keyframes come {
    from {
      translate: 0 0;
    }
    to {
      translate: 233% 0;
    }
  }
  .bar {
    position: sticky;
    z-index: 3;
    top: 0;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    margin: 14px -12px 16px;
    padding: 10px 12px;
    background: var(--surface);
  }
  .kinds {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 16px;
  }
  .kinds button {
    display: flex;
    align-items: center;
    gap: 7px;
    height: 28px;
    padding: 0 10px;
    border: 1px solid var(--line);
    border-radius: var(--r-2);
    color: var(--ink-4);
    font: 450 12.5px/1 var(--sans);
  }
  .kinds [aria-pressed="false"] span {
    text-decoration: line-through;
  }
  .kinds [aria-pressed="true"] {
    border-color: var(--line-2);
    color: var(--ink-2);
  }
  .kinds [aria-pressed="true"] > :global(svg) {
    color: var(--path);
  }
  .kinds button:hover {
    border-color: var(--line-3);
    color: var(--ink);
  }
  .kinds small {
    color: var(--ink-4);
    font: 400 11px/1 var(--mono);
  }

  @container (width < 560px) {
    article {
      padding: 24px 18px 90px;
    }
    .title {
      font-size: 24px;
    }
    .bar kbd {
      display: none;
    }
  }
</style>

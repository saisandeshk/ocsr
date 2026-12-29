<script lang="ts">
  // Every PDF you have: what you are in the middle of, then the shelves. Search looks at titles first, then inside the books.
  import { followBook } from "../course/course.svelte";
  import { ChevronDown, FileWarning, FolderOpen, Lock, Plus, Search, X } from "@lucide/svelte";
  import type { Book } from "../../../../shared/pdf";
  import type { WorkspaceCard } from "../../../../shared/types";
  import { api } from "../../core/api";
  import { identify } from "../../core/desk.svelte";
  import { on } from "../../core/events.svelte";
  import { look } from "../../core/prefs.svelte";
  import { route } from "../../core/router.svelte";
  import { fail, toast } from "../../core/toast.svelte";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import Dialog from "../../ui/Dialog.svelte";
  import Menu, { type Item } from "../../ui/Menu.svelte";
  import { tip } from "../../ui/tip";
  import { addFiles, openPdf, type At } from "./open";
  import Thumb from "./Thumb.svelte";
  type Folder = { path: string; fixed: boolean; here: boolean };
  type Said = { id: string; title: string; page: number; label?: string; heading?: string; line: string };
  let books = $state.raw<Book[] | null>(null);
  let folders = $state.raw<Folder[]>([]);
  let busy = $state(0);
  let error = $state("");
  let q = $state(route.query.get("q") || "");
  let said = $state.raw<Said[]>([]);
  let looking = $state(false);
  let adding = $state("");
  let getting = $state.raw<{ got: number; total: number } | null>(null);
  let files: HTMLInputElement;
  let spaces = $state.raw<WorkspaceCard[]>([]);
  let where = $state<string | null>(null);

  async function load() {
    try {
      const l = await api.get<{ books: Book[]; folders: Folder[]; busy: number }>("/library");
      books = l.books;
      folders = l.folders;
      busy = l.busy;
      error = "";
    } catch (e: any) {
      if (!books) error = e.message;
    }
  }
  void load();
  void api.get<WorkspaceCard[]>("/workspaces").then(
    (l) => {
      spaces = l;
      where = l[0]?.id ?? null;
    },
    () => {},
  );
  $effect(() => on("library", load));
  $effect(() => on("reconnected", load));
  $effect(() => on("library-adding", (e) => (adding = e.name || "")));

  const words = $derived(q.trim().toLowerCase().normalize("NFKD").split(/\s+/).filter(Boolean));
  const found = $derived(
    (books || []).filter((b) => {
      const t = `${b.title} ${b.by || ""} ${b.shelf || ""}`.toLowerCase().normalize("NFKD");
      return words.every((w) => t.includes(w));
    }),
  );
  const recent = $derived(
    (books || [])
      .filter((b) => b.opened && !b.bad)
      .sort((a, b) => b.opened! - a.opened!)
      .slice(0, 4),
  );
  const shelves = $derived.by(() => {
    const m = new Map<string, Book[]>();
    for (const b of found) {
      const k = b.shelf || "";
      if (!m.has(k)) m.set(k, []);
      m.get(k)!.push(b);
    }
    for (const [k, l] of m) l.sort(k ? (a, b) => a.title.localeCompare(b.title) : (a, b) => b.added - a.added);
    return [...m].sort(([a], [b]) => (a === "" ? -1 : b === "" ? 1 : a.localeCompare(b)));
  });
  let link = $state(false);
  $effect(() => {
    const text = q.trim();
    const stop = new AbortController();
    said = [];
    link = /^https?:\/\/\S+\.\S+/i.test(text);
    if (text.length < 3 || link) {
      looking = false;
      return;
    }
    looking = true;
    const t = setTimeout(
      () =>
        api.get<Said[]>("/library/inside?q=" + encodeURIComponent(text), { signal: stop.signal }).then(
          (l) => {
            said = l;
            looking = false;
          },
          () => (looking = false),
        ),
      220,
    );
    return () => {
      clearTimeout(t);
      stop.abort();
    };
  });
  const open = (b: Pick<Book, "id" | "title" | "by" | "url">, at?: At) => openPdf(b, at, where).catch(fail);
  const done = (b: Book) =>
    b.at && b.pages > 1 ? Math.round(((b.at.page - 1 + (b.at.y || 0)) / (b.pages - 1)) * 100) : 0;
  const into = $derived(spaces.find((w) => w.id === where)?.name || "a new workspace");
  const places = (): Item[] => [
    { label: "A new workspace", icon: Plus, checked: where === null, run: () => (where = null) },
    ...(spaces.length ? (["line"] as Item[]) : []),
    ...spaces.slice(0, 8).map((w) => ({ label: w.name, checked: w.id === where, run: () => (where = w.id) })),
  ];
  async function bring(e: Event) {
    e.preventDefault();
    if (!link) return;
    const url = q.trim();
    getting = { got: 0, total: 0 };
    const stop = on("library-get", (x) => {
      getting = { got: x.got, total: x.total };
    });
    try {
      const s = await identify(url);
      const b = await api.post<Book>("/library/fetch", { url: s?.kind === "pdf" ? s.url : url });
      q = "";
      await load();
      toast(`Added ${b.title}`, { kind: "ok", action: { label: "Open", run: () => void open(b) } });
    } catch (x) {
      fail(x);
    } finally {
      stop();
      getting = null;
    }
  }
  async function add(l: FileList | null) {
    const got = await addFiles([...(l || [])]);
    files.value = "";
    await load();
    if (got.length)
      toast(got.length === 1 ? `Added ${got[0].title}` : `Added ${got.length} PDFs`, {
        kind: "ok",
        action: got.length === 1 ? { label: "Open", run: () => void open(got[0]) } : undefined,
      });
  }

  let about = $state.raw<Book | null>(null);
  let menu: Menu;
  let naming = $state(false);
  let title = $state("");
  let by = $state("");
  let shelving = $state(false);
  let folder = $state("");
  let folderError = $state("");
  const items = (): Item[] => {
    const b = about!;
    return [
      ...(b.bad && !b.locked
        ? []
        : ([
            { label: "Open", run: () => void open(b) },
            { label: "Open in a new workspace", run: () => void openPdf(b, undefined, null).catch(fail) },
            { label: "Follow it, chapter by chapter", run: () => followBook(b.id) },
            "line",
          ] as Item[])),
      {
        label: "Change title and author",
        run: () => {
          title = b.title;
          by = b.by || "";
          naming = true;
        },
      },
      ...(b.url ? [{ label: "Copy its address", run: () => void navigator.clipboard.writeText(b.url!) }] : []),
      ...(b.shelf ? [] : [{ label: "Remove", danger: true, run: () => void remove(b) }]),
    ];
  };
  async function remove(b: Book) {
    try {
      const { trash } = await api.del(`/library/${b.id}`);
      await load();
      toast(`Moved ${b.title} to the trash`, {
        ms: 12000,
        action: {
          label: "Undo",
          run: async () => {
            try {
              await api.post("/library/restore", { trash });
              await load();
            } catch (e) {
              fail(e);
            }
          },
        },
      });
    } catch (e) {
      fail(e);
    }
  }
  async function rename(e: Event) {
    e.preventDefault();
    naming = false;
    await api.patch(`/library/${about!.id}`, { title, by }).then(load, fail);
  }
  async function shelve(list: string[]) {
    folderError = "";
    try {
      const l = await api.put("/library/folders", { folders: list });
      folders = l.folders;
      books = l.books;
      busy = l.busy;
      folder = "";
    } catch (e: any) {
      folderError = e.message;
    }
  }
  const own = $derived(folders.filter((f) => !f.fixed).map((f) => f.path));
  const line = (s: string) => s.split(/[\u0001\u0002]/);
  const ago = (t: number) => {
    const d = Math.floor((new Date().setHours(24, 0, 0, 0) - t) / 864e5);
    return d < 1
      ? "today"
      : d < 2
        ? "yesterday"
        : d < 30
          ? `${d} days ago`
          : new Date(t).toLocaleDateString(undefined, { month: "short", year: "numeric" });
  };
</script>

<div class="library">
  <h1 class="sr">Library</h1>
  <div class="in">
    <header>
      <form class="field big" onsubmit={bring}>
        <Search size={16} strokeWidth={1.75} /><!-- svelte-ignore a11y_autofocus --><input
          autofocus
          bind:value={q}
          placeholder="Search your books, or paste a link to a PDF"
          aria-label="Search your books, or paste a link to a PDF"
          spellcheck="false"
          onkeydown={(e) => {
            if (e.key === "Escape") q = "";
            if (e.key === "Enter" && !link && found.length === 1 && !found[0].bad) void open(found[0]);
          }}
        />{#if link}<Button look="path" size="s" type="submit" busy={!!getting}>
            {getting
              ? getting.total
                ? `${Math.round((getting.got / getting.total) * 100)}%`
                : getting.got
                  ? `${(getting.got / 1e6).toFixed(1)} MB`
                  : "Fetching"
              : "Add to the library"}
          </Button>{:else if q}<Button look="quiet" size="s" icon={X} label="Clear" onclick={() => (q = "")} />{/if}
      </form>
      <div class="acts">
        <Button look="line" icon={Plus} onclick={() => files.click()} busy={!!adding}>Add PDFs</Button><Button
          look="quiet"
          icon={FolderOpen}
          label="Folders with books"
          onclick={() => (shelving = true)}
        />
      </div>
      <input
        bind:this={files}
        type="file"
        accept="application/pdf,.pdf"
        multiple
        hidden
        onchange={(e) => add(e.currentTarget.files)}
      />
    </header>
    <p class={["note", { idle: !books?.length && !adding }]}>
      <span>
        {#if adding}Adding {adding}{:else if books}{books.length}
          {books.length === 1 ? "book" : "books"}{busy ? `, reading ${busy} more` : ""}{/if}
      </span><span class="into">
        Books open in <Menu items={places} align="end" width={250}>
          {#snippet button({ toggle })}<button onclick={toggle}>
              <span class="cut">{into}</span><ChevronDown size={12} />
            </button>{/snippet}
        </Menu>
      </span>
    </p>
    {#if error}<Blank page alert title="Your library did not load">
        {error}{#snippet action()}<Button onclick={load}>Try again</Button>{/snippet}
      </Blank>
    {:else if !books}<div class="grid">
        {#each Array(12) as _}<div class="book"><span class="cover blank"></span></div>{/each}
      </div>
    {:else if !books.length}<Blank page title="No books yet">
        Drop a PDF anywhere on this window, paste a link to one above, or name a folder that holds some. Files in
        folders are read where they are and never changed.{#snippet action()}<Button
            look="solid"
            onclick={() => files.click()}
          >
            Add PDFs
          </Button><Button onclick={() => (shelving = true)}>Choose a folder</Button>{/snippet}
      </Blank>
    {:else}
      {#if recent.length && !q.trim()}<h2 class="label">Reading</h2>
        <div class="recent">
          {#each recent as b (b.id)}<button
              class="going"
              onclick={() => open(b)}
              oncontextmenu={(e) => {
                e.preventDefault();
                about = b;
                menu.openAt(e.clientX, e.clientY);
              }}
            >
              <span class="mini"><Thumb id={b.id} dark={look.dark} /></span><span class="what">
                <b>{b.title}</b><small>Page {b.at?.on || b.at?.page || 1} of {b.pages}, {ago(b.opened!)}</small><i
                  class="how"
                >
                  <i style:width={done(b) + "%"}></i>
                </i>
              </span>
            </button>{/each}
        </div>{/if}
      {#each shelves as [name, list] (name)}<h2 class="label">
          {name || "Added by you"}<span class="num">{list.length}</span>
        </h2>
        <div class="grid">
          {#each list as b (b.id)}<button
              class={["book", { bad: b.bad }]}
              onclick={() => (b.bad && !b.locked ? toast(b.bad, { kind: "bad" }) : open(b))}
              oncontextmenu={(e) => {
                e.preventDefault();
                about = b;
                menu.openAt(e.clientX, e.clientY);
              }}
              {@attach tip(b.title.length > 44 ? b.title : "")}
            >
              <span class="cover">
                {#if b.bad}{#if b.locked}<Lock size={18} strokeWidth={1.5} />{:else}<FileWarning
                      size={18}
                      strokeWidth={1.5}
                    />{/if}<small>{b.bad}</small>{:else}<span class="blank" aria-hidden="true">
                    <b>{b.title}</b>{b.by ?? ""}
                  </span><Thumb id={b.id} dark={look.dark} />{#if done(b)}<i class="how">
                      <i style:width={done(b) + "%"}></i>
                    </i>{/if}{/if}
              </span>
              <span class="title">{b.title}</span>{#if b.by}<small class="cut">{b.by}</small>{/if}
            </button>{/each}
        </div>{/each}
      {#if !found.length && !link && !looking && !said.length}<Blank page title="Nothing here says “{q.trim()}”">
          {busy
            ? `${busy} more books are still being read.`
            : "Titles, authors and every page of your books were searched."}
        </Blank>{/if}
      {#if said.length}<h2 class="label">Inside the books</h2>
        <ul>
          {#each said as s}{const p = $derived(line(s.line))}
            <li>
              <button onclick={() => open(s, { page: s.page, find: q.trim() })}>
                <span class="line">
                  {#each p as t, i}{#if i % 2}<b>{t}</b>{:else}{t}{/if}{/each}
                </span><small>
                  <span class="cut">{s.title}{s.heading ? `, ${s.heading}` : ""}</span><span class="num">
                    {s.label || s.page}
                  </span>
                </small>
              </button>
            </li>{/each}
        </ul>{/if}
    {/if}
  </div>
</div>
<Menu bind:this={menu} {items} width={230} />
<Dialog bind:open={naming} title="Title and author" width={440}>
  <form class="fields" onsubmit={rename}>
    <label>Title<!-- svelte-ignore a11y_autofocus --><input autofocus bind:value={title} /></label><label>
      Author<input bind:value={by} />
    </label>
    <div class="end"><Button look="solid" type="submit">Save</Button></div>
  </form>
</Dialog>
<Dialog bind:open={shelving} title="Folders with books" width={500}>
  <p class="quiet">
    PDFs in these folders appear in the library. They are read where they are, never copied and never changed.
  </p>
  <ul class="folders">
    {#each folders as f (f.path)}<li>
        <FolderOpen size={14} strokeWidth={1.75} /><span class="cut">{f.path}</span>{#if !f.here}<small class="gone">
            not found
          </small>{/if}{#if f.fixed}<small>always</small>{:else}<Button
            look="quiet"
            size="s"
            icon={X}
            label="Take off the list"
            onclick={() => shelve(own.filter((p) => p !== f.path))}
          />{/if}
      </li>{/each}
  </ul>
  <form
    class="fields"
    onsubmit={(e) => {
      e.preventDefault();
      if (folder.trim()) void shelve([...own, folder.trim()]);
    }}
  >
    <div class="one">
      <input
        bind:value={folder}
        placeholder="~/Documents/papers"
        aria-label="A folder on this machine"
        spellcheck="false"
      /><Button type="submit" disabled={!folder.trim()}>Add</Button>
    </div>
    {#if folderError}<p class="wrong">{folderError}</p>{/if}
  </form>
</Dialog>

<style>
  .library {
    height: 100%;
    overflow: auto;
  }
  .in {
    width: min(1180px, 100%);
    margin: 0 auto;
    padding: 28px 28px 64px;
  }
  header {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  header form {
    flex: 1;
    padding-right: 8px;
  }
  .acts {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .idle {
    visibility: hidden;
  }
  .note {
    display: flex;
    justify-content: space-between;
    gap: 16px;
    margin-top: 10px;
    min-height: 26px;
    align-items: center;
    color: var(--ink-4);
    font-size: 12.5px;
  }
  .into {
    display: flex;
    align-items: center;
    gap: 4px;
    min-width: 0;
    white-space: nowrap;
  }
  .into button {
    display: flex;
    align-items: center;
    gap: 5px;
    height: 24px;
    max-width: 260px;
    padding: 0 6px;
    border-radius: var(--r-1);
    color: var(--ink-2);
  }
  .into button:hover {
    background: var(--hover);
    color: var(--ink);
  }
  h2 {
    display: flex;
    align-items: baseline;
    gap: 8px;
    margin: 28px 0 14px;
  }
  h2 .num {
    letter-spacing: 0;
  }
  .recent {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
    gap: 10px;
  }
  .going {
    display: flex;
    align-items: center;
    gap: 13px;
    padding: 10px;
    border: 1px solid var(--line);
    border-radius: var(--r-3);
    background: var(--surface);
    transition: border-color var(--fast);
  }
  .going:hover {
    border-color: var(--line-3);
  }
  .mini {
    flex: none;
    width: 46px;
    height: 60px;
    overflow: hidden;
    border-radius: 3px;
    background: var(--raised);
    box-shadow: 0 0 0 1px var(--line-2);
  }
  .what {
    display: grid;
    gap: 5px;
    flex: 1;
    min-width: 0;
  }
  .what b {
    display: -webkit-box;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    overflow: hidden;
    color: var(--ink);
    font: 550 13px/1.35 var(--sans);
  }
  .what small {
    font-size: 12px;
    color: var(--ink-4);
  }
  .how {
    display: block;
    height: 2px;
    border-radius: 2px;
    background: var(--press);
    overflow: hidden;
  }
  .how i {
    display: block;
    height: 100%;
    background: var(--path);
  }
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(132px, 1fr));
    gap: 24px 18px;
  }
  .book {
    display: grid;
    align-content: start;
    gap: 3px;
    min-width: 0;
  }
  .cover {
    position: relative;
    display: grid;
    place-content: center;
    justify-items: center;
    gap: 8px;
    aspect-ratio: 0.765;
    margin-bottom: 7px;
    overflow: hidden;
    border-radius: 4px;
    background: var(--raised);
    box-shadow: 0 0 0 1px var(--line-2);
    color: var(--ink-4);
    transition:
      box-shadow var(--fast),
      transform var(--move) var(--ease);
  }
  .cover > :global(canvas) {
    position: absolute;
    inset: 0;
  }
  .book:hover .cover {
    box-shadow:
      0 0 0 1px var(--line-3),
      0 10px 24px -10px var(--veil);
    transform: translateY(-2px);
  }
  .cover .how {
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    height: 3px;
    border-radius: 0;
    background: var(--veil);
  }
  .cover small {
    padding: 0 14px;
    text-align: center;
    font-size: 12px;
  }
  .blank {
    background: var(--surface);
    box-shadow: 0 0 0 1px var(--line);
  }
  .title {
    display: -webkit-box;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    overflow: hidden;
    color: var(--ink);
    font: 500 13px/1.36 var(--sans);
  }
  .book small {
    color: var(--ink-4);
    font-size: 12px;
  }
  .bad .title {
    color: var(--ink-3);
  }
  ul {
    display: grid;
    gap: 2px;
  }
  li button {
    display: grid;
    gap: 4px;
    width: calc(100% + 20px);
    margin: 0 -10px;
    padding: 9px 10px;
    border-radius: var(--r-2);
  }
  li button:hover {
    background: var(--hover);
  }
  .line {
    color: var(--ink-2);
    font: 400 13px/1.5 var(--sans);
    overflow-wrap: anywhere;
  }
  .line b {
    color: var(--ink);
    font-weight: 650;
  }
  li small {
    display: flex;
    justify-content: space-between;
    gap: 16px;
    color: var(--ink-4);
    font-size: 12px;
  }

  .fields {
    display: grid;
    gap: 12px;
  }
  label {
    display: grid;
    gap: 6px;
    color: var(--ink-3);
  }
  .fields input {
    width: 100%;
    height: 36px;
    padding: 0 11px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-2);
    background: var(--bg);
    color: var(--ink);
    outline: none;
  }
  .fields input:focus {
    border-color: var(--path-line);
  }
  .end {
    display: flex;
    justify-content: flex-end;
  }
  .one {
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .folders {
    margin: 14px 0;
  }
  .folders li {
    display: flex;
    align-items: center;
    gap: 10px;
    min-height: 32px;
    color: var(--ink-2);
  }
  .folders .cut {
    flex: 1;
    font: 400 12.5px var(--mono);
  }
  .folders small {
    font-size: 12px;
  }
  .gone,
  .wrong {
    color: var(--bad);
  }
  @container (max-width: 560px) {
    .in {
      padding: 16px 14px 48px;
    }
  }
  @media (max-width: 640px) {
    .in {
      padding: 16px 14px 48px;
    }
    .grid {
      grid-template-columns: repeat(auto-fill, minmax(104px, 1fr));
      gap: 18px 12px;
    }
    .note {
      flex-wrap: wrap;
    }
  }
  /* What a cover says until its picture has come. */
  .blank {
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 14px 12px;
    overflow: hidden;
    color: var(--ink-4);
    font: 400 11px/1.35 var(--sans);
    text-align: left;
    border-left: 3px solid var(--path-mid);
  }
  .cover:has(> :global(canvas.here)) .blank {
    opacity: 0;
    transition: opacity var(--fast) var(--fast);
  }
  .blank b {
    display: -webkit-box;
    overflow: hidden;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 6;
    line-clamp: 6;
    color: var(--ink-3);
    font: 600 14px/1.25 var(--sans);
    letter-spacing: -0.01em;
  }
</style>

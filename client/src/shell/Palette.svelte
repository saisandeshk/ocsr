<script lang="ts">
  // One box for everything: a pasted link opens, words search your whole library, and every command is here too.
  // A lookup borrows the box for one thing, such as the files of the workspace.
  import { ChevronRight, Globe, Search } from "@lucide/svelte";
  import { flushSync } from "svelte";
  import { command, commands, keysOf, run } from "../core/commands.svelte";
  import { desk, identify, listed, openLink } from "../core/desk.svelte";
  import { link } from "../core/events.svelte";
  import { addresses } from "../core/link";
  import { finders, lookups, sourceViews, type Found } from "../core/registry";
  import { pieces } from "../../../shared/search";
  import { fail } from "../core/toast.svelte";
  import { pretty } from "../ui/tip";
  type Row = Omit<Found, "run"> & { run: (beside?: boolean) => unknown };
  type Group = { id: string; heading: string; rows: Row[] };
  let open = $state(false);
  let q = $state("");
  let only = $state("");
  let moved = false;
  let chosen = false;
  let groups = $state.raw<Group[]>([]);
  let at = $state(0);
  let el: HTMLDialogElement;
  let box = $state<HTMLInputElement>();
  let busy = $state(false);
  const flat = $derived(groups.flatMap((g) => g.rows));
  const start = (g: Group) => {
    let n = 0;
    for (const x of groups) {
      if (x === g) return n;
      n += x.rows.length;
    }
    return n;
  };
  const lookup = $derived(lookups.get(only));
  const pause = (ms: number) => new Promise<false>((done) => setTimeout(() => done(false), ms));
  // Commands chosen here lately come first.
  let lately: string[] = [];
  try {
    lately = JSON.parse(localStorage.getItem("ocsr:lately") || "[]");
  } catch {}
  const since = (id: string) => {
    const i = lately.indexOf(id);
    return i < 0 ? 99 : i;
  };
  // Asking again for what is already open goes to the next row, so that Ctrl+P, P, P walks through the last files.
  function show(text = "", mode = "") {
    if (el.open && mode && mode === only) return step(1);
    if (open) leave();
    only = mode;
    groups = [];
    q = typeof text === "string" ? text : "";
    moved = chosen = false;
    open = true;
    flushSync();
    el.showModal();
    box!.focus();
    if (!text) box!.select();
  }
  const leave = () => {
    if (!chosen) lookup?.leave?.();
  };
  const hide = () => el.close();
  /** A title without its number and its punctuation. */
  const plain = (s: string) =>
    s
      .toLowerCase()
      .replace(/^[\d.]+\s+/, "")
      .replace(/[^\p{L}\p{N}.]+/gu, " ")
      .trim();
  const match = (title: string, words: string[]) => {
    const t = title.toLowerCase();
    let s = 0;
    for (const w of words) {
      const i = t.indexOf(w);
      if (i < 0) return 0;
      s += i === 0 ? 6 : /\W/.test(t[i - 1]) ? 4 : 1;
    }
    return s / Math.sqrt(t.length);
  };
  /** What can be done changes while the palette is open: a workspace arrives, a program ends. */
  const able = $derived(
    open && !lookup
      ? Object.values(commands)
          .filter((c) => c.when?.() ?? true)
          .map((c) => c.id)
          .join(" ")
      : "",
  );
  /** Without the machine only what this window knows is found. That is said, and once it is back it is looked for again. */
  const away = $derived(!link.up && link.tries > 1);
  let asked = "";
  $effect(() => {
    if (!open) return void (asked = "");
    void able;
    void away;
    const text = q.trim();
    const mode = only;
    const stop = new AbortController();
    const own = lookup;
    // Another question starts at the top, and an Enter that waited was meant for the one before.
    if (asked !== `${mode}\n${q}`) {
      at = 0;
      waiting = null;
      el.querySelector("#found")?.scrollTo(0, 0);
    }
    asked = `${mode}\n${q}`;
    ready = "\0";
    const wait = setTimeout(
      async () => {
        if (own && !text.startsWith(">")) {
          const rows = await Promise.resolve(own.find(text, stop.signal)).catch(() => []);
          const by: Group[] = [];
          if (stop.signal.aborted) return;
          for (const r of rows) {
            const h = r.group ?? by.at(-1)?.heading ?? "";
            if (by.at(-1)?.heading !== h || !by.length) by.push({ id: h + by.length, heading: h, rows: [] });
            by.at(-1)!.rows.push(r);
          }
          groups = by;
          done(q);
          if (moved || text) flat[0]?.peek?.();
          return;
        }
        const words = text.replace(/^>/, "").toLowerCase().split(/\s+/).filter(Boolean);
        const found: Group[] = [];
        const cmds = Object.values(commands).filter((c) => (c.when?.() ?? true) && !["palette.open"].includes(c.id));
        const c = (
          words.length
            ? cmds
                .map((c) => {
                  const name = `${c.title} ${c.group || ""}`;
                  return [match(name, words) || match(`${name} ${c.also || ""}`, words) / 2, c] as const;
                })
                .filter((x) => x[0])
                .sort((a, b) => b[0] - a[0])
                .map((x) => x[1])
            : mode === "commands" || text
              ? [...cmds].sort((a, b) => since(a.id) - since(b.id))
              : cmds.filter((c) => keysOf(c.id) && c.where !== "code").sort((a, b) => since(a.id) - since(b.id))
        ).slice(0, mode === "commands" || text.startsWith(">") ? 200 : words.length ? 5 : 7);
        const commandRows: Group = {
          id: "commands",
          heading: "Commands",
          rows: c.map((c) => ({
            title: c.title,
            also: `${c.group ?? ""} ${c.also ?? ""}`.toLowerCase().split(" "),
            note: c.group,
            icon: c.icon || ChevronRight,
            keys: keysOf(c.id).split(" ")[0],
            run: () => {
              lately = [c.id, ...lately.filter((x) => x !== c.id)].slice(0, 30);
              try {
                localStorage.setItem("ocsr:lately", JSON.stringify(lately));
              } catch {}
              return run(c.id);
            },
          })),
        };
        if (mode === "commands" || text.startsWith(">")) {
          groups = c.length ? [commandRows] : [];
          return done(q);
        }
        const many = addresses(text);
        if (many.length > 1) {
          groups = [
            {
              id: "link",
              heading: "Open",
              rows: [
                {
                  title: `All ${many.length} links`,
                  note: desk.ws ? "a tab for each" : "in a new workspace",
                  icon: Globe,
                  run: () => openLink(text),
                },
                ...many.slice(0, 12).map((x) => ({
                  title: x.replace(/^https?:\/\/(www\.)?/, ""),
                  note: "only this one",
                  icon: Globe,
                  run: () => openLink(x),
                })),
              ],
            },
          ];
          return done(q);
        }
        const link = text ? await identify(text) : null;
        if (stop.signal.aborted) return;
        if (link)
          found.push({
            id: "link",
            heading: "Open",
            rows: [
              {
                title: link.title,
                note: `${sourceViews.get(link.kind)?.label || "Page"}${desk.ws ? "" : " · in a new workspace"}`,
                icon: sourceViews.get(link.kind)?.icon || Globe,
                run: () => openLink(text),
              },
              ...finders.flatMap((f) => f.link?.(link.url ?? "") ?? []),
            ],
          });
        if (mode === "link") {
          groups = found;
          return done(q);
        }
        busy = words.length > 0;
        type List = Group & { first?: boolean };
        const got: List[] = [];
        const all = Promise.all(
          finders
            .filter((f) => words.length || f.first)
            .map(async (f) => {
              const rows = (await Promise.resolve(f.find(text, stop.signal)).catch(() => [] as Found[])) as Row[];
              got.push({ id: f.id, heading: f.heading, first: f.first, rows });
            }),
        );
        // What you typed the name of comes first, wherever it is from: a workspace, a file, a lesson, a section of a
        // book, a command.
        const near = (r: Row | undefined) => {
          const title = plain(r?.title ?? "").replace(/^[\d.]+ /, "");
          return title === plain(text) ? 2 : title.startsWith(plain(text)) || r?.also?.includes(plain(text)) ? 1 : 0;
        };
        const named = (r: Row) => words.every((w) => r.title.toLowerCase().includes(w));
        // A sentence somebody remembers stands where it is found word for word, before what only has its words.
        const literal = (r: Row) =>
          words.length > 2 && ` ${plain(r.text ?? (r.passage ? r.title : ""))}`.includes(" " + plain(text));
        const best = (l: List) =>
          l.first && l.rows.some(named)
            ? 3
            : l.rows.some((r) => near(r) === 2)
              ? 2
              : near(l.rows[0]) || Number(l.rows.some(literal));
        const place = (id: string) => finders.findIndex((f) => f.id === id) >>> 0;
        const ranked = (lists: List[]) => {
          for (const l of lists) l.rows.sort((a, b) => Number(near(b) === 2) - Number(near(a) === 2));
          return lists.filter((l) => l.rows.length).sort((a, b) => best(b) - best(a) || place(a.id) - place(b.id));
        };
        // Some know their answer at once, others ask the server. Over a slow line the first do not wait for the last.
        const quick = await Promise.race([all.then(() => true), pause(200)]);
        if (stop.signal.aborted) return;
        if (!quick) {
          // Looking through all files, or a command that only sounds like it, is for when there is nothing better.
          const last = new Set(finders.filter((f) => f.order >= 90).map((f) => f.id)).add("commands");
          const now = ranked([...got, commandRows]).filter((l) => !last.has(l.id) || best(l));
          if (now.length || found.length) {
            groups = [...found, ...now];
            if (!waiting) ready = q;
          }
          // An Enter that was pressed blindly gets the best of all, unless that takes too long.
          const long = setTimeout(() => done(q), 1300);
          await all;
          clearTimeout(long);
          if (stop.signal.aborted) return;
          if (!waiting && ready === q) {
            // What comes late goes below: nothing moves away under a finger.
            const here = new Set(groups.map((g) => g.id));
            groups = [...groups, ...ranked([...got, commandRows].filter((l) => !here.has(l.id)))];
            busy = false;
            return done(q);
          }
        }
        busy = false;
        found.push(...ranked([...got, commandRows]));
        groups = found;
        done(q);
      },
      q && !own ? 70 : 0,
    );
    return () => {
      clearTimeout(wait);
      stop.abort();
      busy = false;
    };
  });
  // Enter pressed before the answer to the last letter is in waits for it, so that fast fingers get what they typed.
  let ready = "";
  let waiting: null | { beside: boolean } = null;
  const done = (text: string) => {
    ready = text;
    if (waiting) {
      const { beside } = waiting;
      waiting = null;
      void pick(flat[0], beside);
    }
  };
  const enter = (beside: boolean) => {
    if (ready === q) void pick(flat[at], beside);
    else waiting = { beside };
  };
  async function pick(r?: Row, beside = false) {
    if (!r) return;
    chosen = true;
    hide();
    try {
      await r.run(beside);
    } catch (e) {
      fail(e);
    }
  }
  function step(by: number) {
    const n = flat.length;
    if (!n) return;
    at = (at + by + n) % n;
    moved = true;
    flat[at].peek?.();
    requestAnimationFrame(() => el.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: "nearest" }));
  }
  function key(e: KeyboardEvent) {
    if (e.key === "ArrowDown" || (e.ctrlKey && e.key === "n")) step(1);
    else if (e.key === "ArrowUp" || (e.ctrlKey && e.key === "p")) step(-1);
    else if (e.key === "PageDown") step(Math.min(10, flat.length - 1 - at));
    else if (e.key === "PageUp") step(-Math.min(10, at));
    else if (e.key === "Enter") enter(e.ctrlKey || e.metaKey);
    else return;
    e.preventDefault();
    e.stopPropagation();
  }
  // The letters that matched stand out.
  const parts = (r: Row) => {
    if (!r.marks?.length) return [{ text: r.title, on: false }];
    const on = new Set(r.marks);
    const out: { text: string; on: boolean }[] = [];
    for (let i = 0; i < r.title.length; i++) {
      const l = out.at(-1);
      if (l?.on === on.has(i)) l.text += r.title[i];
      else out.push({ text: r.title[i], on: on.has(i) });
    }
    return out;
  };
  command(
    { id: "palette.open", title: "Search", keys: "Mod+K", run: (t, lookup) => show(t, lookup) },
    {
      id: "palette.commands",
      title: "All commands",
      group: "Help",
      keys: "Mod+Shift+P F1",
      run: () => show("", "commands"),
    },
    {
      id: "link.open",
      title: "Open a link",
      group: "Sources",
      keys: "Mod+L",
      icon: Globe,
      run: () => show("", "link"),
    },
  );
</script>

<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
<dialog
  bind:this={el}
  class="sheet"
  aria-label="Search"
  onclose={() => {
    if (el.open) return; // this comes late: a command chosen here may have opened it again
    leave();
    open = false;
  }}
  onpointerdown={(e) => {
    if (e.target === el) hide();
  }}
>
  {#if open}<div class="in">
      <label>
        <Search size={17} strokeWidth={1.75} /><input
          bind:this={box}
          bind:value={q}
          onkeydown={key}
          onpaste={listed((t) => (q = t))}
          placeholder={lookup
            ? lookup.placeholder
            : only === "link"
              ? "Paste a link, or several"
              : only === "commands"
                ? "Find a command"
                : "Search lessons, books and commands, or paste a link"}
          spellcheck="false"
          autocomplete="off"
          role="combobox"
          aria-expanded="true"
          aria-controls="found"
          aria-activedescendant={flat.length ? "f" + at : undefined}
        />
      </label>
      <div id="found" role="listbox">
        {#each groups as g (g.id)}{const s = $derived(start(g))}{#if g.heading}<p class="label">{g.heading}</p>{:else}<i
            ></i>{/if}{#each g.rows as r, i}<button
              id={"f" + (s + i)}
              class={{ tall: r.text }}
              role="option"
              aria-selected={s + i === at}
              tabindex="-1"
              data-path={r.path}
              onpointermove={() => (at = s + i)}
              onclick={(e) => pick(r, e.ctrlKey || e.metaKey)}
            >
              {#if r.sign}<span class="mark">{r.sign}</span>{:else}<span class="ic">
                  {#if r.icon}<r.icon size={15} strokeWidth={1.75} />{/if}
                </span>{/if}<span class="cut" style:padding-left={r.depth ? r.depth * 14 + "px" : undefined}>
                {#each parts(r) as p}{#if p.on}<b>{p.text}</b>{:else}{p.text}{/if}{/each}
              </span>{#if r.text}<span class="passage">
                  {#each pieces(r.text) as [t, on]}{#if on}<b>{t}</b>{:else}{t}{/if}{/each}
                </span>{/if}{#if r.note}<small class="cut">{r.note}</small>{/if}{#if r.keys}<kbd>
                  {pretty(r.keys)}
                </kbd>{/if}
            </button>{/each}{:else}{#if (q.trim() || lookup?.empty) && !busy && !(away && !only)}<p class="none">
              {lookup
                ? (!q.trim() && lookup.empty) || lookup.none || "Nothing matches that."
                : only === "link"
                  ? "That does not look like an address."
                  : "Nothing matches that."}
            </p>{/if}{/each}{#if away && !only && q.trim()}<p class="none">
            Your machine is not answering. Its library is searched when it is back.
          </p>{/if}
      </div>
    </div>{/if}
</dialog>

<style>
  dialog {
    width: min(640px, calc(100vw - 32px));
    max-width: none;
    max-height: none;
    margin: 11vh auto auto;
    padding: 0;
    background: none;
    box-shadow: none;
  }
  .in {
    border-radius: var(--r-4);
    background: var(--raised);
    box-shadow: var(--shadow);
    overflow: hidden;
  }
  label {
    display: flex;
    align-items: center;
    gap: 12px;
    height: 52px;
    padding: 0 16px;
    color: var(--ink-4);
  }
  input {
    flex: 1;
    min-width: 0;
    height: 100%;
    border: 0;
    background: none;
    outline: none;
    color: var(--ink);
    font: 400 16px var(--sans);
    letter-spacing: -0.01em;
  }
  #found {
    max-height: min(56vh, 480px);
    overflow: auto;
    padding: 0 6px 6px;
  }
  #found:not(:empty) {
    border-top: 1px solid var(--line-2);
  }
  .label {
    padding: 12px 10px 6px;
  }
  .tall {
    display: grid !important;
    grid-template-columns: 15px minmax(0, auto) minmax(0, 1fr) auto;
    gap: 1px 11px !important;
    height: auto !important;
    padding: 7px 10px 8px !important;
  }
  .tall .passage {
    grid-column: 2 / -1;
    grid-row: 2;
    display: -webkit-box;
    overflow: hidden;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    color: var(--ink-3);
    font: 400 12.5px/1.5 var(--sans);
    text-align: left;
  }
  .tall .passage b {
    color: var(--ink);
    font-weight: 600;
  }
  .tall small {
    max-width: 100%;
    justify-self: end;
  }
  button {
    display: flex;
    align-items: center;
    gap: 11px;
    width: 100%;
    height: 34px;
    padding: 0 10px;
    border-radius: var(--r-2);
    color: var(--ink-2);
    font: 400 13.5px/1.45 var(--sans);
    scroll-margin: 34px 0 8px;
  }
  [aria-selected="true"] {
    background: var(--press);
    color: var(--ink);
  }
  .ic {
    display: grid;
    color: var(--ink-4);
  }
  [aria-selected="true"] .ic,
  [data-path] .ic {
    color: var(--path);
  }
  small {
    margin-left: auto;
    padding-left: 16px;
    font: 400 12px/1.45 var(--sans);
    color: var(--ink-4);
    max-width: 45%;
  }
  kbd {
    font: 500 10.5px/1 var(--mono);
    color: var(--ink-4);
  }
  small + kbd {
    margin-left: 4px;
  }

  .cut:nth-of-type(2) {
    flex: 0 1 auto;
    line-height: 1.3;
  }
  b {
    color: var(--ink);
    font-weight: 650;
  }
  .mark {
    flex: none;
    width: 15px;
    text-align: center;
    font: 600 8.5px/1 var(--mono);
    color: var(--ink-4);
    letter-spacing: -0.03em;
  }
  [aria-selected="true"] .mark {
    color: var(--path);
  }
  #found i {
    display: block;
    height: 6px;
  }
  .none {
    padding: 18px 12px;
    color: var(--ink-3);
  }
</style>

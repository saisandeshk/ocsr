<script lang="ts">
  // One box: a pasted link or a name starts a workspace, and what you already have, or a station, is found on the way.
  import { ArrowUpRight, Milestone, Plus, Search } from "@lucide/svelte";
  import type { Source, WorkspaceCard } from "../../../../shared/types";
  import { langName, langOf, langSign } from "../../../../shared/syntax";
  import { api } from "../../core/api";
  import { roadmap, standingOf } from "../../core/atlas.svelte";
  import { identify, listed, make, openLink } from "../../core/desk.svelte";
  import { addresses } from "../../core/link";
  import { finders } from "../../core/registry";
  import { go } from "../../core/router.svelte";
  import { fail } from "../../core/toast.svelte";
  import { follow, listOf, read } from "../course/course.svelte";
  import { search } from "../map/search";
  import { named as coursesNamed, see } from "../shelf/shelf.svelte";
  import Station from "../topic/Station.svelte";
  import { inside, match } from "./words";
  let {
    list,
    big = false,
    onenter,
  }: {
    list: WorkspaceCard[];
    big?: boolean;
    /** Enter in the empty box. */ onenter?: () => void;
  } = $props();
  type Row = {
    id: string;
    title: string;
    note: string;
    path?: string;
    sign?: string;
    station?: string;
    icon?: typeof Plus;
    run: () => unknown;
  };
  let q = $state("");
  let at = $state(0);
  let open = $state(false);
  let busy = $state(false);
  let link = $state.raw<{ q: string; s: Omit<Source, "id"> } | null>(null);
  /** The course that is on the pasted page. */
  let course = $state.raw<{ q: string; says: string } | null>(null);
  let box: HTMLInputElement;
  const id = $props.id();
  const text = $derived(q.trim());
  $effect(() => {
    const t = text;
    if (t)
      void identify(t).then(
        (s) => {
          if (t !== text) return;
          link = s && { q: t, s };
          if (s?.kind === "site" || listOf(s?.url ?? "")) void look(t, s!.url!);
        },
        () => {},
      );
  });
  /** Whether it is a course is known when the machine has read it. */
  async function look(t: string, url: string) {
    await new Promise((f) => setTimeout(f, 400)); // somebody may be typing the address
    if (t !== text) return;
    const [{ summary, SURE }, got] = await Promise.all([
      import("../../../../shared/course"),
      read(listOf(url) ?? url).catch(() => null),
    ]);
    if (t === text && got && got.course.sure >= SURE) course = { q: t, says: summary(got.course.stages) };
  }
  /** The name of a program: whoever types "list.c" wants to write it. */
  const file = $derived(/^\w[\w.+-]*\.\w+$/.test(text) && langOf(text) !== "text" ? text : "");
  /** Enter can come before a pasted link has been recognised as one. */
  async function begin() {
    const name = text;
    const first = file;
    if (await openLink(name)) return;
    const { id, again } = await make({ name: first.replace(/\.\w+$/, "") || name });
    if (first && !again) {
      const [{ starters }, { ide }] = await Promise.all([import("../../ide/starters"), import("../../ide/ide.svelte")]);
      const s = /\.h(pp)?$/.test(first) ? undefined : starters[langOf(first)];
      await api.put(`/workspaces/${id}/file/${encodeURIComponent(first)}`, { text: s?.text ?? "" });
      const group = { tabs: [first], active: first, places: s?.at ? { [first]: [...s.at, 1] } : {} };
      await api.patch("/workspaces/" + id, {
        ide: { tabs: [first], active: first, groups: [group] },
        side: "code",
      });
      ide.ahead.expect(first);
    }
    go("/w/" + id);
  }
  const rows = $derived.by((): Row[] => {
    if (!text) return [];
    const many = addresses(text).length;
    if (many > 1)
      return [
        {
          id: "links",
          title: `Open all ${many} links`,
          note: "In a new workspace, a tab for each",
          icon: ArrowUpRight,
          run: () => openLink(text),
        },
      ];
    if (link?.q === text) {
      const { url = "", title } = link.s;
      const list = listOf(url);
      const open: Row = {
        id: "link",
        title,
        note: list ? "Open the video" : "Open in a new workspace",
        icon: ArrowUpRight,
        run: () => openLink(text),
      };
      const found = course?.q === text ? course : null;
      const all: Row = {
        id: "course",
        title: list ? "Follow the whole playlist" : "Follow it as a course",
        note: found?.says ?? "",
        icon: Milestone,
        run: () => follow(list ?? url),
      };
      const more = finders.flatMap((f): Row[] => {
        const x = f.id !== "course" && f.link?.(url);
        return x
          ? [{ id: f.id, title: x.title, note: x.note ?? "", icon: x.icon as typeof Plus, run: () => x.run() }]
          : [];
      });
      // An address of nothing but a list can only mean the list.
      return !list
        ? [open, ...(found ? [all] : []), ...more]
        : new URL(url).searchParams.has("v")
          ? [open, all]
          : [all, open];
    }
    const { named, other } = match(list, text);
    const card = (w: WorkspaceCard): Row => ({
      id: w.id,
      title: w.name,
      note: inside(w)[0] ?? "",
      path: w.path || "none",
      sign: roadmap.path(w.path)?.code,
      run: () => go("/w/" + w.id),
    });
    const stations = roadmap.atlas
      ? search(roadmap.atlas, text, 4).map((m): Row => ({
          id: "at:" + m.id,
          title: m.title,
          note: m.line ? "Line" : (roadmap.path(m.path)?.name ?? ""),
          path: m.path,
          ...(m.line ? { sign: roadmap.path(m.id)?.code } : { station: m.id }),
          run: () => go(m.line ? "/map/" + m.id : "/topic/" + m.id),
        }))
      : [];
    const courses = coursesNamed(text)
      .slice(0, 3)
      .map((r): Row => ({
        id: "course:" + r.id,
        title: r.title,
        note: "Course",
        path: r.path,
        sign: roadmap.path(r.path)?.code,
        run: () => see(r),
      }));
    // Typed out in full, a station is meant, and all there is about it comes with it.
    const meant = (r: Row) => r.title.toLowerCase() === text.toLowerCase();
    return [
      ...named.slice(0, 4).map(card),
      ...stations.filter(meant),
      ...courses.filter(meant),
      file
        ? {
            id: "new",
            title: file,
            note: `Write it, in ${langName[langOf(file)]}`,
            sign: langSign[langOf(file)],
            run: begin,
          }
        : { id: "new", title: text, note: "Start a new workspace", icon: Plus, run: begin },
      ...other.slice(0, 4).map(card),
      ...courses.filter((r) => !meant(r)),
      ...stations.filter((r) => !meant(r)),
    ];
  });
  async function pick(r?: Row) {
    if (!r || busy) return;
    busy = true;
    try {
      await r.run();
    } catch (e) {
      fail(e);
    } finally {
      busy = false;
    }
  }
  function key(e: KeyboardEvent) {
    if (e.isComposing) return;
    const n = rows.length || 1;
    if (e.key === "Enter") {
      if (text) void pick(rows[at]);
      else onenter?.();
    } else if (e.key === "ArrowDown") {
      if (!text) return; // down to the lines of the page (ui/quick.ts)
      at = (at + 1) % n;
      open = true;
    } else if (e.key === "ArrowUp" && text) at = (at - 1 + n) % n;
    else if (e.key === "Escape" && q) q = "";
    else return;
    e.preventDefault();
    e.stopPropagation();
  }
  /** This page has one field, so what is typed or pasted while nothing has the keys is meant for it. */
  function stray(e: KeyboardEvent) {
    if (e.defaultPrevented || e.altKey || document.activeElement !== document.body) return;
    if (e.ctrlKey || e.metaKey ? e.key === "v" : /^\S$/.test(e.key)) box.focus();
  }
</script>

<svelte:window onkeydown={stray} />
<div class={["start", { big }]}>
  <label class="field big">
    <Search size={big ? 18 : 16} strokeWidth={1.75} /><!-- svelte-ignore a11y_autofocus --><input
      bind:this={box}
      bind:value={q}
      data-walk
      autofocus
      maxlength="4000"
      oninput={() => {
        at = 0;
        open = true;
      }}
      onfocus={() => (open = true)}
      onblur={() => (open = false)}
      onkeydown={key}
      onpaste={listed((t) => {
        q = t;
        at = 0;
        open = true;
      })}
      placeholder="Paste a link, or name something new"
      aria-label="Paste a link, or name something new"
      spellcheck="false"
      autocomplete="off"
      role="combobox"
      aria-expanded={open && rows.length > 0}
      aria-controls="{id}-list"
      aria-activedescendant={rows.length ? `${id}-${at}` : undefined}
    />
  </label>
  {#if open && rows.length}<ul id="{id}-list" class="sheet" role="listbox">
      {#each rows as r, i (r.id)}<li
          id="{id}-{i}"
          role="option"
          aria-selected={i === at}
          data-path={r.path}
          onpointermove={() => (at = i)}
          onpointerdown={(e) => {
            e.preventDefault();
            if (e.button === 0) void pick(r);
          }}
        >
          <span class="ic">
            {#if r.station}<Station state={standingOf(r.station).state} ground="var(--raised)" />{:else if r.sign}<span
                class="sign small"
              >
                {r.sign}
              </span>{:else if r.icon}<r.icon size={15} strokeWidth={1.75} />{:else}<i></i>{/if}
          </span><span class="cut">{r.title}</span><small class="cut">{r.note}</small>
        </li>{/each}
    </ul>{/if}
</div>

<style>
  .start {
    position: relative;
  }
  .start.big label {
    height: 56px;
    padding: 0 18px;
  }
  .start.big input {
    font-size: 15.5px;
  }
  ul {
    position: absolute;
    z-index: 6;
    left: 0;
    right: 0;
    top: calc(100% + 6px);
    padding: 5px;
  }
  li {
    display: flex;
    align-items: center;
    gap: 10px;
    height: 36px;
    padding: 0 10px;
    border-radius: var(--r-2);
    color: var(--ink-2);
    font-size: 13.5px;
  }
  li[aria-selected="true"] {
    background: var(--press);
    color: var(--ink);
  }
  .ic {
    display: grid;
    place-items: center;
    flex: none;
    width: 16px;
    color: var(--ink-4);
  }
  .ic i {
    width: 7px;
    height: 7px;
    border-radius: 2px;
    background: var(--line-3);
  }
  li > .cut:nth-child(2) {
    flex: 0 1 auto;
  }
  small {
    flex: 1 1 60px;
    font-size: 12.5px;
    color: var(--ink-4);
    text-align: right;
  }
</style>

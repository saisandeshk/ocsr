<script lang="ts">
  // The files of the workspace. A click opens a preview, a double click keeps it. Ctrl and Shift select several.
  // Drag to move, drag in from the laptop, F2 renames, Delete deletes (and can be undone). Only the rows in view are drawn.
  import {
    ChevronRight,
    ClipboardCopy,
    Copy,
    Download,
    FilePlus,
    Footprints,
    FolderPlus,
    History,
    PackageOpen,
    Pencil,
    RotateCcw,
    Trash2,
  } from "@lucide/svelte";
  import { untrack } from "svelte";
  import { isPacked } from "../../../shared/take";
  import type { Entry } from "../../../shared/types";
  import { langOf, langSign } from "../../../shared/syntax";
  import { api, enc } from "../core/api";
  import { run } from "../core/commands.svelte";
  import { desk } from "../core/desk.svelte";
  import { emit } from "../core/events.svelte";
  import { fail, toast } from "../core/toast.svelte";
  import Button from "../ui/Button.svelte";
  import Dialog from "../ui/Dialog.svelte";
  import { grab } from "../ui/grab";
  import Menu, { type Item } from "../ui/Menu.svelte";
  import { git } from "./git.svelte";
  import { ide } from "./ide.svelte";
  import { bring } from "./upload";
  import { size } from "./views";
  let { onopen }: { onopen?: () => void } = $props();
  type Row = { e: Entry; depth: number } | { naming: true; depth: number };
  type Naming = { in: string; kind: "file" | "folder" | "rename"; path?: string; value: string };
  const ROW = 25;
  const parent = (p: string) => p.split("/").slice(0, -1).join("/");
  const join = (a: string, b: string) => (a ? a + "/" + b : b);
  // Folders are open unless closed; in a tree that was large to begin with it is the other way round.
  let large = $state<boolean>();
  let set = $state<Record<string, boolean>>({ ...desk.ws?.ide.folders });
  $effect(() => {
    if (large === undefined && ide.tree.length) large = ide.known.size > 400;
  });
  const isOpen = (p: string) => set[p] ?? !(large ?? (ide.tree.length > 0 && ide.known.size > 400));
  const turn = (p: string, open: boolean) => {
    if (open && ide.known.get(p)?.rest) void ide.expand(p);
    set[p] = open;
    if (desk.ws) desk.set({ ide: { ...desk.ws.ide, folders: $state.snapshot(set) } });
  };
  let at = $state("");
  let from = "";
  let chosen = $state.raw(new Set<string>());
  let naming = $state<Naming | null>(null);
  let wrong = $state("");
  let over = $state<string | null>(null);
  let top = $state(0);
  let high = $state(400);
  let list = $state<HTMLElement>();
  let menu: Menu;
  let doomed = $state.raw<Entry[]>([]);
  let asking = $state(false);
  /** What the server said about the first of them. */ let why = $state("");
  let focused = $state(false);
  /** A row that only says that there is more. */
  const blind = (e: Entry) => !!(e.more || e.odd);
  const rows = $derived.by(() => {
    const out: Row[] = [];
    const n = naming;
    const walk = (l: Entry[], depth: number, where: string) => {
      if (n && n.kind !== "rename" && n.in === where) out.push({ naming: true, depth });
      for (const e of l) {
        out.push({ e, depth });
        if (e.dir && isOpen(e.path)) walk(e.children || [], depth + 1, e.path);
      }
    };
    walk(ide.tree, 0, "");
    return out;
  });
  const first = $derived(Math.max(0, Math.floor(top / ROW) - 10));
  const last = $derived(Math.min(rows.length, first + Math.ceil(high / ROW) + 20));
  const index = (p: string) => rows.findIndex((r) => "e" in r && r.e.path === p);
  const picked = () => (chosen.size ? [...chosen] : at ? [at] : []).map((p) => ide.known.get(p)).filter((e) => !!e);
  // Things inside a chosen folder go with it.
  const outer = (l: Entry[]) => l.filter((e) => !l.some((x) => x !== e && e.path.startsWith(x.path + "/")));
  function see(i: number) {
    if (!list || i < 0) return;
    const y = i * ROW;
    if (y < list.scrollTop) list.scrollTop = y - 4;
    else if (y + ROW > list.scrollTop + list.clientHeight) list.scrollTop = y + ROW - list.clientHeight + 4;
  }
  function go(p: string, extend = false) {
    at = p;
    if (extend) {
      const a = index(from || p);
      const b = index(p);
      chosen = new Set(
        rows.slice(Math.min(a, b), Math.max(a, b) + 1).flatMap((r) => ("e" in r && !blind(r.e) ? [r.e.path] : [])),
      );
    } else {
      from = p;
      chosen = new Set();
    }
    see(index(p));
  }
  export const focus = () => list?.focus();
  export function reveal(path: string, take = false) {
    const parts = path.split("/");
    if (take) list?.focus();
    for (let i = 1; i < parts.length; i++) {
      const p = parts.slice(0, i).join("/");
      if (!isOpen(p)) turn(p, true);
    }
    at = from = path;
    chosen = new Set();
    requestAnimationFrame(() => {
      const i = index(path);
      if (list && (i * ROW < list.scrollTop || (i + 1) * ROW > list.scrollTop + list.clientHeight))
        list.scrollTop = i * ROW - list.clientHeight / 2;
    });
  }
  $effect(() => {
    const p = ide.active;
    if (p && ide.tab && !ide.tab.virtual) {
      ide.tree;
      untrack(() => {
        if (!ide.known.has(p)) ide.cut && p[0] !== "/" && void ide.expand(parent(p));
        else if (p !== at) reveal(p);
      });
    }
  });

  function press(m: MouseEvent, e: Entry) {
    if (blind(e)) return;
    if (m.shiftKey) return go(e.path, true);
    if (m.ctrlKey || m.metaKey) {
      const s = new Set(chosen.size ? chosen : at ? [at] : []);
      if (s.has(e.path)) s.delete(e.path);
      else s.add(e.path);
      chosen = s;
      at = from = e.path;
      return;
    }
    go(e.path);
    if (e.dir) turn(e.path, !isOpen(e.path));
    else {
      void ide.open(e.path, { preview: true, focus: false });
      onopen?.();
    }
  }
  export function add(kind: "file" | "folder", where = "") {
    if (where) turn(where, true);
    wrong = "";
    naming = { in: where, kind, value: "" };
    requestAnimationFrame(() => see(rows.findIndex((r) => "naming" in r)));
  }
  export const rename = (path: string) => {
    wrong = "";
    naming = { in: "", kind: "rename", path, value: path.split("/").pop()! };
  };
  // A name is checked while it is typed. Slashes make folders.
  function check(v: string): string {
    const n = naming!;
    const name = v.trim().replace(/^\/+|\/+$/g, "");
    const to = join(n.kind === "rename" ? parent(n.path!) : n.in, name);
    if (!name || (n.kind === "rename" && to === n.path)) return "";
    if (name.split("/").some((p) => p === "." || p === ".." || !p.trim())) return "That is not a name.";
    if (/[\0-\x1f]/.test(name) || name.split("/").some((p) => new TextEncoder().encode(p).length > 255))
      return "That name is too long or has signs a file cannot have.";
    if (to.split("/")[0] === ".ocsr") return "ocsr keeps its own things there.";
    if (ide.known.has(to)) return `${name} is already here.`;
    return "";
  }
  async function name(value: string, leaving = false) {
    const n = naming;
    const v = value.trim().replace(/^\/+|\/+$/g, "");
    if (!n) return;
    if ((wrong = check(value)) && !leaving) return;
    naming = null;
    const bad = !!wrong;
    wrong = "";
    if (!v || bad) return void (leaving || list?.focus());
    const to = join(n.kind === "rename" ? parent(n.path!) : n.in, v);
    try {
      if (n.kind === "rename") {
        if (to !== n.path) await ide.act({ do: "move", path: n.path!, to });
      } else if (n.kind === "folder") await ide.act({ do: "folder", path: to });
      else {
        await ide.write({ [to]: "" });
        onopen?.();
      }
      reveal(to);
      if (n.kind !== "file" && !leaving) list?.focus();
    } catch (e) {
      fail(e);
    }
  }
  // Deleting is quick, because it can be taken back. Only what is too large to keep a copy of is asked about.
  const heavy = (e: Entry): Entry[] => (e.dir ? (e.children || []).flatMap(heavy) : e.size > 64 << 20 ? [e] : []);
  async function remove(l: Entry[], sure = false) {
    l = outer(l);
    if (!l.length) return;
    why = "";
    if (!sure && l.some((e) => heavy(e).length)) {
      doomed = l;
      asking = true;
      return;
    }
    const i = index(l[0].path);
    const id = desk.ws!.id;
    const what = l.length === 1 ? l[0].name : `${l.length} items`;
    const inside = (p: string) => l.some((e) => p === e.path || p.startsWith(e.path + "/"));
    for (const e of l)
      try {
        await ide.act({ do: "delete", path: e.path, sure });
      } catch (x: any) {
        if (x.status !== 413 || sure) throw x;
        doomed = l.slice(l.indexOf(e)); // those before it are gone already, and can come back
        why = x.message;
        asking = true;
        return;
      }
    if (sure) return void toast(`Deleted ${what} for good`);
    chosen = new Set();
    const next = rows[Math.min(i, rows.length - 1)];
    if (next && "e" in next) at = from = next.e.path;
    toast(`Deleted ${what}`, {
      ms: 12_000,
      action: {
        label: "Undo",
        run: async () => {
          try {
            const all = (await api.get<{ id: number; path: string }[]>(`/history/${id}/deleted`)).filter((x) =>
              inside(x.path),
            );
            for (const x of all) await api.post(`/history/${id}/restore`, { id: x.id });
            for (const e of l) if (e.dir && !ide.known.has(e.path)) await ide.act({ do: "folder", path: e.path });
            await ide.refresh();
            if (l.length === 1 && !l[0].dir) await ide.open(l[0].path);
          } catch (e) {
            fail(e);
          }
        },
      },
    });
  }
  async function duplicate(e: Entry) {
    const dot = e.dir ? -1 : e.name.lastIndexOf(".");
    const stem = dot > 0 ? e.name.slice(0, dot) : e.name;
    const ext = dot > 0 ? e.name.slice(dot) : "";
    let to = "";
    let n = 2;
    do to = join(parent(e.path), `${stem}-${n++}${ext}`);
    while (ide.known.has(to));
    await ide.act({ do: "copy", path: e.path, to });
    reveal(to);
    if (!e.dir) await ide.open(to);
  }
  const items = (): Item[] => {
    const l = picked();
    const e = l.length === 1 ? l[0] : null;
    const where = e ? (e.dir ? e.path : parent(e.path)) : "";
    if (l.length > 1)
      return [
        {
          label: `Copy ${l.length} paths`,
          icon: ClipboardCopy,
          run: () => void navigator.clipboard.writeText(l.map((e) => e.path).join("\n")),
        },
        "line",
        {
          label: `Delete ${l.length} items`,
          icon: Trash2,
          keys: "Delete",
          danger: true,
          run: () => void remove(l).catch(fail),
        },
      ];
    return [
      { label: "New file", icon: FilePlus, run: () => add("file", where) },
      { label: "New folder", icon: FolderPlus, run: () => add("folder", where) },
      ...(e
        ? ([
            "line",
            { label: "Rename", icon: Pencil, keys: "F2", run: () => rename(e.path) },
            { label: "Duplicate", icon: Copy, run: () => void duplicate(e).catch(fail) },
            { label: "Copy path", icon: ClipboardCopy, run: () => void navigator.clipboard.writeText(e.path) },
            ...(e.dir
              ? [{ label: "Show me around", icon: Footprints, run: () => run("walk.open", e.path) }]
              : [
                  {
                    label: "Download",
                    icon: Download,
                    run: () => void open(`/api/workspaces/${desk.ws!.id}/file/${enc(e.path)}?raw=1&download=1`),
                  },
                  ...(isPacked(e.name)
                    ? [{ label: "Unpack", icon: PackageOpen, run: () => emit("unpack", { path: e.path }) }]
                    : []),
                  { label: "History", icon: History, run: () => run("history.open", e.path) },
                ]),
          ] as Item[])
        : []),
      ...(l.length
        ? ([
            "line",
            {
              label: "Delete",
              icon: Trash2,
              keys: "Delete",
              danger: true,
              run: () => void remove(l).catch(fail),
            },
          ] as Item[])
        : ([
            "line",
            { label: "Bring back a deleted file", icon: RotateCcw, run: () => run("history.deleted") },
          ] as Item[])),
    ];
  };
  async function drop(d: DragEvent) {
    d.preventDefault();
    d.stopPropagation();
    const to = over ?? "";
    over = null;
    const moved = d.dataTransfer!.getData("ocsr/paths");
    try {
      if (moved) {
        for (const p of JSON.parse(moved) as string[]) {
          const next = join(to, p.split("/").pop()!);
          if (next === p || to === p || to.startsWith(p + "/")) continue;
          if (ide.known.has(next)) {
            toast(`${p.split("/").pop()} is already there.`, { kind: "bad" });
            continue;
          }
          await ide.act({ do: "move", path: p, to: next });
        }
        chosen = new Set();
        if (to) turn(to, true);
        return;
      }
      const made = await bring(d.dataTransfer!, to);
      if (made.length) {
        if (to) turn(to, true);
        reveal(made[0]);
        if (made.length === 1) await ide.open(made[0], { preview: true, focus: false });
      }
    } catch (x) {
      fail(x);
    }
  }
  // Rows come and go while scrolling, so the list has the focus, not a row. Taking it at the press of the button would stop a drag.
  const hold = () => list?.focus({ preventScroll: true });
  const target = (r: Row) => ("e" in r && !blind(r.e) ? (r.e.dir ? r.e.path : parent(r.e.path)) : "");
  let typed = "";
  let when = 0;
  function key(k: KeyboardEvent) {
    if (naming) return;
    const i = index(at);
    const e = ide.known.get(at);
    const entry = (n: number) => {
      for (let j = n; j >= 0 && j < rows.length; j += n > i ? 1 : -1) {
        const r = rows[j];
        if ("e" in r && !blind(r.e)) return r.e.path;
      }
    };
    const move = (n: number) => {
      const p = entry(Math.max(0, Math.min(rows.length - 1, n)));
      if (p) go(p, k.shiftKey);
    };
    const page = Math.max(1, Math.floor(high / ROW) - 1);
    if (k.key === "ArrowDown") move(i + 1);
    else if (k.key === "ArrowUp") move(i < 0 ? 0 : i - 1);
    else if (k.key === "PageDown") move(i + page);
    else if (k.key === "PageUp") move(i - page);
    else if (k.key === "Home") move(0);
    else if (k.key === "End") move(rows.length - 1);
    else if (k.key === "ArrowRight" && e?.dir) isOpen(at) ? move(i + 1) : turn(at, true);
    else if (k.key === "ArrowLeft" && e) {
      if (e.dir && isOpen(at)) turn(at, false);
      else if (parent(at)) go(parent(at));
    } else if (k.key === "Enter" && e) {
      if (e.dir) turn(at, !isOpen(at));
      else {
        void ide.open(at);
        onopen?.();
      }
    } else if (k.key === " " && e && !e.dir) void ide.open(at, { preview: true, focus: false });
    else if (k.key === "F2" && e) rename(at);
    else if (k.key === "Delete" || (k.key === "Backspace" && k.metaKey)) void remove(picked()).catch(fail);
    else if (k.key.toLowerCase() === "a" && (k.ctrlKey || k.metaKey))
      chosen = new Set(rows.flatMap((r) => ("e" in r && !blind(r.e) ? [r.e.path] : [])));
    else if (k.key === "Escape") {
      if (chosen.size) chosen = new Set();
      else ide.editor?.focus();
    } else if (k.key.length === 1 && /\S/.test(k.key) && !k.ctrlKey && !k.altKey && !k.metaKey) {
      typed = Date.now() - when < 700 ? typed + k.key.toLowerCase() : k.key.toLowerCase();
      when = Date.now();
      const all = rows.flatMap((r) => ("e" in r && !blind(r.e) ? [r.e] : []));
      const s = all.findIndex((x) => x.path === at) + (typed.length > 1 ? 0 : 1);
      const hit = [...all.slice(s), ...all.slice(0, s)].find((x) => x.name.toLowerCase().startsWith(typed));
      if (hit) go(hit.path);
    } else return;
    k.preventDefault();
    k.stopPropagation();
  }
</script>

<div class="files" role="region" aria-label="Files">
  <header>
    <span class="label">Files</span><Button
      look="quiet"
      size="s"
      icon={FilePlus}
      label="New file"
      onclick={() => add("file", target(rows[index(at)] ?? { naming: true, depth: 0 }))}
    /><Button
      look="quiet"
      size="s"
      icon={FolderPlus}
      label="New folder"
      onclick={() => add("folder", target(rows[index(at)] ?? { naming: true, depth: 0 }))}
    />
  </header>
  <div
    class={["list", { over: over === "" }]}
    role="tree"
    tabindex="0"
    aria-label="Files"
    aria-multiselectable="true"
    aria-activedescendant={index(at) >= 0 ? "file-" + index(at) : undefined}
    bind:this={list}
    bind:clientHeight={high}
    onscroll={(e) => (top = e.currentTarget.scrollTop)}
    onkeydown={key}
    onfocus={() => {
      focused = true;
      if (!at && rows[0] && "e" in rows[0]) at = rows[0].e.path;
    }}
    onblur={() => (focused = false)}
    oncontextmenu={(e) => {
      e.preventDefault();
      if (e.target === e.currentTarget || (e.target as HTMLElement).classList.contains("all")) {
        at = "";
        chosen = new Set();
      }
      menu.openAt(e.clientX, e.clientY);
    }}
    onclick={(e) => {
      if (e.target === e.currentTarget) chosen = new Set();
    }}
    ondragover={(e) => {
      e.preventDefault();
      if (e.target === e.currentTarget || (e.target as HTMLElement).classList.contains("all")) over = "";
    }}
    ondragleave={(e) => {
      if (!list!.contains(e.relatedTarget as Node)) over = null;
    }}
    ondrop={drop}
  >
    {#if rows.length}<div class="all" style:height={rows.length * ROW + "px"}>
        {#each rows.slice(first, last) as r, k ("e" in r ? r.e.path : "\n")}{const i = $derived(first + k)}
          {#if "naming" in r || (naming?.kind === "rename" && naming.path === r.e.path)}
            <div class="row" style:top={i * ROW + "px"} style:padding-left={8 + r.depth * 14 + 23 + "px"}>
              <input
                {@attach grab}
                spellcheck="false"
                class={[{ wrong }]}
                value={naming!.value}
                placeholder={naming!.kind === "folder" ? "Folder name" : "name.c"}
                aria-label="Name"
                aria-invalid={!!wrong}
                onfocus={(e) => {
                  const v = e.currentTarget.value,
                    d = v.lastIndexOf(".");
                  e.currentTarget.setSelectionRange(0, d > 0 ? d : v.length);
                }}
                oninput={(e) => {
                  naming!.value = e.currentTarget.value;
                  wrong = check(e.currentTarget.value);
                }}
                onblur={(e) => naming && name(e.currentTarget.value, true)}
                onkeydown={(e) => {
                  e.stopPropagation();
                  if (e.key === "Enter") void name(e.currentTarget.value);
                  else if (e.key === "Escape") {
                    naming = null;
                    wrong = "";
                    list?.focus();
                  }
                }}
              />{#if wrong}<p class="why" role="alert">{wrong}</p>{/if}
            </div>
          {:else if blind(r.e)}<div
              class="row more"
              style:top={i * ROW + "px"}
              style:padding-left={8 + r.depth * 14 + 23 + "px"}
            >
              {r.e.name}
            </div>
          {:else}{const e = $derived(r.e)}{const mark = $derived(
              git.changes[e.path],
            )}<!-- svelte-ignore a11y_click_events_have_key_events (the tree itself takes the keys) -->
            <div
              class={[
                "row",
                {
                  dir: e.dir,
                  active: ide.active === e.path,
                  on: chosen.has(e.path) || (focused && at === e.path),
                  ring: focused && at === e.path,
                  over: over !== null && over !== "" && (over === e.path || e.path.startsWith(over + "/")),
                  dim: git.dim(e.path),
                },
              ]}
              id={"file-" + i}
              role="treeitem"
              tabindex="-1"
              aria-level={r.depth + 1}
              aria-selected={chosen.size ? chosen.has(e.path) : at === e.path}
              aria-expanded={e.dir ? isOpen(e.path) : undefined}
              style:top={i * ROW + "px"}
              style:padding-left={8 + r.depth * 14 + "px"}
              draggable="true"
              title={e.dir ? undefined : `${e.path} · ${size(e.size)}`}
              onclick={(m) => {
                hold();
                press(m, e);
              }}
              ondblclick={() => {
                if (!e.dir) {
                  void ide.open(e.path);
                  onopen?.();
                }
              }}
              oncontextmenu={() => {
                hold();
                if (!chosen.has(e.path)) {
                  at = from = e.path;
                  chosen = new Set();
                }
              }}
              ondragend={hold}
              ondragstart={(d) => {
                const l = chosen.has(e.path) ? outer(picked()).map((x) => x.path) : [e.path];
                d.dataTransfer!.setData("ocsr/paths", JSON.stringify(l));
                d.dataTransfer!.setData("ocsr/path", l[0]);
                d.dataTransfer!.effectAllowed = "copyMove";
              }}
              ondragover={(d) => {
                d.preventDefault();
                over = target(r);
              }}
            >
              {#if e.dir}<span class={["chev", { down: isOpen(e.path) }]}><ChevronRight size={13} /></span>{:else}<span
                  class="mark"
                >
                  {langSign[langOf(e.name)] || "·"}
                </span>{/if}<span class="cut">{e.name}</span>{#if mark}<span
                  class="git"
                  aria-label={{ M: "Changed", U: "New", A: "Added", R: "Renamed", C: "In conflict", D: "Deleted" }[
                    mark
                  ]}
                >
                  {mark}
                </span>{:else if e.dir && git.folders.has(e.path)}<span class="git dot" aria-label="Changes inside"
                ></span>{/if}
            </div>{/if}
        {/each}
      </div>
    {:else if ide.ready}<p class="faint">Nothing yet. Drop files or folders here, or make a file.</p>{/if}
  </div>
</div>
<Menu bind:this={menu} {items} width={216} />
<Dialog bind:open={asking} title="Delete for good?" width={420}>
  <p>
    {#if why}{why} This cannot be undone.{:else}{doomed
        .flatMap(heavy)
        .slice(0, 3)
        .map((e) => `${e.name} (${size(e.size)})`)
        .join(", ")}{doomed.flatMap(heavy).length > 3 ? " and more" : ""}
      {doomed.flatMap(heavy).length === 1 ? "is" : "are"} too large to keep a copy of. This cannot be undone.{/if}
  </p>
  {#snippet footer()}<Button autofocus onclick={() => (asking = false)}>Keep</Button><Button
      look="solid"
      onclick={() => {
        asking = false;
        void remove(doomed, true).catch(fail);
      }}
    >
      Delete
    </Button>{/snippet}
</Dialog>

<style>
  .files {
    display: flex;
    flex-direction: column;
    height: 100%;
    min-width: 0;
    background: var(--bg);
  }
  header {
    display: flex;
    align-items: center;
    height: var(--h-tabs);
    padding: 0 5px 0 12px;
    border-bottom: 1px solid var(--line);
    flex: none;
  }
  .label {
    flex: 1;
  }
  .list {
    flex: 1;
    min-height: 0;
    overflow: auto;
    outline: none;
    padding: 5px 0 24px;
  }
  .all {
    position: relative;
  }
  .list > p {
    padding: 10px 14px;
  }
  .list.over {
    box-shadow: inset 0 0 0 1px var(--path-mid);
  }
  .row {
    position: absolute;
    left: 0;
    right: 0;
    display: flex;
    align-items: center;
    gap: 7px;
    height: 25px;
    padding-right: 10px;
    color: var(--ink-3);
    font: 400 13px/1.4 var(--sans);
    outline: none;
  }
  .row:hover {
    background: var(--hover);
    color: var(--ink);
  }
  .row.dir {
    color: var(--ink-2);
  }
  .row.on {
    background: var(--press);
    color: var(--ink);
  }
  .row.active {
    background: var(--path-soft);
    color: var(--ink);
  }
  .row.ring {
    box-shadow: inset 0 0 0 1px var(--line-3);
  }
  .row.over {
    background: var(--path-soft);
  }
  .row.dim {
    color: var(--ink-4);
    font-style: italic;
  }
  .more {
    color: var(--ink-4);
  }
  .more:hover {
    background: none;
    color: var(--ink-4);
  }
  .chev {
    display: grid;
    place-items: center;
    flex: none;
    width: 16px;
    color: var(--ink-4);
    transition: rotate var(--fast);
  }
  .down {
    rotate: 90deg;
  }
  .mark {
    flex: none;
    width: 16px;
    text-align: center;
    font: 600 8.5px/1 var(--mono);
    color: var(--ink-4);
    letter-spacing: -0.03em;
  }
  .active .mark {
    color: var(--path-strong);
  }
  .cut {
    flex: 0 1 auto;
  }
  .git {
    margin-left: auto;
    font: 600 10px/1 var(--mono);
    color: var(--ink-4);
  }
  .git.dot {
    width: 5px;
    height: 5px;
    margin-right: 0.5px;
    border-radius: 50%;
    background: var(--ink-4);
  }
  input {
    width: 100%;
    height: 23px;
    margin-left: -7px;
    padding: 0 6px;
    border: 1px solid var(--path);
    border-radius: 4px;
    background: var(--bg);
    color: var(--ink);
    outline: none;
    font: 13px var(--sans);
  }
  input.wrong {
    border-color: var(--bad);
  }
  .why {
    position: absolute;
    z-index: 3;
    top: 27px;
    left: 24px;
    right: 8px;
    padding: 6px 9px;
    border-radius: var(--r-2);
    background: var(--raised);
    box-shadow: var(--shadow);
    color: var(--ink-2);
    font: 400 12px/1.4 var(--sans);
  }
</style>

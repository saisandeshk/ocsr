<script lang="ts">
  // The life of one file as a line of stations, newest first. Choose one to see what is different now; named ones stand out.
  import { Bookmark, RotateCcw } from "@lucide/svelte";
  import type { Version } from "../../../../shared/types";
  import { api } from "../../core/api";
  import { desk } from "../../core/desk.svelte";
  import { on } from "../../core/events.svelte";
  import { fail, toast } from "../../core/toast.svelte";
  import { ide } from "../../ide/ide.svelte";
  import Compare from "../../ide/views/Compare.svelte";
  import { viewOf } from "../../ide/views";
  import { ago, clock, day } from "../../ui/ago";
  import Blank from "../../ui/Blank.svelte";
  import Button from "../../ui/Button.svelte";
  import { grab } from "../../ui/grab";
  import { back, url } from ".";
  let { path, active }: { path: string; active: boolean } = $props();
  type Text = { id: number; text?: string; binary?: boolean };
  let list = $state.raw<Version[] | null>(null);
  let error = $state("");
  let at = $state<number | null>(null);
  let step = $state(false);
  let shown = $state.raw<{ now: Text; old: Text | null } | null>(null);
  let naming = $state<number | null>(null);
  let box = $state<HTMLElement>();
  let width = $state(900);
  const cache = new Map<number, Text>();
  const gone = $derived(list?.[0]?.gone && !ide.known.has(path));
  const picture = $derived(!!viewOf(path) && !/\.(csv|tsv|pdf|svg)$/i.test(path));
  // A deletion repeats the text before it, so the station that matters is the one just before.
  const stops = $derived((list ?? []).filter((v) => !v.gone || v === list![0]));
  const current = $derived(stops.find((v) => v.id === at) ?? null);
  const index = $derived(stops.findIndex((v) => v.id === at));
  const days = $derived.by(() => {
    const now = Date.now();
    const out: { day: string; items: Version[] }[] = [];
    for (const v of stops) {
      const d = day(v.at, now);
      if (out.at(-1)?.day !== d) out.push({ day: d, items: [] });
      out.at(-1)!.items.push(v);
    }
    return out;
  });
  async function load() {
    try {
      const l = (await api.get<{ versions: Version[] }>(url("?path=" + encodeURIComponent(path)))).versions;
      list = l;
      error = "";
      if (at === null || !l.some((v) => v.id === at)) at = (l[1] ?? l[0])?.id ?? null;
    } catch (e: any) {
      error = e.message;
    }
  }
  $effect(() => {
    path;
    at = null;
    list = null;
    cache.clear();
    void load();
    let t = 0;
    const off = on("history", (e) => {
      if (e.workspace === desk.ws?.id && e.path === path) {
        clearTimeout(t);
        t = window.setTimeout(load, 300);
      }
    });
    return () => {
      clearTimeout(t);
      off();
    };
  });
  const get = async (id: number) => {
    let t = cache.get(id);
    if (!t) {
      t = await api.get<Text>(url("/version/" + id));
      cache.set(id, t);
    }
    return t;
  };
  $effect(() => {
    const v = current;
    const before = step && v ? stops[index + 1] : null;
    if (!v || picture) {
      shown = null;
      return;
    }
    let live = true;
    void Promise.all([get(v.id), before ? get(before.id) : null]).then(
      ([now, old]) => {
        if (live) shown = { now, old };
      },
      (e) => live && fail(e),
    );
    return () => {
      live = false;
    };
  });
  const label = (v: Version) => v.name || `${day(v.at) === "Today" ? "" : day(v.at) + ", "}${clock(v.at)}`;
  // What the comparison shows: the file since that version, or what that version itself changed.
  const sides = $derived.by(() => {
    if (!shown || !current || shown.now.id !== current.id || shown.now.binary) return null;
    if (step)
      return {
        path,
        left: { label: stops[index + 1] ? label(stops[index + 1]) : "Nothing yet", text: shown.old?.text ?? "" },
        right: { label: label(current), text: shown.now.text ?? "" },
      };
    return {
      path,
      left: { label: label(current), text: shown.now.text ?? "" },
      ...(gone ? { right: { label: "Deleted", text: "" } } : {}),
    };
  });
  async function restore(v: Version) {
    try {
      const was = ide.known.has(path) ? (await ide.saveAll(), (await api.post(url(), { path })).id as number) : 0;
      await back(v.id);
      toast(was ? `Went back to ${label(v)}` : `Brought back ${path.split("/").pop()}`, {
        ms: 12_000,
        action: was
          ? { label: "Undo", run: () => back(was).then(() => {}, fail) }
          : { label: "Open", run: () => ide.open(path) },
      });
      await load();
    } catch (e) {
      fail(e);
    }
  }
  async function name(v: Version, to: string) {
    naming = null;
    box?.focus();
    if (to.trim() === (v.name ?? "")) return;
    try {
      await api.patch(url("/version/" + v.id), { name: to });
      await load();
    } catch (e) {
      fail(e);
    }
  }
  function key(e: KeyboardEvent) {
    if (naming !== null) return;
    const go = (i: number) => {
      const v = stops[Math.max(0, Math.min(stops.length - 1, i))];
      if (v) {
        at = v.id;
        requestAnimationFrame(() => box?.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: "nearest" }));
      }
    };
    if (e.key === "ArrowDown") go(index + 1);
    else if (e.key === "ArrowUp") go(index - 1);
    else if (e.key === "Home") go(0);
    else if (e.key === "End") go(stops.length - 1);
    else if (e.key === "F2" && current) naming = current.id;
    else return;
    e.preventDefault();
    e.stopPropagation();
  }
</script>

{#if list && !stops.length && !error}<Blank title="No earlier versions yet">
    Each time this file is saved, how it was is kept here.
  </Blank>{:else}<div class={["history", { narrow: width < 640 }]} bind:clientWidth={width}>
    <div class="past">
      <!-- svelte-ignore a11y_interactive_supports_focus (one of its rows is current; the arrows move it) -->
      <div class="line" role="listbox" tabindex="0" aria-label="Versions" bind:this={box} onkeydown={key}>
        {#if error}<p class="faint">{error}</p>{/if}
        {#each days as d (d.day)}<p class="label">{d.day}</p>
          {#each d.items as v (v.id)}<!-- svelte-ignore a11y_click_events_have_key_events (the list itself takes the keys) -->
            <div
              class={["stop", { named: v.name, on: v.id === at }]}
              role="option"
              tabindex="-1"
              aria-selected={v.id === at}
              onclick={() => {
                at = v.id;
              }}
              ondblclick={() => (naming = v.id)}
            >
              <i></i><span class="when">{clock(v.at)}</span>
              {#if naming === v.id}<input
                  {@attach grab}
                  value={v.name ?? ""}
                  placeholder="Name this version"
                  aria-label="Name"
                  maxlength="120"
                  onfocus={(e) => e.currentTarget.select()}
                  onblur={(e) => naming === v.id && name(v, e.currentTarget.value)}
                  onkeydown={(e) => {
                    e.stopPropagation();
                    if (e.key === "Enter") void name(v, e.currentTarget.value);
                    else if (e.key === "Escape") {
                      naming = null;
                      box?.focus();
                    }
                  }}
                />
              {:else}<span class="cut">
                  {v.gone ? "Deleted" : v.name || v.why || (v === stops.at(-1) ? "First version" : "")}
                </span>{#if !v.gone && v !== stops.at(-1) && (v.added || v.removed)}<span class="n">
                    {#if v.added}<b>+{v.added}</b>{/if}{#if v.removed}<b class="minus">−{v.removed}</b>{/if}
                  </span>{/if}{/if}
            </div>{/each}{/each}
      </div>
      {#if current}<div class="act">
          <Button size="s" icon={RotateCcw} disabled={!gone && index === 0} onclick={() => restore(current!)}>
            {gone ? "Bring it back" : "Go back to this"}
          </Button><Button
            look="quiet"
            size="s"
            icon={Bookmark}
            label={current.name ? "Rename" : "Name this version"}
            keys="F2"
            onclick={() => (naming = current!.id)}
          /><span></span>
          {#if !picture}<Button
              look="quiet"
              size="s"
              pressed={step}
              onclick={() => (step = !step)}
              label="Show what this version changed, not what changed since"
            >
              Only this
            </Button>{/if}
        </div>{/if}
    </div>
    <div class="view">
      {#if picture && current}<div class="room">
          <img src={`/api${url(`/version/${current.id}?raw=1`)}`} alt={`${path}, ${ago(current.at)}`} />
        </div>
      {:else if shown?.now.binary}<p class="faint">
          This version holds bytes, not text, so there is nothing to compare. You can still go back to it.
        </p>
      {:else if sides}<Compare {...sides} {active} />{/if}
    </div>
  </div>{/if}

<style>
  .history {
    display: grid;
    grid-template-columns: 272px minmax(0, 1fr);
    height: 100%;
    min-height: 0;
  }
  .past {
    display: flex;
    flex-direction: column;
    min-height: 0;
    border-right: 1px solid var(--line);
  }
  .view {
    display: flex;
    flex-direction: column;
    min-width: 0;
    min-height: 0;
  }
  .view > p {
    padding: 24px;
    max-width: 420px;
  }
  .narrow {
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: minmax(110px, 36%) minmax(0, 1fr);
  }
  .narrow .past {
    border-right: 0;
    border-bottom: 1px solid var(--line);
  }
  .line {
    flex: 1;
    min-height: 0;
    overflow: auto;
    padding: 4px 0 16px;
    outline: none;
  }
  .line > p {
    padding: 14px 14px 6px 38px;
  }
  .line > .label:first-child {
    padding-top: 9px;
  }
  .stop {
    position: relative;
    display: flex;
    align-items: center;
    gap: 9px;
    height: 28px;
    padding: 0 12px 0 38px;
    color: var(--ink-3);
    font: 400 12.5px/1.4 var(--sans);
    cursor: default;
  }
  .stop:hover {
    background: var(--hover);
  }
  .on {
    background: var(--press);
    color: var(--ink);
  }
  .line:focus .on {
    box-shadow: inset 0 0 0 1px var(--line-3);
  }
  /* The line runs through every station of a day; the ends stop at the first and the last. */
  .stop::before {
    content: "";
    position: absolute;
    left: 20px;
    top: 0;
    bottom: 0;
    width: 2px;
    background: var(--line-2);
  }
  .label + .stop::before {
    top: 50%;
  }
  .stop:has(+ .label)::before,
  .stop:last-child::before {
    bottom: 50%;
  }
  i {
    position: absolute;
    left: 17px;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--bg);
    box-shadow:
      0 0 0 2px var(--line-3),
      0 0 0 4px var(--bg);
  }
  .named i {
    left: 15px;
    width: 12px;
    height: 12px;
    box-shadow:
      0 0 0 2px var(--ink-2),
      0 0 0 4px var(--bg);
  }
  .on i {
    background: var(--path);
    box-shadow:
      0 0 0 2px var(--path),
      0 0 0 4px var(--press);
  }
  .when {
    font: 400 12px/1 var(--mono);
    color: inherit;
  }
  .cut {
    flex: 1;
  }
  .named .cut {
    color: var(--ink);
    font-weight: 550;
  }
  .n {
    display: flex;
    gap: 5px;
    margin-left: auto;
    font: 400 11px/1 var(--mono);
  }
  .n b {
    font-weight: 500;
    color: var(--ok);
  }
  .n .minus {
    color: var(--bad);
  }
  input {
    flex: 1;
    min-width: 0;
    height: 22px;
    padding: 0 6px;
    border: 1px solid var(--path);
    border-radius: 4px;
    background: var(--bg);
    color: var(--ink);
    outline: none;
    font: 12.5px var(--sans);
  }
  .act {
    display: flex;
    align-items: center;
    gap: 4px;
    flex: none;
    padding: 7px 8px;
    border-top: 1px solid var(--line);
  }
  .act span {
    flex: 1;
  }
  .room {
    flex: 1;
    display: grid;
    place-items: center;
    min-height: 0;
    padding: 24px;
    background: radial-gradient(var(--dot) 1px, transparent 1px) 0 0 / 16px 16px;
  }
  img {
    max-width: 100%;
    max-height: 100%;
    min-height: 0;
  }
</style>

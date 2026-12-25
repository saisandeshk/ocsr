<script lang="ts">
  // Every command and its keys. Click the keys and press others; a key that is taken says by whom and can be taken over.
  import { RotateCcw, Search, X } from "@lucide/svelte";
  import { chord, claims, commands, keysOf, type Command } from "../core/commands.svelte";
  import { prefs, setPref } from "../core/prefs.svelte";
  import Button from "../ui/Button.svelte";
  import { pretty } from "../ui/tip";
  let q = $state("");
  let asking = $state("");
  let got = $state("");
  let row = $state<HTMLElement>();
  const list = $derived.by(() => {
    const words = q.toLowerCase().split(/\s+/).filter(Boolean);
    const out = Object.values(commands).filter((c) => {
      const t = `${c.title} ${c.group ?? ""} ${keysOf(c.id).split(" ").map(pretty).join(" ")}`.toLowerCase();
      return words.length ? words.every((w) => t.includes(w)) : keysOf(c.id) || prefs.keys[c.id] !== undefined;
    });
    return Object.entries(Object.groupBy(out, (c) => c.group ?? "Everywhere") as Record<string, Command[]>).sort(
      (a, b) => a[0].localeCompare(b[0]),
    );
  });
  const all = (id: string) => keysOf(id).split(" ").filter(Boolean);
  const set = (id: string, keys: string) => {
    const { [id]: _, ...rest } = $state.snapshot(prefs.keys);
    setPref("keys", keys === (commands[id]?.keys ?? "") ? rest : { ...rest, [id]: keys });
  };
  // The same key may serve the code and the app at once: in the code, the code's command wins.
  const taken = $derived(got ? Object.values(commands).filter((c) => c.id !== asking && all(c.id).includes(got)) : []);
  const clash = $derived(taken.filter((c) => c.where === commands[asking]?.where));
  const shared = $derived(taken.filter((c) => c.where !== commands[asking]?.where));
  // Keys a browser keeps for its own tabs, unless the desk has a window of its own, or is the app.
  const browser = new Set([
    "Mod+W",
    "Mod+N",
    "Mod+T",
    "Mod+Shift+T",
    "Mod+Shift+N",
    "Mod+Shift+W",
    "Mod+Tab",
    "Mod+Shift+Tab",
    "Mod+PageDown",
    "Mod+PageUp",
  ]);
  const own =
    "app" in document.documentElement.dataset ||
    matchMedia("(display-mode: standalone), (display-mode: window-controls-overlay)").matches;
  function ask(id: string) {
    asking = id;
    got = "";
    requestAnimationFrame(() => row?.focus());
  }
  function use() {
    const id = asking;
    for (const c of clash)
      set(
        c.id,
        all(c.id)
          .filter((k) => k !== got)
          .join(" "),
      );
    set(id, got);
    asking = got = "";
  }
  // While a key is awaited no command may answer to it.
  $effect(() => {
    if (!asking) return;
    const f = () => true;
    claims.add(f);
    return () => void claims.delete(f);
  });
  function press(e: KeyboardEvent) {
    if (
      ["Control", "Shift", "Alt", "Meta"].includes(e.key) ||
      (got && (e.key === "Tab" || (e.key === "Enter" && e.target !== e.currentTarget)))
    )
      return;
    e.preventDefault();
    e.stopPropagation();
    const c = chord(e);
    if (c === "Escape") {
      asking = got = "";
      return;
    }
    if (c === "Enter" && got) return use();
    if (c === "Backspace") {
      set(asking, "");
      asking = got = "";
      return;
    }
    if (/^(Mod|Alt)\+/.test(c) || /F\d+$/.test(c)) got = c;
  }
</script>

<div class="ask">
  <Search size={14} strokeWidth={1.75} /><input
    bind:value={q}
    placeholder="Find a command or a key"
    aria-label="Find a command or a key"
    spellcheck="false"
  />{#if Object.keys(prefs.keys).length}<Button look="quiet" size="s" onclick={() => setPref("keys", {})}>
      Reset all
    </Button>{/if}
</div>
{#each list as [group, items] (group)}<p class="label">{group}</p>
  {#each items as c (c.id)}{const mine = $derived(prefs.keys[c.id] !== undefined)}
    {#if asking === c.id}
      <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
      <div
        class="row now"
        role="group"
        aria-label={`Keys for ${c.title}`}
        tabindex="0"
        bind:this={row}
        onkeydown={press}
      >
        <span>
          {c.title}<small aria-live="polite">
            {#if !got}Press the keys. Backspace leaves it without any.{:else if clash.length}Taken by {clash
                .map((x) => `“${x.title}”`)
                .join(" and ")}, which would lose it.{:else if shared.length}{c.where === "code"
                ? `In the code this comes before “${shared[0].title}”.`
                : `In the code “${shared[0].title}” comes before this.`}{:else if browser.has(got) && !own}The browser
              may keep this one for itself.{:else}Free to use.{/if}
          </small>
        </span>
        <kbd class={{ got }}>{got ? pretty(got) : "…"}</kbd><Button size="s" look="solid" disabled={!got} onclick={use}>
          {clash.length ? "Take it" : "Use"}
        </Button><Button size="s" look="quiet" icon={X} label="Cancel" onclick={() => (asking = got = "")} />
      </div>
    {:else}<div class="row">
        <span>{c.title}</span>{#if mine}<Button
            size="s"
            look="quiet"
            icon={RotateCcw}
            label={`Back to ${(c.keys ?? "").split(" ").filter(Boolean).map(pretty).join(" or ") || "no keys"}`}
            onclick={() => set(c.id, c.keys ?? "")}
          />{/if}<button
          class={["keys", { mine }]}
          onclick={() => ask(c.id)}
          aria-label={`Change the keys for ${c.title}`}
        >
          {#each all(c.id) as k}<kbd>{pretty(k)}</kbd>{:else}<em>Add</em>{/each}
        </button>
      </div>{/if}
  {/each}
{:else}<p class="none">No command or key like that.</p>{/each}

<style>
  .ask {
    position: sticky;
    z-index: 1;
    top: 0;
    display: flex;
    align-items: center;
    gap: 9px;
    height: 40px;
    border-bottom: 1px solid var(--line-2);
    background: var(--raised);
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
    font: 400 13px var(--sans);
  }
  .label {
    padding: 18px 0 6px;
  }
  .row {
    min-height: 36px !important;
    padding: 3px 0 !important;
    gap: 10px !important;
  }
  .row > span {
    flex: 1;
    min-width: 0;
  }
  .keys {
    display: flex;
    gap: 6px;
    min-height: 26px;
    align-items: center;
    padding: 0 6px;
    margin-right: -6px;
    border-radius: var(--r-2);
  }
  .keys:hover {
    background: var(--hover);
  }
  .keys kbd {
    padding: 4px 6px;
    border-radius: 4px;
    background: var(--hover);
    color: var(--ink-3);
  }
  .keys:hover kbd {
    background: var(--press);
    color: var(--ink);
  }
  .mine kbd {
    color: var(--ink);
    box-shadow: inset 0 0 0 1px var(--line-3);
  }
  em {
    font: 400 12px/1 var(--sans);
    color: var(--ink-4);
    opacity: 0;
  }
  .row:hover em,
  .keys:focus-visible em {
    opacity: 1;
  }
  .now {
    padding: 8px 10px !important;
    border-radius: var(--r-3);
    background: var(--hover);
    outline: none;
  }
  .now > kbd {
    min-width: 60px;
    padding: 7px 10px;
    border-radius: 5px;
    border: 1px dashed var(--line-3);
    text-align: center;
  }
  .now > .got {
    border-style: solid;
    border-color: var(--path);
    color: var(--ink);
  }
  .none {
    padding: 24px 0;
    color: var(--ink-3);
  }
</style>

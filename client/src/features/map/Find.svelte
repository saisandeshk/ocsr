<script lang="ts">
  // Finds a station or a line by name and takes you there.
  import { Search } from "@lucide/svelte";
  import { roadmap, standingOf } from "../../core/atlas.svelte";
  import { command } from "../../core/commands.svelte";
  import Station from "../topic/Station.svelte";
  import { search, type Match } from "./search";
  let {
    onpick,
    onlook,
  }: {
    onpick: (m: Match) => void;
    /** Called while choosing, so the map can show the station. */ onlook?: (m: Match | null) => void;
  } = $props();
  let q = $state("");
  let at = $state(0);
  let open = $state(false);
  let box: HTMLInputElement;
  const id = $props.id();
  const found = $derived(roadmap.atlas && q.trim() ? search(roadmap.atlas, q, 8) : []);
  $effect(() => {
    onlook?.(open ? (found[at] ?? null) : null);
  });
  $effect(() =>
    command({
      id: "map.find",
      title: "Find a station",
      group: "Map",
      keys: "/",
      run: () => {
        box.focus();
        box.select();
      },
    }),
  );
  const pick = (m?: Match) => {
    if (!m) return;
    open = false;
    q = "";
    box.blur();
    onpick(m);
  };
  function key(e: KeyboardEvent) {
    if (e.key === "ArrowDown") at = (at + 1) % (found.length || 1);
    else if (e.key === "ArrowUp") at = (at - 1 + found.length) % (found.length || 1);
    else if (e.key === "Enter") pick(found[at]);
    else if (e.key === "Escape") {
      if (q) q = "";
      else box.blur();
    } else if (e.key !== "/" || q) return; // the key that led here, pressed again, is no name
    e.preventDefault();
    e.stopPropagation();
  }
</script>

<div class="find">
  <label>
    <Search size={14} strokeWidth={1.75} /><input
      bind:this={box}
      bind:value={q}
      oninput={() => {
        at = 0;
        open = true;
      }}
      onfocus={() => (open = true)}
      onblur={() => (open = false)}
      onkeydown={key}
      placeholder="Find a station"
      aria-label="Find a station"
      spellcheck="false"
      autocomplete="off"
      role="combobox"
      aria-expanded={open && found.length > 0}
      aria-controls="{id}-list"
      aria-activedescendant={found.length ? `${id}-${at}` : undefined}
    />{#if !q}<kbd>/</kbd>{/if}
  </label>
  {#if open && q.trim()}<ul id="{id}-list" class="sheet" role="listbox">
      {#each found as m, i (m.id)}<li
          id="{id}-{i}"
          role="option"
          aria-selected={i === at}
          data-path={m.path}
          onpointermove={() => (at = i)}
          onpointerdown={(e) => {
            e.preventDefault();
            pick(m);
          }}
        >
          {#if m.line}<span class="sign small">{roadmap.path(m.id)?.code}</span>{:else}<Station
              state={standingOf(m.id).state}
              ground="var(--raised)"
            />{/if}<span class="cut">{m.title}</span><small>{m.line ? "Line" : roadmap.path(m.path)?.short}</small>
        </li>{:else}<li class="none">No station by that name.</li>{/each}
    </ul>{/if}
</div>

<style>
  .find {
    position: relative;
    width: 236px;
  }
  label {
    display: flex;
    align-items: center;
    gap: 8px;
    height: 30px;
    padding: 0 9px;
    border: 1px solid var(--line-2);
    border-radius: var(--r-3);
    background: var(--bg);
    color: var(--ink-4);
    transition: border-color var(--fast);
  }
  label:hover {
    border-color: var(--line-3);
  }
  label:focus-within {
    border-color: var(--path-line);
  }
  input {
    flex: 1;
    min-width: 0;
    height: 100%;
    border: 0;
    background: none;
    outline: none;
    color: var(--ink);
  }
  kbd {
    font: 500 10.5px/1 var(--mono);
  }
  ul {
    position: absolute;
    z-index: 6;
    right: 0;
    top: 36px;
    width: 320px;
    padding: 5px;
  }
  li {
    display: flex;
    align-items: center;
    gap: 10px;
    height: 32px;
    padding: 0 9px;
    border-radius: var(--r-2);
    color: var(--ink-2);
  }
  li[aria-selected="true"] {
    background: var(--press);
    color: var(--ink);
  }
  li .sign {
    margin: 0 -1px;
  }
  small {
    margin-left: auto;
    padding-left: 12px;
    font-size: 12px;
    color: var(--ink-4);
    white-space: nowrap;
  }
  .none {
    color: var(--ink-4);
  }
</style>

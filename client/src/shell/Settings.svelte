<script lang="ts">
  import { command } from "../core/commands.svelte";
  import { prefs, setPref, type Prefs } from "../core/prefs.svelte";
  import { slots } from "../core/registry";
  import Dialog from "../ui/Dialog.svelte";
  import Lazy from "../ui/Lazy.svelte";

  let open = $state(false);
  let page = $state("look");
  const pages = $derived([
    ["look", "Look"],
    ["editor", "Editor"],
    ["keys", "Keys"],
    ...slots.filter((s) => s.place === "settings").map((s) => [s.id, s.title || s.id]),
  ]);
  const flags: [keyof Prefs, string, string][] = [
    ["vim", "Vim keys", "Modal editing, with a line for commands"],
    ["inlay", "Hints in the code", "Parameter names and inferred types"],
    ["minimap", "Minimap", "A small view of the whole file"],
    ["wrap", "Wrap long lines", ""],
    ["ligatures", "Ligatures", "Draw != and -> as one sign"],
    ["formatOnSave", "Format when saving", "With the language's own formatter"],
    ["tidy", "Tidy when saving", "Removes spaces at line ends, never while you type"],
    ["sticky", "Keep headings in view", "The function you are in stays at the top"],
    ["relative", "Count lines from the cursor", "For jumping by number"],
  ];
  command(
    {
      id: "settings.open",
      title: "Settings",
      group: "Help",
      keys: "Mod+,",
      run: (p) => {
        page = typeof p === "string" ? p : page;
        open = true;
      },
    },
    {
      id: "look.theme",
      title: "Switch between dark and light",
      group: "View",
      run: () => setPref("theme", document.documentElement.dataset.theme === "dark" ? "light" : "dark"),
    },
  );
</script>

{#snippet number(key: "fontSize" | "readSize" | "tabSize", label: string, min: number, max: number, step: number)}<div
    class="row"
  >
    <span>{label}</span>
    <div class="step">
      <button
        aria-label="Smaller"
        disabled={prefs[key] <= min}
        onclick={() => setPref(key, +(prefs[key] - step).toFixed(1))}
      >
        −
      </button><b class="num">{prefs[key]}</b><button
        aria-label="Larger"
        disabled={prefs[key] >= max}
        onclick={() => setPref(key, +(prefs[key] + step).toFixed(1))}
      >
        +
      </button>
    </div>
  </div>{/snippet}
<Dialog bind:open title="Settings" width={680}>
  <div class="cols">
    <nav>
      {#each pages as [id, label]}<button aria-current={page === id ? "page" : undefined} onclick={() => (page = id)}>
          {label}
        </button>{/each}
    </nav>
    <div class="page">
      {#if page === "look"}<div class="row">
          <span>Theme</span>
          <div class="seg">
            {#each [["dark", "Dark"], ["light", "Light"], ["system", "Match laptop"]] as [v, l]}<button
                aria-pressed={prefs.theme === v}
                onclick={() => setPref("theme", v as any)}
              >
                {l}
              </button>{/each}
          </div>
        </div>
        {@render number("readSize", "Reading size", 13, 21, 0.5)}
        <label class="row">
          <span>Dark pages<small>For PDFs and websites that only come in white</small></span><input
            type="checkbox"
            checked={prefs.darkPages}
            onchange={(e) => setPref("darkPages", e.currentTarget.checked)}
          />
        </label><label class="row">
          <span>Pause videos while I type</span><input
            type="checkbox"
            checked={prefs.pauseVideo}
            onchange={(e) => setPref("pauseVideo", e.currentTarget.checked)}
          />
        </label>
      {:else if page === "editor"}{@render number("fontSize", "Code size", 10, 22, 0.5)}{@render number(
          "tabSize",
          "Indent",
          2,
          8,
          2,
        )}{#each flags as [k, l, n]}<label class="row">
            <span>
              {l}{#if n}<small>{n}</small>{/if}
            </span><input type="checkbox" checked={prefs[k]} onchange={(e) => setPref(k, e.currentTarget.checked)} />
          </label>{/each}
      {:else if page === "keys"}<Lazy load={() => import("../ide/Keys.svelte")} />
      {:else}{#each slots.filter((s) => s.place === "settings" && s.id === page) as s (s.id)}<Lazy
            load={s.load}
          />{/each}{/if}
    </div>
  </div>
</Dialog>

<style>
  .cols {
    display: grid;
    grid-template-columns: 132px minmax(0, 1fr);
    gap: 22px;
    height: min(430px, 60vh);
  }
  nav {
    display: grid;
    align-content: start;
    gap: 1px;
  }
  nav button {
    height: 30px;
    padding: 0 10px;
    border-radius: var(--r-2);
    color: var(--ink-3);
  }
  nav button:hover {
    background: var(--hover);
    color: var(--ink);
  }
  nav [aria-current] {
    background: var(--press);
    color: var(--ink);
  }
  .page {
    overflow: auto;
    padding-right: 6px;
  }
  .page :global(.row) {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 18px;
    min-height: 46px;
    padding: 6px 0;
    border-bottom: 1px solid var(--line);
    color: var(--ink);
  }
  .page :global(.row small) {
    display: block;
    color: var(--ink-4);
    font-size: 12px;
  }
  .page :global(kbd) {
    font: 500 11.5px/1 var(--mono);
    color: var(--ink-3);
    white-space: nowrap;
  }
  .seg,
  .step {
    display: flex;
    align-items: center;
    padding: 2px;
    border: 1px solid var(--line-2);
    border-radius: 7px;
  }
  .seg button {
    height: 25px;
    padding: 0 10px;
    border-radius: 5px;
    font: var(--t-control);
    color: var(--ink-3);
  }
  .seg [aria-pressed="true"] {
    background: var(--press);
    color: var(--ink);
  }
  .step button {
    width: 26px;
    height: 24px;
    text-align: center;
    border-radius: 5px;
  }
  .step button:hover:not(:disabled) {
    background: var(--press);
  }
  .step b {
    min-width: 34px;
    text-align: center;
    color: var(--ink);
    font-weight: 500;
  }
  .page :global(input[type="checkbox"]) {
    appearance: none;
    flex: none;
    width: 32px;
    height: 19px;
    border-radius: 10px;
    background: var(--line-3);
    position: relative;
    transition: background var(--fast);
  }
  .page :global(input[type="checkbox"]::after) {
    content: "";
    position: absolute;
    left: 2px;
    top: 2px;
    width: 15px;
    height: 15px;
    border-radius: 50%;
    background: #fff;
    transition: translate var(--fast) var(--ease);
  }
  .page :global(input[type="checkbox"]:checked) {
    background: var(--path);
  }
  .page :global(input[type="checkbox"]:checked::after) {
    translate: 13px 0;
  }
  @media (width < 600px) {
    .cols {
      grid-template: auto minmax(0, 1fr) / minmax(0, 1fr);
      gap: 8px;
      height: min(560px, 74vh);
    }
    nav {
      grid-auto-flow: column;
      justify-content: start;
      overflow-x: auto;
    }
    nav button {
      white-space: nowrap;
    }
  }
</style>
